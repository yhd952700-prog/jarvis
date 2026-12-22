"""DeepSearch 式多轮研究：拆子问题 → 多轮搜 → 深读 → 带来源的报告。

本模块只做**编排**，不另起搜索：两条腿全是已合线的现成能力——

* ``web_search`` 背后的 :mod:`src.ai.web_research`（免 Key 三源：HN / GitHub /
  arXiv），第一轮与跟进轮的搜索都走它；
* 真浏览器（``browser_navigate`` + ``browser_read``），第二轮深读排前
  的来源全文。

双引擎 150A：编排判定（子问题选取、轮次/结果数钳制、跟进词
排序与首个未含选取、来源去重计数、深读数钳制、终局聚合）
唯一权威在 TS 核心 sidecar/src/deep-research-judgement.ts
（IPC research.deep，global_legacy 信封），本模块只提取
typed facts（等值码/长度/字典序秩/停用数字含入探针/转换
outcome/计数）并本地回填原文——问题、标题、词、URL 不进
IPC。正则切分/词提取、搜索深读 IO、来源归一、报告组装
留 Python 数据面；核心不可用 fail-closed 抛错，不编造
研究结论（搜索/深读腿级失败仍如实记 trace 不抛）。

X 实时（``x_search_recent``）**未提供**：须走 X 官方 API（pay-per-use，
无免费层），开户/充值待 Hughes 裁定；Phase 4 stubs 线已删 DeepSearch
的 X 腿与 ``include_x`` 入口，报告里的 ``x_status`` 恒为 ``skipped``、
费用恒为 0.0（字段保留只为结构兼容）。

诚实边界（不假装）：

* 报告里的每条结论都有来源 URL；没有来源的子问题进「未确认项」，
  不编答案、不拿模型知识冒充检索结果。
* fixture 只存在于测试里：注入的 ``search_fn`` / ``read_fn``
  才是测试的 fake；默认路径一律走真实服务，失败就诚实报错。
* 零来源时整轮 ``ok=False``（``no_sources``），但 trace（子问题、各轮
  查询、各源错误）照常返回，供调用方如实转告用户。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence
from src._time import utc_now_iso_aware_seconds as _now_iso
from src.common.as_dict import AsDictMixin

MAX_SUB_QUESTIONS = 4
MAX_ROUNDS = 3
DEFAULT_MAX_RESULTS = 6
DEEP_READ_TOP = 3
DEEP_READ_EXCERPT_CHARS = 2000

#: 子问题切分只认显式分隔符，不按空白切（英文问句按空白切会碎成词）。
_SPLIT_RE = re.compile(r"[，,、；;、]+|和|与|及|以及|and|&|\+")
#: 跟进词提取：3 字以上字母数字串或 2 字以上中文串。
_WORD_RE = re.compile(r"[A-Za-z0-9]{3,}|[\u4e00-\u9fff]{2,}")

_STOPWORDS = frozenset(
    {
        # 英文虚词与研究动作词
        "the", "and", "for", "with", "from", "that", "this", "what",
        "how", "why", "when", "which", "about", "latest", "recent",
        "cost", "costs", "price", "compare", "comparison", "versus", "best",
        # 中文虚词与研究动作词
        "什么", "怎么", "如何", "为什么", "最新", "最近", "成本", "价格",
        "对比", "比较", "多少", "哪些", "怎么样",
    }
)


def _conversion_fact(value) -> dict[str, Any]:
    """int 转换 outcome 事实（钳制/回落判定归 TS 核心）。"""
    try:
        return {"kind": "ok", "value": str(int(value))}
    except OverflowError:
        return {"kind": "overflow"}
    except (TypeError, ValueError):
        return {"kind": "type_value_error"}


def _codes(values) -> tuple:
    """等值码提取：同文同码，原文不进 IPC。"""
    codes: dict[str, int] = {}
    out = []
    for value in values:
        if value not in codes:
            codes[value] = len(codes)
        out.append(codes[value])
    return out, codes


def _plan(question, sub_questions, max_rounds, max_results):
    """子问题选取 + 参数钳制判定归 TS 核心；只提取事实。"""
    from src.dual_engine import deep_research as contract

    q = (question or "").strip().rstrip("？?。.")
    explicit = bool(sub_questions)
    if explicit:
        extra = [str(s).strip() for s in sub_questions]
    else:
        extra = [part.strip() for part in _SPLIT_RE.split(q)]
    candidates = [q] + extra
    codes, _ = _codes(candidates)
    verdict = contract.judge("plan_research", contract.GLOBAL_SPACE, {
        "question_present": bool(q),
        "explicit": explicit,
        "candidates": [
            {"key": code, "length": len(text)}
            for code, text in zip(codes, candidates, strict=True)
        ],
        "rounds": _conversion_fact(max_rounds),
        "limit": _conversion_fact(max_results),
    })
    if verdict["error_kind"] == "overflow":
        raise OverflowError("cannot convert float infinity to integer")
    subs = [candidates[index] for index in verdict["selected"]]
    return subs, verdict["rounds_wanted"], verdict["limit"]


def decompose(question: str, sub_questions: Optional[Sequence[str]] = None) -> List[str]:
    """确定性拆子问题：问题本身恒为第 0 个；其余按显式分隔符切分或取调用方给的。

    上限 ``MAX_SUB_QUESTIONS`` 个，去重保序；空问题返回空列表。
    选取判定归 TS 核心，核心不可用 fail-closed。
    """
    subs, _, _ = _plan(question, sub_questions, 2, DEFAULT_MAX_RESULTS)
    return subs


def _word_facts(titles, contained_in: str | None = None):
    """跟进词事实提取：词等值码/字典序秩/停用数字含入探针。"""
    words: list[str] = []
    for title in titles:
        for word in _WORD_RE.findall(title or ""):
            words.append(word.lower() if word.isascii() else word)
    codes, by_word = _codes(words)
    rank = {word: index for index, word in enumerate(sorted(by_word))}
    haystack = contained_in.lower() if contained_in is not None else None
    facts = [
        {
            "code": code,
            "rank": rank[word],
            "is_digit": word.isdigit(),
            "is_stopword": word in _STOPWORDS,
            "contained": bool(
                haystack is not None and word.lower() in haystack),
        }
        for code, word in zip(codes, words, strict=True)
    ]
    by_code = {code: word for word, code in by_word.items()}
    return facts, by_code


def _follow_up_terms(titles: Sequence[str], limit: int = 3) -> List[str]:
    """从一批标题里提炼高频实词（去停用词），供第二轮跟进查询用。

    排除/频次排序/截取判定归 TS 核心，核心不可用 fail-closed。
    """
    import operator

    from src.dual_engine import deep_research as contract

    facts, by_code = _word_facts(titles)
    verdict = contract.judge("pick_followups", contract.GLOBAL_SPACE, {
        "gate_applies": False,
        "rounds_wanted": 0,
        "source_count": 0,
        "limit": operator.index(limit),
        "groups": [{"words": facts}],
    })
    return [by_code[code] for code in verdict["groups"][0]["ranked"]]


def _as_source_dicts(result: Any, kind: str = "web") -> List[Dict[str, Any]]:
    """把三种返回形态统一成来源 dict 列表：ResearchReport / SourceItem 列表 / dict 列表。"""
    items: List[Any] = []
    if result is None:
        return []
    if hasattr(result, "sources"):
        items = list(result.sources or [])
    elif isinstance(result, dict) and isinstance(result.get("sources"), list):
        items = list(result["sources"])
    elif isinstance(result, (list, tuple)):
        items = list(result)
    out: List[Dict[str, Any]] = []
    for item in items:
        if isinstance(item, dict):
            url = str(item.get("url") or "").strip()
            if not url:
                continue
            out.append(
                {
                    "title": str(item.get("title") or item.get("text") or "")[:200],
                    "url": url,
                    "site": str(item.get("site") or ""),
                    "published_at": str(item.get("published_at") or item.get("created_at") or ""),
                    "snippet": str(item.get("snippet") or item.get("text") or "")[:500],
                    "kind": str(item.get("kind") or kind),
                    "live": bool(item.get("live", True)),
                }
            )
        elif hasattr(item, "url") and hasattr(item, "title"):
            url = str(getattr(item, "url") or "").strip()
            if not url:
                continue
            out.append(
                {
                    "title": str(getattr(item, "title") or "")[:200],
                    "url": url,
                    "site": str(getattr(item, "site") or ""),
                    "published_at": str(getattr(item, "published_at") or ""),
                    "snippet": str(getattr(item, "snippet") or "")[:500],
                    "kind": kind,
                    "live": True,
                }
            )
    return out


def _default_search(query: str, limit: int) -> Any:
    """默认搜索腿：联网检索未开启时诚实返回空报告，不编来源。"""
    from . import web_research

    if not web_research.enabled():
        return web_research.ResearchReport(
            query=query,
            search_phrase=query,
            fetched_at=_now_iso(),
            sources=[],
            providers=[],
            ok=False,
            error="联网检索未开启（JARVIS_WEB_RESEARCH / 界面开关），不编来源",
        )
    return web_research.search(query, limit=limit)


def _default_read(url: str) -> Dict[str, Any]:
    """默认深读腿：真浏览器打开 URL 读正文（只读，不提交）。"""
    from .tools.browser_tools import BrowserError, get_default_session

    session = get_default_session()
    nav = session.navigate(url)
    if not nav.get("ok", True) and nav.get("status") not in (None, "", "ok"):
        raise BrowserError(f"打开失败：{nav.get('error') or nav.get('status')}")
    return session.read()


@dataclass
class DeepResearchReport(AsDictMixin):
    """一轮 DeepSearch 的结构化结果：结论必有来源，无来源必进未确认项。"""

    question: str
    sub_questions: List[str] = field(default_factory=list)
    rounds: List[Dict[str, Any]] = field(default_factory=list)
    findings: List[Dict[str, Any]] = field(default_factory=list)
    sources: List[Dict[str, Any]] = field(default_factory=list)
    unconfirmed: List[str] = field(default_factory=list)
    x_status: str = "skipped"
    estimated_cost_usd: float = 0.0
    fetched_at: str = ""
    ok: bool = False
    error: str = ""


def run(
    question: str,
    *,
    sub_questions: Optional[Sequence[str]] = None,
    max_rounds: int = 2,
    max_results: int = DEFAULT_MAX_RESULTS,
    deep_read_top: int = DEEP_READ_TOP,
    search_fn: Optional[Callable[[str, int], Any]] = None,
    read_fn: Optional[Callable[[str, Dict[str, Any]]]] = None,
) -> DeepResearchReport:
    """跑一轮 DeepSearch。搜索/深读腿级失败记进 round trace 与
    error 不抛；判定核心不可用 fail-closed 抛错，不编造报告。"""
    from src.dual_engine import deep_research as contract

    fetched_at = _now_iso()
    q = (question or "").strip()
    subs, rounds_wanted, limit = _plan(
        q, sub_questions, max_rounds, max_results)

    search = search_fn or _default_search
    read = read_fn or _default_read

    by_url: dict[str, dict[str, Any]] = {}
    found_for: dict[str, list[str]] = {sq: [] for sq in subs}
    url_codes: dict[str, int] = {}
    code_urls: dict[int, str] = {}
    round_queries: list[list[str]] = []
    round_counts: list[list[int]] = []
    errors: list[str] = []

    def _code(url: str) -> int:
        if url not in url_codes:
            url_codes[url] = len(url_codes)
            code_urls[url_codes[url]] = url
        return url_codes[url]

    def _collect(query_text: str, sub_q: str, round_no: int) -> int:
        try:
            result = search(query_text, limit)
        except Exception as exc:  # noqa: BLE001 - 腿级隔离，单腿失败不翻整轮
            errors.append(f"R{round_no} 搜「{query_text}」失败：{exc}"[:200])
            return 0
        new_items = _as_source_dicts(result, kind="web")
        verdict = contract.judge(
            "collect_sources", contract.GLOBAL_SPACE, {
                "existing": [_code(url) for url in by_url],
                "found": [_code(url)
                          for url in found_for.setdefault(sub_q, [])],
                "items": [_code(item["url"]) for item in new_items],
            })
        for index in verdict["insert_indices"]:
            item = new_items[index]
            by_url[item["url"]] = dict(item)
            by_url[item["url"]]["deep_read"] = False
            by_url[item["url"]]["deep_read_excerpt"] = ""
        for code in verdict["found_append"]:
            found_for[sub_q].append(code_urls[code])
        return verdict["count"]

    # R1：问题 + 每个子问题各搜一次。
    r1_queries = list(subs)
    round_queries.append(r1_queries)
    round_counts.append([_collect(sq, sq, 1) for sq in r1_queries])

    # R2：跟进查询（R1 标题提炼的实词）+ 深读排前的来源全文。
    # 门与跟进词选取判定归 TS 核心。
    groups = []
    group_words = []
    for sq in subs:
        titles = [by_url[u]["title"] for u in found_for.get(sq, [])]
        facts, by_code = _word_facts(titles, contained_in=sq)
        groups.append({"words": facts})
        group_words.append(by_code)
    verdict = contract.judge("pick_followups", contract.GLOBAL_SPACE, {
        "gate_applies": True,
        "rounds_wanted": rounds_wanted,
        "source_count": len(by_url),
        "limit": 3,
        "groups": groups,
    })
    if verdict["run_round2"]:
        followups: dict[str, str] = {}
        for sq, group, by_code in zip(
                subs, verdict["groups"], group_words, strict=True):
            if group["selected"] >= 0:
                followups[sq] = f"{sq} {by_code[group['selected']]}"
        round_queries.append(list(followups.values()))
        round_counts.append([
            _collect(fq, sq, 2) for sq, fq in followups.items()])
        try:
            deep_fact: dict[str, Any] = {
                "kind": "ok", "value": str(int(deep_read_top))}
        except (TypeError, ValueError, OverflowError) as exc:
            deep_fact = {
                "kind": "error",
                "error_kind": {
                    "TypeError": "type",
                    "ValueError": "value",
                    "OverflowError": "overflow",
                }[type(exc).__name__],
            }
        deep_verdict = contract.judge(
            "deep_read_limit", contract.GLOBAL_SPACE,
            {"value": deep_fact})
        if deep_verdict["error_kind"] is not None:
            raise {
                "type": TypeError,
                "value": ValueError,
                "overflow": OverflowError,
            }[deep_verdict["error_kind"]](
                f"invalid deep_read_top: {deep_read_top!r}")
        deep_read_errors: list[str] = []
        for url in list(by_url)[:deep_verdict["limit"]]:
            try:
                page = read(url)
                text = str((page or {}).get("text") or "").strip()
                by_url[url]["deep_read"] = bool(text)
                by_url[url]["deep_read_excerpt"] = text[:DEEP_READ_EXCERPT_CHARS]
                if not text:
                    deep_read_errors.append(f"深读 {url} 无正文")
            except Exception as exc:  # noqa: BLE001 - 单篇深读失败不翻整轮
                deep_read_errors.append(f"深读 {url} 失败：{exc}"[:200])
        if deep_read_errors:
            errors.extend(deep_read_errors)

    # X 腿已删（Phase 4 stubs 线）：X 实时未提供，DeepSearch 只有 web 搜
    # 索 + 浏览器深读两条腿；x_status 恒为 skipped、费用恒为 0.0（字段
    # 保留只为 as_dict 结构兼容，不代表 X 可用）。
    x_status = "skipped"
    x_cost = 0.0

    sources = list(by_url.values())
    final = contract.judge("judge_finalize", contract.GLOBAL_SPACE, {
        "found_counts": [len(found_for.get(sq, [])) for sq in subs],
        "source_count": len(sources),
        "error_count": len(errors),
        "round_counts": round_counts,
    })
    rounds = [
        {"round": index + 1, "queries": queries,
         "new_sources": total}
        for index, (queries, total) in enumerate(
            zip(round_queries, final["round_totals"], strict=True))
    ]
    findings = [
        {
            "sub_question": sq,
            "source_urls": list(found_for.get(sq, [])),
            "source_count": len(found_for.get(sq, [])),
        }
        for sq in subs
    ]
    unconfirmed = [subs[index] for index in final["unconfirmed"]]
    ok = final["ok"]
    return DeepResearchReport(
        question=q,
        sub_questions=subs,
        rounds=rounds,
        findings=findings,
        sources=sources,
        unconfirmed=unconfirmed,
        x_status=x_status,
        estimated_cost_usd=round(x_cost, 4),
        fetched_at=fetched_at,
        ok=ok,
        error={
            "none": "",
            "joined": "；".join(errors),
            "default": "多轮检索没有返回任何来源",
        }[final["error_kind"]],
    )


def format_report(report: DeepResearchReport) -> str:
    """确定性 Markdown 报告：结论按子问题分组、每条带 [n] 引用；无模型参与。"""
    lines = [f"# 研究报告：{report.question}", ""]
    if not report.ok:
        lines.append(f"未完成：{report.error or '没有返回任何来源'}。")
        lines.append("")
    index = {url: n for n, url in enumerate([s["url"] for s in report.sources], start=1)}
    for finding in report.findings:
        sq = finding["sub_question"]
        urls = finding["source_urls"]
        lines.append(f"## {sq}")
        if not urls:
            lines.append("- 未找到来源，见「未确认项」。")
        else:
            for url in urls:
                src = next((s for s in report.sources if s["url"] == url), None)
                title = (src or {}).get("title") or url
                lines.append(f"- [{index[url]}] {title}")
        lines.append("")
    lines.append("## 来源")
    if not report.sources:
        lines.append("- 无")
    else:
        for src in report.sources:
            n = index[src["url"]]
            deep = "（已深读全文）" if src.get("deep_read") else ""
            published = f"，发布于 {src['published_at']}" if src.get("published_at") else ""
            lines.append(
                f"{n}. {src['title']} — {src.get('site') or ''} — {src['url']}{published}{deep}"
            )
    lines.append("")
    lines.append("## 未确认项")
    if not report.unconfirmed:
        lines.append("- 无")
    else:
        for item in report.unconfirmed:
            lines.append(f"- {item}")
    lines.append("")
    lines.append(
        f"抓取时间 {report.fetched_at}；X 实时未提供。"
    )
    return "\n".join(lines)
