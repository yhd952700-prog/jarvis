"""深度研究证据链单一权威账本（能力建议第1项，P1，2026-12-20）。

不造第二研究系统：检索复用 ``src.ai.web_research``（HN/GitHub/arXiv
免 Key 三源）与 ``src.ai.deep_research`` 的无来源不编造口径，正文
提取复用 ``src.common.web_extract``（Trafilatura 唯一权威），SSRF
复用 ``src.ai.net_guard``，账本落盘复用 ``atomic_write_json`` +
``workspace_store_path``（与 rss_monitor 同范式）。本模块只新增
「结论挂证据」的账本与守卫：

* 每条结论（claim）挂证据（source）：来源链接、原文摘录、抓取
  时间、可信分档（primary/authoritative/secondary/community/
  unknown）、文件版本/sha256 或截图引用，点开可回原文。
* 编造来源零守卫：无有效证据（链接+摘录+抓取时间齐全）的结论
  绝不标 ``supported``（即 verified）；带数值 ``value`` 的结论，
  至少一条摘录须逐字含该数值，否则降 ``not_found`` 并记守卫
  说明——摘录里没有的数字不许冒充查证结果。
* 交叉验证：同 topic 多条有证据结论数值互异 → ``conflict``
  并排标记（conflicts 组含各数值与其证据），不擅自裁决谁对；
  查不到/证据不足明说 ``not_found`` + 原因，不拿模型知识补位。
* 学术源：OpenAlex / Crossref 公开 API（无 Key、无付费搜索），
  失败按源诚实降级记 ``provider_errors``，不冒充成功。
* Space 隔离：账本每 run 必带 ``space_id``；HTTP 面（evidence_api）
  非成员中立 404、viewer 只读，本模块不接触账号。
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

logger = logging.getLogger("jarvis.evidence_chain")

TRUST_TIERS = ("primary", "authoritative", "secondary", "community",
               "unknown")
CLAIM_STATUSES = ("supported", "conflict", "not_found", "unverified")
STANCES = ("supports", "contradicts", "neutral")
SOURCE_KINDS = ("web", "file", "screenshot")
_MAX_RUNS_PER_SPACE = 500
_MAX_EXCERPT_CHARS = 2000
_MAX_BODY_BYTES = 2 * 1024 * 1024
_FETCH_TIMEOUT = 12.0
_USER_AGENT = "JarvisEvidenceChain/1.0 (read-only research)"
_LOCK = threading.Lock()

# 信任分档/守卫/冲突/run 状态判定唯一权威在 TS 双引擎核心
# sidecar/src/evidence-chain.ts（IPC evidence.chain）；本模块只做
# 账本、抓取与适配，判定已删，核心不可用 fail-closed（调用抛错，
# 不编造 supported/conflict 结论）。claim/摘录/数值/topic/URL/id
# 留 Python，仅 hostname/provider 与 typed facts 进 IPC。


class EvidenceError(ValueError):
    """证据链契约非法（fail-closed）。"""


def _now_iso() -> str:
    from src._time import utc_now_iso_aware_seconds

    return utc_now_iso_aware_seconds()


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "evidence-chain.json", env_var="JARVIS_EVIDENCE_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    EvidenceError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"runs": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise EvidenceError(
            f"证据链账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise EvidenceError(
            "证据链账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise EvidenceError("证据链账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("runs", []), list):
        raise EvidenceError("证据链账本已损坏（runs 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_LOCK, description="证据链账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    by_space: Dict[str, List[Dict[str, Any]]] = {}
    for run in state["runs"]:
        by_space.setdefault(str(run.get("space_id")), []).append(run)
    kept: List[Dict[str, Any]] = []
    for rows in by_space.values():
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        kept.extend(rows[-_MAX_RUNS_PER_SPACE:])
    state["runs"] = kept
    atomic_write_json(_store_path(path), state)


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise EvidenceError("证据 run 必须带 space_id（Space 隔离，fail-closed）")
    return space


def _host_of(url: str) -> str:
    return (urllib.parse.urlsplit(url or "").hostname or "").lower()


def _judge(sources, claims, *, space_id=None):
    from src.dual_engine.evidence_chain import judge_evidence

    return judge_evidence(sources, claims, space_id=space_id)


def classify_tier(url: str, provider: str = "", *,
                  space_id: Optional[str] = None) -> str:
    """确定性可信分档（TS 核心判定）：只按域名/来源类型。"""
    verdict = _judge(
        [{"host": _host_of(url), "provider": provider}], [],
        space_id=space_id)
    return verdict["tiers"][0]


def _valid_url(url: str) -> bool:
    # 判定归 url_parse 唯一权威：空 userinfo/坏端口/制表剥离/
    # 反斜杠/非规范 IP 此前 urlsplit 全照收（url-sweep）。
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(url or "", allowed_schemes=("http", "https"))
    except UrlParseError:
        return False
    return not parsed.has_userinfo


def normalize_source(raw: Dict[str, Any], *, fetched_at: str = "",
                     _defer_tier: bool = False,
                     ) -> Dict[str, Any]:
    """把一条来源证据规范化；链接/摘录缺一即标 invalid（不丢弃、
    不补造，守卫据此拒绝 supported）。"""
    url = str(raw.get("url") or "").strip()
    excerpt = re.sub(r"\s+", " ",
                     str(raw.get("excerpt") or raw.get("snippet") or "")
                     ).strip()[:_MAX_EXCERPT_CHARS]
    kind = str(raw.get("kind") or "web").strip().lower()
    if kind not in SOURCE_KINDS:
        kind = "web"
    tier = str(raw.get("trust_tier") or "").strip().lower()
    if tier not in TRUST_TIERS:
        # _defer_tier: record_run 批量一次 IPC 定档，先留空占位。
        tier = "" if _defer_tier else classify_tier(
            url, str(raw.get("provider") or ""))
    stance = str(raw.get("stance") or "supports").strip().lower()
    if stance not in STANCES:
        stance = "neutral"
    sha = str(raw.get("sha256") or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        # 摘录指纹：点回原文时可核对摘录未被改写；文件类由调用方
        # 传文件 sha256（上方正则命中时原样保留）。
        sha = hashlib.sha256(
            f"{url}\n{excerpt}".encode("utf-8")).hexdigest() \
            if excerpt else ""
    stamp = str(raw.get("fetched_at") or fetched_at or "").strip()
    valid = bool(excerpt and stamp and (
        _valid_url(url) or kind in ("file", "screenshot")
        and (raw.get("file_path") or raw.get("screenshot_url"))))
    return {
        "source_id": str(raw.get("source_id") or uuid.uuid4().hex[:16]),
        "title": str(raw.get("title") or url)[:300],
        "url": url,
        "publisher": str(raw.get("publisher") or raw.get("site")
                         or (urllib.parse.urlsplit(url).hostname or "")),
        "excerpt": excerpt,
        "fetched_at": stamp,
        "published_at": str(raw.get("published_at") or ""),
        "trust_tier": tier,
        "stance": stance,
        "kind": kind,
        "file_path": str(raw.get("file_path") or ""),
        "file_version": str(raw.get("file_version")
                            or raw.get("version") or ""),
        "sha256": sha,
        "screenshot_url": str(raw.get("screenshot_url") or ""),
        "provider": str(raw.get("provider") or ""),
        "extract_method": str(raw.get("extract_method") or ""),
        "valid": valid,
    }


def _norm_value(value: Any) -> str:
    text = re.sub(r"\s+", "", str(value or "")).strip().lower()
    return text.replace(",", "")


def _apply_verdict(claims, verdict):
    """把 TS 判定落回 claims 并组装冲突组（组装非判定）。"""
    for claim, judged in zip(claims, verdict["claims"]):
        claim["status"] = judged["status"]
        kind = judged["guard_kind"]
        if kind == "no_valid_evidence":
            claim["guard_note"] = (
                "无有效证据（链接+原文摘录+抓取时间），不标已验证")
        elif kind == "value_not_in_excerpt":
            claim["guard_note"] = (
                f"数值「{claim.get('value')}」未在任何摘录中逐字出现，"
                "疑似编造或摘录不全，不标已验证")
        else:
            claim["guard_note"] = ""
    groups: List[Dict[str, Any]] = []
    for group in verdict["conflicts"]:
        entries = []
        for entry in group["values"]:
            idxs = entry["claim_indices"]
            valid_sources = [
                claims[i]["sources"][j]
                for i in idxs
                for j in verdict["claims"][i]["valid_source_indices"]]
            entries.append({
                "value": claims[idxs[0]].get("value"),
                "claim_ids": [claims[i]["claim_id"] for i in idxs],
                "source_ids": [s["source_id"] for s in valid_sources],
                "sources": valid_sources,
            })
        groups.append({"topic": group["topic"], "status": "conflict",
                       "values": entries})
    return groups


def _claim_facts(claims):
    facts = []
    for claim in claims:
        value = _norm_value(claim.get("value"))
        facts.append({
            "topic": str(claim.get("topic") or "").strip() or "_default",
            "value": value,
            "sources": [{
                "valid": bool(s.get("valid")),
                "stance": str(s.get("stance") or ""),
                "excerpt_contains_value": bool(
                    value and value in _norm_value(s.get("excerpt"))),
            } for s in claim.get("sources") or []],
        })
    return facts


def evaluate_claims(claims: List[Dict[str, Any]], *,
                    space_id: Optional[str] = None,
                    ) -> List[Dict[str, Any]]:
    """守卫+交叉验证（TS 核心判定）：定每条结论状态与冲突组。

    - 无有效证据 → not_found（明说查不到），绝不 supported；
    - 带 value 且无摘录逐字含该值 → not_found + guard_note；
    - 同 topic 数值互异且各有证据 → 相关结论 conflict 并排；
    - 其余有证据 → supported。调用方自报 status 一律不采信。
    """
    verdict = _judge([], _claim_facts(claims), space_id=space_id)
    return _apply_verdict(claims, verdict)


def record_run(*, space_id: str, question: str,
               claims: Sequence[Dict[str, Any]],
               task_id: str = "", session_id: str = "",
               provider_errors: Optional[Sequence[str]] = None,
               path: Optional[Path] = None) -> Dict[str, Any]:
    """把一轮研究结论+证据落单一账本，状态由守卫裁定不由调用方报。"""
    space = _require_space(space_id)
    q = str(question or "").strip()
    if not q:
        raise EvidenceError("研究问题不能为空")
    now = _now_iso()
    norm_claims: List[Dict[str, Any]] = []
    for raw in claims or []:
        text = str(raw.get("text") or "").strip()
        if not text:
            continue
        sources = [normalize_source(s, fetched_at=now, _defer_tier=True)
                   for s in (raw.get("sources") or raw.get("evidence")
                             or []) if isinstance(s, dict)]
        norm_claims.append({
            "claim_id": str(raw.get("claim_id") or uuid.uuid4().hex[:16]),
            "text": text[:1000],
            "topic": str(raw.get("topic") or q)[:200],
            "value": (str(raw["value"]) if raw.get("value") not in
                      (None, "") else None),
            "status": "unverified",
            "guard_note": "",
            "sources": sources,
        })
    tier_slots = [(s, {"host": _host_of(s["url"]),
                       "provider": s["provider"]})
                  for c in norm_claims for s in c["sources"]
                  if not s["trust_tier"]]
    verdict = _judge([fact for _, fact in tier_slots],
                     _claim_facts(norm_claims), space_id=space)
    for (source, _), tier in zip(tier_slots, verdict["tiers"]):
        source["trust_tier"] = tier
    conflicts = _apply_verdict(norm_claims, verdict)
    counts = verdict["counts"]
    status, reason = verdict["run_status"], verdict["run_reason"]
    run = {
        "run_id": uuid.uuid4().hex[:16],
        "space_id": space,
        "task_id": str(task_id or ""),
        "session_id": str(session_id or ""),
        "question": q[:500],
        "status": status,
        "not_found_reason": reason if status != "supported" else "",
        "claims": norm_claims,
        "conflicts": conflicts,
        "counts": counts,
        "provider_errors": [str(e)[:200] for e in (provider_errors or [])],
        "created_at": now,
        "checked_at": now,
    }
    with _txn(path):
        state = _load(path)
        state["runs"].append(run)
        _save(state, path)
    return run


def list_runs(*, space_id: str, task_id: str = "", session_id: str = "",
              limit: int = 50,
              path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    rows = [r for r in _load(path)["runs"] if r.get("space_id") == space]
    if task_id:
        rows = [r for r in rows if r.get("task_id") == task_id]
    if session_id:
        rows = [r for r in rows if r.get("session_id") == session_id]
    rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
    from src.common.count_value import nonneg_int

    return rows[:min(nonneg_int(limit, 50), 200)]


def count_runs(*, space_id: str, task_id: str = "", session_id: str = "",
               path: Optional[Path] = None) -> int:
    """过滤后总数（与 list_runs 同口径，不受 limit 截断冒充）。"""
    space = _require_space(space_id)
    rows = [r for r in _load(path)["runs"] if r.get("space_id") == space]
    if task_id:
        rows = [r for r in rows if r.get("task_id") == task_id]
    if session_id:
        rows = [r for r in rows if r.get("session_id") == session_id]
    return len(rows)


def get_run(run_id: str, *, space_id: str,
            path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """跨 Space 与不存在同形（None → HTTP 中立 404）。"""
    space = _require_space(space_id)
    for run in _load(path)["runs"]:
        if run.get("run_id") == run_id and run.get("space_id") == space:
            return run
    return None


def latest_evidence(*, space_id: str, task_id: str = "",
                    session_id: str = "",
                    path: Optional[Path] = None) -> Dict[str, Any]:
    """前端 B 契约面：最近一轮 claims/sources；无记录明说 not_found，
    与「后端未接通」分开（本函数能返回即已接通）。"""
    rows = list_runs(space_id=space_id, task_id=task_id,
                     session_id=session_id, limit=1, path=path)
    if not rows:
        return {"claims": [], "conflicts": [], "status": "not_found",
                "checked_at": _now_iso(),
                "not_found_reason": "该 Space 尚无证据链记录（insufficient）"}
    run = rows[0]
    return {"claims": run["claims"], "conflicts": run["conflicts"],
            "status": run["status"], "run_id": run["run_id"],
            "question": run["question"], "counts": run["counts"],
            "provider_errors": run["provider_errors"],
            "checked_at": run["checked_at"],
            "not_found_reason": run["not_found_reason"]}


def status(*, space_id: str,
           path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    rows = [r for r in _load(path)["runs"] if r.get("space_id") == space]
    by_status = {s: sum(1 for r in rows if r.get("status") == s)
                 for s in CLAIM_STATUSES}
    latest = max(rows, key=lambda r: str(r.get("created_at") or ""),
                 default=None)
    return {"runs": len(rows), "by_status": by_status,
            "claims": sum(len(r.get("claims") or []) for r in rows),
            "sources": sum(len(c.get("sources") or [])
                           for r in rows for c in r.get("claims") or []),
            "latest_status": latest["status"] if latest else "",
            "latest_question": latest["question"] if latest else "",
            "latest_at": latest["created_at"] if latest else ""}


def _fill_tiers(sources: List[Dict[str, Any]]) -> None:
    """学术源分档同样归 TS 核心，一次 IPC 批量定档。"""
    if not sources:
        return
    verdict = _judge(
        [{"host": _host_of(s.get("url") or ""),
          "provider": str(s.get("provider") or "")} for s in sources], [])
    for source, tier in zip(sources, verdict["tiers"]):
        source["trust_tier"] = tier


# ---------------------------------------------------------------- 学术源
def _http_get_json(url: str, timeout: float) -> Any:
    req = urllib.request.Request(
        url, headers={"User-Agent": _USER_AGENT,
                      "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read(_MAX_BODY_BYTES + 1)
    if len(body) > _MAX_BODY_BYTES:
        raise EvidenceError("响应超限")
    return json.loads(body.decode("utf-8", "replace"))


def _safe_provider_error(exc: BaseException) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, (TimeoutError,)):
        return "timeout"
    if isinstance(exc, urllib.error.URLError):
        return "network unreachable"
    return type(exc).__name__


def search_openalex(query: str, limit: int = 5,
                    timeout: float = _FETCH_TIMEOUT,
                    getter: Optional[Callable[[str, float], Any]] = None,
                    ) -> Dict[str, Any]:
    """OpenAlex 公开 API（无 Key）。失败诚实降级：sources=[]+error。"""
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"search": query, "per-page": max(1, min(limit, 10))})
    try:
        data = (getter or _http_get_json)(url, timeout)
    except Exception as exc:  # noqa: BLE001 - 按源降级不翻整轮
        return {"provider": "openalex", "sources": [],
                "error": _safe_provider_error(exc)}
    out = []
    for work in (data.get("results") or [])[:limit]:
        doi = str(work.get("doi") or "")
        link = doi or str(work.get("id") or "")
        if not link:
            continue
        inv = work.get("abstract_inverted_index") or {}
        words = sorted(((pos, w) for w, poss in inv.items()
                        for pos in poss)) if isinstance(inv, dict) else []
        abstract = " ".join(w for _, w in words)[:_MAX_EXCERPT_CHARS]
        out.append({
            "title": str(work.get("display_name") or link)[:300],
            "url": link, "publisher": "OpenAlex",
            "excerpt": abstract or str(work.get("display_name") or ""),
            "published_at": str(work.get("publication_date") or ""),
            "provider": "openalex",
            "file_version": doi,
        })
    _fill_tiers(out)
    return {"provider": "openalex", "sources": out, "error": ""}


def search_crossref(query: str, limit: int = 5,
                    timeout: float = _FETCH_TIMEOUT,
                    getter: Optional[Callable[[str, float], Any]] = None,
                    ) -> Dict[str, Any]:
    """Crossref 公开 API（无 Key）。失败诚实降级同 OpenAlex。"""
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(
        {"query": query, "rows": max(1, min(limit, 10))})
    try:
        data = (getter or _http_get_json)(url, timeout)
    except Exception as exc:  # noqa: BLE001
        return {"provider": "crossref", "sources": [],
                "error": _safe_provider_error(exc)}
    items = ((data.get("message") or {}).get("items") or [])
    out = []
    for item in items[:limit]:
        doi = str(item.get("DOI") or "")
        link = str(item.get("URL") or (f"https://doi.org/{doi}"
                                       if doi else ""))
        if not link:
            continue
        title = " ".join(item.get("title") or []) or link
        abstract = re.sub(r"<[^>]+>", " ",
                          str(item.get("abstract") or ""))
        excerpt = re.sub(r"\s+", " ", abstract).strip() \
            or f"{title} (DOI: {doi})" if doi else title
        date_parts = ((item.get("published") or {}).get("date-parts")
                      or [[None]])[0]
        published = "-".join(str(p) for p in date_parts if p)
        out.append({
            "title": title[:300], "url": link, "publisher": "Crossref",
            "excerpt": excerpt[:_MAX_EXCERPT_CHARS],
            "published_at": published, "provider": "crossref",
            "file_version": doi,
        })
    _fill_tiers(out)
    return {"provider": "crossref", "sources": out, "error": ""}


# ---------------------------------------------------------------- 深读
class _GuardedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # https 跳 http 静默降级丢 TLS 完整性，证据原文不得这样抓。
        if (urllib.parse.urlsplit(req.full_url).scheme == "https"
                and urllib.parse.urlsplit(newurl).scheme == "http"):
            raise EvidenceError("来源链接重定向从 https 降级到 http，已拒绝抓取")
        _assert_fetchable(newurl)
        return super().redirect_request(req, fp, code, msg, headers,
                                        newurl)


def _assert_fetchable(url: str) -> None:
    if not _valid_url(url):
        raise EvidenceError("来源链接不合法，已拒绝抓取")
    from src.ai.net_guard import (assert_safe_runtime_target,
                                  request_uses_proxy)

    assert_safe_runtime_target(url, context="证据链深读",
                               proxied=request_uses_proxy(url))


def fetch_excerpt(url: str, timeout: float = _FETCH_TIMEOUT,
                  opener: Any = None) -> Dict[str, Any]:
    """抓原文并经 Trafilatura 唯一权威提取摘录；失败抛错由调用方
    诚实降级为 snippet 证据（标注 extract_method，不冒充深读）。"""
    _assert_fetchable(url)
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    open_fn = opener.open if opener is not None else \
        urllib.request.build_opener(_GuardedRedirect()).open
    with open_fn(req, timeout=timeout) as resp:
        body = resp.read(_MAX_BODY_BYTES + 1)
        ctype = str(resp.headers.get("Content-Type") or "")
    if len(body) > _MAX_BODY_BYTES:
        raise EvidenceError("原文超限，未深读")
    text = body.decode("utf-8", "replace")
    if "html" in ctype or text.lstrip()[:1] == "<":
        from src.common.web_extract import extract_web_article

        article = extract_web_article(text)
        return {"excerpt": article.text[:_MAX_EXCERPT_CHARS],
                "title": article.title or "",
                "published_at": article.date or "",
                "extract_method": article.method}
    return {"excerpt": re.sub(r"\s+", " ", text).strip()
            [:_MAX_EXCERPT_CHARS], "title": "", "published_at": "",
            "extract_method": "plaintext"}


def research(*, space_id: str, question: str,
             claims: Optional[Sequence[Dict[str, Any]]] = None,
             task_id: str = "", session_id: str = "",
             max_results: int = 6, include_scholarly: bool = True,
             deep_read_top: int = 3,
             path: Optional[Path] = None) -> Dict[str, Any]:
    """真研究一轮：既有 web_research 三源 + OpenAlex/Crossref，
    深读排前来源挂摘录，落账本。调用方给 claims 时按其
    evidence_urls 把本轮真抓到的来源挂上（挂不上即无证据守卫
    降级，编造链接不入账）；不给则每源一条「来源称」结论。
    联网检索关闭/全源失败 → not_found run 明说，不编来源。"""
    from src.ai import web_research

    space = _require_space(space_id)
    q = str(question or "").strip()
    if not q:
        raise EvidenceError("研究问题不能为空")
    errors: List[str] = []
    sources: List[Dict[str, Any]] = []
    if not web_research.enabled():
        errors.append("联网检索未开启（JARVIS_WEB_RESEARCH / 界面开关）")
    else:
        report = web_research.search(q, limit=max(1, min(max_results, 12)))
        if report.error:
            errors.append(f"web_research: {report.error}"[:200])
        for item in report.sources:
            sources.append({
                "title": item.title, "url": item.url, "site": item.site,
                "excerpt": item.snippet, "published_at": item.published_at,
                "provider": "web_research", "extract_method": "snippet"})
    if include_scholarly:
        phrase = web_research.build_search_phrase(q) or q
        for fn in (search_openalex, search_crossref):
            result = fn(phrase, limit=5)
            if result["error"]:
                errors.append(f"{result['provider']}: {result['error']}")
            sources.extend(result["sources"])
    # 去重保序（同 URL 只挂一次证据）
    seen, deduped = set(), []
    for src in sources:
        if src["url"] and src["url"] not in seen:
            seen.add(src["url"])
            deduped.append(src)
    sources = deduped
    # 深读排前 web 来源：摘录升级为原文提取，失败保留 snippet 并标注
    read = 0
    for src in sources:
        if read >= max(0, deep_read_top):
            break
        if src.get("provider") != "web_research":
            continue
        read += 1
        try:
            deep = fetch_excerpt(src["url"])
            if deep["excerpt"]:
                src.update(deep)
                if deep["title"]:
                    src["title"] = deep["title"]
        except Exception as exc:  # noqa: BLE001 - 单篇降级不翻整轮
            errors.append(f"深读失败 {src['url']}: "
                          f"{_safe_provider_error(exc)}"[:200])
    by_url = {s["url"]: s for s in sources}
    if claims:
        built = []
        for raw in claims:
            attached = [by_url[u] for u in
                        (raw.get("evidence_urls") or []) if u in by_url]
            attached.extend(s for s in (raw.get("sources") or [])
                            if isinstance(s, dict)
                            and s.get("url") in by_url)
            built.append({**raw, "sources": attached})
    else:
        built = [{
            "text": f"来源《{s['title']}》称：{s['excerpt'][:200]}",
            "topic": q, "sources": [s],
        } for s in sources if s.get("excerpt")]
    return record_run(space_id=space, question=q, claims=built,
                      task_id=task_id, session_id=session_id,
                      provider_errors=errors, path=path)
