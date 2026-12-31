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

from src.common.redirect_guard import CredentialSafeRedirectHandler
from src.common import evidence_value as evv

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


class EvidenceChainError(ValueError):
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
    EvidenceChainError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"runs": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise EvidenceChainError(
            f"证据链账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise EvidenceChainError(
            "证据链账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise EvidenceChainError("证据链账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("runs", []), list):
        raise EvidenceChainError("证据链账本已损坏（runs 形状非法），原文件保留。")
    # 存量坏行读面清洗跳过（不回写）：一条坏行不崩整账本，
    # 重复 run_id 首条为准。
    raw["runs"] = evv.clean_runs(raw["runs"])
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
    space = evv.space_or_empty(space_id)
    if not space:
        raise EvidenceChainError("证据 run 必须带 space_id（Space 隔离，fail-closed）")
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
    # 判定归 evidence_value -> url_parse 唯一权威。
    return evv.valid_http_url(url)


def normalize_source(raw: Dict[str, Any], *, fetched_at: str = "",
                     _defer_tier: bool = False,
                     ) -> Dict[str, Any]:
    """把一条来源证据规范化；链接/摘录缺一即标 invalid（不丢弃、
    不补造，守卫据此拒绝 supported）。形状判定归 evidence_value：
    非字符串字段不 str() 化成 repr 证据，抓取时间必须是真日期。"""
    if type(raw) is not dict:
        raw = {}
    url = evv.text_or_empty(raw.get("url"), evv.MAX_URL, single_line=True)
    if url and not evv.valid_http_url(url):
        url = ""
    excerpt = re.sub(r"\s+", " ",
                     evv.text_or_empty(
                         raw.get("excerpt") or raw.get("snippet"),
                         evv.MAX_EXCERPT)).strip()[:_MAX_EXCERPT_CHARS]
    kind = evv.text_or_empty(raw.get("kind"), 32, single_line=True).lower() \
        or "web"
    if kind not in SOURCE_KINDS:
        kind = ""
    provider = evv.text_or_empty(raw.get("provider"), 128, single_line=True)
    tier = evv.text_or_empty(
        raw.get("trust_tier"), 32, single_line=True).lower()
    if tier not in TRUST_TIERS:
        tier = "" if _defer_tier else classify_tier(url, provider)
    stance = evv.text_or_empty(
        raw.get("stance"), 32, single_line=True).lower() or "supports"
    if stance not in STANCES:
        stance = "contradicts"
    sha = evv.text_or_empty(raw.get("sha256"), 128, single_line=True).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        sha = hashlib.sha256(
            f"{url}\n{excerpt}".encode("utf-8")).hexdigest() \
            if excerpt else ""
    stamp = evv.stamp_or_empty(raw.get("fetched_at"), fetched=True) or \
        evv.stamp_or_empty(fetched_at, fetched=True)
    # claim-check: traversal/absolute file paths and non-http
    # screenshot URLs never read as valid evidence, never ride.
    file_path = evv.safe_file_path_or_empty(raw.get("file_path"))
    screenshot_url = evv.text_or_empty(raw.get("screenshot_url"),
                                       evv.MAX_URL, single_line=True)
    if not evv.valid_http_url(screenshot_url):
        screenshot_url = ""
    publisher = evv.text_or_empty(
        raw.get("publisher") or raw.get("site"), 200, single_line=True)
    if not publisher and url:
        try:
            publisher = urllib.parse.urlsplit(url).hostname or ""
        except ValueError:
            publisher = ""
    judged = {
        "source_id": evv.id_or_empty(raw.get("source_id"))
        or uuid.uuid4().hex[:16],
        "title": evv.text_or_empty(raw.get("title"), evv.MAX_TITLE,
                                   single_line=True) or url[:300],
        "url": url,
        "publisher": publisher,
        "excerpt": excerpt,
        "fetched_at": stamp,
        "published_at": evv.stamp_or_empty(raw.get("published_at")),
        "trust_tier": tier,
        "stance": stance,
        "kind": kind,
        "file_path": file_path,
        "file_version": evv.text_or_empty(
            raw.get("file_version") or raw.get("version"), 256,
            single_line=True),
        "sha256": sha,
        "screenshot_url": screenshot_url,
        "provider": provider,
        "extract_method": evv.text_or_empty(
            raw.get("extract_method"), 128, single_line=True),
        "valid": False,
    }
    judged["valid"] = evv.source_valid(judged)
    return judged


def _norm_value(value: Any) -> str:
    return evv.norm_claim_text(value)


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
            "topic": evv.text_or_empty(claim.get("topic"), evv.MAX_TOPIC,
                                       single_line=True) or "_default",
            "value": value,
            "sources": [{
                "valid": s.get("valid") is True,
                "stance": evv.text_or_empty(s.get("stance"), 32,
                                            single_line=True),
                "excerpt_contains_value": evv.value_in_excerpt(
                    claim.get("value"), s.get("excerpt")),
            } for s in evv.dict_rows(claim.get("sources"),
                                     evv.MAX_SOURCES)],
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
    # claim-check: caller-reported valid/status/extra keys never
    # trusted; claims rebuilt whitelist in place, sources
    # normalized (validity recomputed) like record_run.
    rows = claims[:evv.MAX_CLAIMS] if type(claims) in (list, tuple) \
        else []
    judged_claims = []
    for raw in rows:
        if type(raw) is not dict:
            continue
        sources = [normalize_source(s, _defer_tier=True)
                   for s in evv.dict_rows(
                       raw.get("sources") or raw.get("evidence"),
                       evv.MAX_SOURCES)]
        judged = {
            "claim_id": evv.id_or_empty(raw.get("claim_id"))
            or uuid.uuid4().hex[:16],
            "text": evv.text_or_empty(raw.get("text"), evv.MAX_TEXT),
            "topic": evv.text_or_empty(raw.get("topic"),
                                       evv.MAX_TOPIC,
                                       single_line=True),
            "value": evv.claim_value_or_none(raw.get("value")),
            "status": "unverified",
            "guard_note": "",
            "sources": sources,
        }
        raw.clear()
        raw.update(judged)
        judged_claims.append(raw)
    verdict = _judge([], _claim_facts(judged_claims),
                     space_id=space_id)
    return _apply_verdict(judged_claims, verdict)


def record_run(*, space_id: str, question: str,
               claims: Sequence[Dict[str, Any]],
               task_id: str = "", session_id: str = "",
               provider_errors: Optional[Sequence[str]] = None,
               path: Optional[Path] = None) -> Dict[str, Any]:
    """把一轮研究结论+证据落单一账本，状态由守卫裁定不由调用方报。"""
    space = _require_space(space_id)
    q = evv.text_or_empty(question, evv.MAX_QUESTION)
    if not q:
        raise EvidenceChainError("研究问题不能为空")
    if claims is not None and not isinstance(claims, (list, tuple)):
        raise EvidenceChainError("claims 必须是列表")
    now = _now_iso()
    norm_claims: List[Dict[str, Any]] = []
    seen_claims, seen_sources = set(), set()
    for raw in evv.dict_rows(claims, evv.MAX_CLAIMS):
        text = evv.text_or_empty(raw.get("text"), evv.MAX_TEXT)
        if not text:
            continue
        sources = [normalize_source(s, fetched_at=now, _defer_tier=True)
                   for s in evv.dict_rows(
                       raw.get("sources") or raw.get("evidence"),
                       evv.MAX_SOURCES)]
        for source in sources:
            if source["source_id"] in seen_sources:
                source["source_id"] = uuid.uuid4().hex[:16]
            seen_sources.add(source["source_id"])
        claim_id = evv.id_or_empty(raw.get("claim_id")) \
            or uuid.uuid4().hex[:16]
        if claim_id in seen_claims:
            claim_id = uuid.uuid4().hex[:16]
        seen_claims.add(claim_id)
        norm_claims.append({
            "claim_id": claim_id,
            "text": text,
            "topic": evv.text_or_empty(raw.get("topic"), evv.MAX_TOPIC,
                                       single_line=True) or q[:200],
            "value": evv.claim_value_or_none(raw.get("value")),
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
        "task_id": evv.id_or_empty(task_id),
        "session_id": evv.id_or_empty(session_id),
        "question": q[:500],
        "status": status,
        "not_found_reason": reason if status != "supported" else "",
        "claims": norm_claims,
        "conflicts": conflicts,
        "counts": counts,
        "provider_errors": evv.provider_errors_or_empty(provider_errors),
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
    task_id, session_id = evv.id_or_empty(task_id), evv.id_or_empty(session_id)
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
    task_id, session_id = evv.id_or_empty(task_id), evv.id_or_empty(session_id)
    if task_id:
        rows = [r for r in rows if r.get("task_id") == task_id]
    if session_id:
        rows = [r for r in rows if r.get("session_id") == session_id]
    return len(rows)


def get_run(run_id: str, *, space_id: str,
            path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """跨 Space 与不存在同形（None → HTTP 中立 404）。"""
    space = _require_space(space_id)
    run_id = evv.id_or_empty(run_id)
    if not run_id:
        return None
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
          "provider": evv.text_or_empty(s.get("provider"), 128,
                                        single_line=True)}
         for s in sources], [])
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
        raise EvidenceChainError("响应超限")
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
    limit = evv.bounded_int(limit, 5, 1, 10)
    query = evv.text_or_empty(query, 500, single_line=True)
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"search": query, "per-page": limit})
    try:
        data = (getter or _http_get_json)(
            url, evv.timeout_or_default(timeout))
    except Exception as exc:  # noqa: BLE001 - 按源降级不翻整轮
        return {"provider": "openalex", "sources": [],
                "error": _safe_provider_error(exc)}
    out = []
    results = data.get("results") if isinstance(data, dict) else None
    for work in evv.dict_rows(results, limit):
        doi = evv.text_or_empty(work.get("doi"), evv.MAX_URL,
                                single_line=True)
        link = doi or evv.text_or_empty(work.get("id"), evv.MAX_URL,
                                        single_line=True)
        if not link:
            continue
        inv = work.get("abstract_inverted_index")
        words = []
        if isinstance(inv, dict):
            for word, positions in list(inv.items())[:2000]:
                if not isinstance(word, str) or not isinstance(
                        positions, (list, tuple)):
                    continue
                words.extend((pos, word) for pos in positions
                             if isinstance(pos, int)
                             and not isinstance(pos, bool) and pos >= 0)
            words.sort()
        abstract = " ".join(w for _, w in words)[:_MAX_EXCERPT_CHARS]
        title = evv.text_or_empty(work.get("display_name"), evv.MAX_TITLE,
                                  single_line=True)
        out.append({
            "title": title or link[:300],
            "url": link, "publisher": "OpenAlex",
            "excerpt": abstract or title,
            "published_at": evv.stamp_or_empty(
                work.get("publication_date")),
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
    limit = evv.bounded_int(limit, 5, 1, 10)
    query = evv.text_or_empty(query, 500, single_line=True)
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(
        {"query": query, "rows": limit})
    try:
        data = (getter or _http_get_json)(
            url, evv.timeout_or_default(timeout))
    except Exception as exc:  # noqa: BLE001
        return {"provider": "crossref", "sources": [],
                "error": _safe_provider_error(exc)}
    message = data.get("message") if isinstance(data, dict) else None
    items = message.get("items") if isinstance(message, dict) else None
    out = []
    for item in evv.dict_rows(items, limit):
        doi = evv.text_or_empty(item.get("DOI"), 512, single_line=True)
        link = evv.text_or_empty(item.get("URL"), evv.MAX_URL,
                                 single_line=True) or (
            f"https://doi.org/{doi}" if doi else "")
        if not link:
            continue
        raw_title = item.get("title")
        if isinstance(raw_title, str):
            title = evv.text_or_empty(raw_title, evv.MAX_TITLE,
                                      single_line=True)
        elif isinstance(raw_title, (list, tuple)):
            title = " ".join(
                t for t in (evv.text_or_empty(x, evv.MAX_TITLE,
                                              single_line=True)
                            for x in raw_title[:10]) if t)
        else:
            title = ""
        title = title or link
        abstract = re.sub(r"<[^>]+>", " ",
                          evv.text_or_empty(item.get("abstract"), 10000))
        excerpt = re.sub(r"\s+", " ", abstract).strip() \
            or (f"{title} (DOI: {doi})" if doi else title)
        published_obj = item.get("published")
        date_parts = published_obj.get("date-parts") \
            if isinstance(published_obj, dict) else None
        first = date_parts[0] if isinstance(date_parts, (list, tuple)) \
            and date_parts else []
        parts = [p for p in first if isinstance(p, int)
                 and not isinstance(p, bool) and p > 0] \
            if isinstance(first, (list, tuple)) else []
        published = "-".join(str(p) for p in parts[:3])
        out.append({
            "title": title[:300], "url": link, "publisher": "Crossref",
            "excerpt": excerpt[:_MAX_EXCERPT_CHARS],
            "published_at": published, "provider": "crossref",
            "file_version": doi,
        })
    _fill_tiers(out)
    return {"provider": "crossref", "sources": out, "error": ""}


# ---------------------------------------------------------------- 深读
class _GuardedRedirect(CredentialSafeRedirectHandler):
    """逐跳复检 + https 降级一律拒（判定归 redirect_guard 权威；
    拒绝保 EvidenceChainError，调用方按抓取失败诚实降级）。"""

    def __init__(self):
        super().__init__(refuse_downgrade=True,
                         refusal_error=lambda m: EvidenceChainError(m))

    def validate_target(self, url):
        _assert_fetchable(url)


def _assert_fetchable(url: str) -> None:
    if not _valid_url(url):
        raise EvidenceChainError("来源链接不合法，已拒绝抓取")
    from src.ai.net_guard import (assert_safe_runtime_target,
                                  request_uses_proxy)

    assert_safe_runtime_target(url, context="证据链深读",
                               proxied=request_uses_proxy(url))


def fetch_excerpt(url: str, timeout: float = _FETCH_TIMEOUT,
                  opener: Any = None) -> Dict[str, Any]:
    """抓原文并经 Trafilatura 唯一权威提取摘录；失败抛错由调用方
    诚实降级为 snippet 证据（标注 extract_method，不冒充深读）。"""
    url = evv.text_or_empty(url, evv.MAX_URL, single_line=True)
    timeout = evv.timeout_or_default(timeout)
    _assert_fetchable(url)
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    open_fn = opener.open if opener is not None else \
        urllib.request.build_opener(_GuardedRedirect()).open
    with open_fn(req, timeout=timeout) as resp:
        body = resp.read(_MAX_BODY_BYTES + 1)
        ctype = str(resp.headers.get("Content-Type") or "")
    if len(body) > _MAX_BODY_BYTES:
        raise EvidenceChainError("原文超限，未深读")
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
    q = evv.text_or_empty(question, evv.MAX_QUESTION)
    if not q:
        raise EvidenceChainError("研究问题不能为空")
    max_results = evv.bounded_int(max_results, 6, 1, 12)
    deep_read_top = evv.bounded_int(deep_read_top, 3, 0, 12)
    include_scholarly = include_scholarly is True
    errors: List[str] = []
    sources: List[Dict[str, Any]] = []
    if not web_research.enabled():
        errors.append("联网检索未开启（JARVIS_WEB_RESEARCH / 界面开关）")
    else:
        report = web_research.search(q, limit=max_results)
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
        for raw in evv.dict_rows(claims, evv.MAX_CLAIMS):
            urls = raw.get("evidence_urls")
            attached = [by_url[u] for u in urls[:evv.MAX_SOURCES]
                        if type(u) is str and u in by_url] \
                if type(urls) in (list, tuple) else []
            # claim-check: caller sources only name a fetched URL;
            # the fetched source itself attaches, never the
            # caller-supplied excerpt riding a real link.
            for s in evv.dict_rows(raw.get("sources"),
                                   evv.MAX_SOURCES):
                fetched = by_url.get(
                    evv.text_or_empty(s.get("url"), evv.MAX_URL,
                                      single_line=True))
                if fetched is not None and fetched not in attached:
                    attached.append(fetched)
            built.append({**raw, "sources": attached})
    else:
        built = [{
            "text": f"来源《{s['title']}》称：{s['excerpt'][:200]}",
            "topic": q, "sources": [s],
        } for s in sources if s.get("excerpt")]
    return record_run(space_id=space, question=q, claims=built,
                      task_id=task_id, session_id=session_id,
                      provider_errors=errors, path=path)
