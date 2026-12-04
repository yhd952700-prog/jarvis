"""DeepSearch 式多轮研究：拆子问题 → 多轮搜 → 深读 → 带来源的报告。

本模块只做**编排**，不另起搜索：三条腿全是已合线的现成能力——

* ``web_search`` 背后的 :mod:`src.ai.web_research`（免 Key 三源：HN / GitHub /
  arXiv），第一轮与跟进轮的搜索都走它；
* 真浏览器（``browser_navigate`` + ``browser_read``），第二轮深读排前
  的来源全文；
* X 实时（``x_search_recent``），**默认不启用**：按条计费且须凭证，
  只有调用方显式 ``include_x=True`` 才查，查不到凭证时记
  ``not_configured``、不让整轮失败。

诚实边界（不假装）：

* 报告里的每条结论都有来源 URL；没有来源的子问题进「未确认项」，
  不编答案、不拿模型知识冒充检索结果。
* fixture 只存在于测试里：注入的 ``search_fn`` / ``read_fn`` / ``x_fn``
  才是测试的 fake；默认路径一律走真实服务，失败就诚实报错。
* 零来源时整轮 ``ok=False``（``no_sources``），但 trace（子问题、各轮
  查询、各源错误）照常返回，供调用方如实转告用户。
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

MAX_SUB_QUESTIONS = 4
MAX_ROUNDS = 3
DEFAULT_MAX_RESULTS = 6
DEEP_READ_TOP = 3
DEEP_READ_EXCERPT_CHARS = 2000
X_MAX_RESULTS = 5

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


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def decompose(question: str, sub_questions: Optional[Sequence[str]] = None) -> List[str]:
    """确定性拆子问题：问题本身恒为第 0 个；其余按显式分隔符切分或取调用方给的。

    上限 ``MAX_SUB_QUESTIONS`` 个，去重保序；空问题返回空列表。
    """
    q = (question or "").strip().rstrip("？?。.")
    out: List[str] = []
    if q:
        out.append(q)
    if sub_questions:
        extra = [str(s).strip() for s in sub_questions if str(s).strip()]
    else:
        extra = [p.strip() for p in _SPLIT_RE.split(q) if p.strip() and len(p.strip()) >= 2]
    for item in extra:
        if item not in out:
            out.append(item)
    return out[:MAX_SUB_QUESTIONS]


def _follow_up_terms(titles: Sequence[str], limit: int = 3) -> List[str]:
    """从一批标题里提炼高频实词（去停用词），供第二轮跟进查询用。"""
    counts: Dict[str, int] = {}
    for title in titles:
        for word in _WORD_RE.findall(title or ""):
            w = word.lower() if word.isascii() else word
            if w.isdigit() or w in _STOPWORDS:
                continue
            counts[w] = counts.get(w, 0) + 1
    ranked = sorted(counts, key=lambda w: (-counts[w], w))
    return ranked[:limit]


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


def _default_x(query: str, max_results: int) -> Dict[str, Any]:
    """默认 X 腿：直接调工具层函数（无凭证时它自己诚实报 not_configured）。"""
    from .tools.x_tools import x_search_recent

    return x_search_recent(query, max_results=max_results)


@dataclass
class DeepResearchReport:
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

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def run(
    question: str,
    *,
    sub_questions: Optional[Sequence[str]] = None,
    max_rounds: int = 2,
    include_x: bool = False,
    max_results: int = DEFAULT_MAX_RESULTS,
    deep_read_top: int = DEEP_READ_TOP,
    search_fn: Optional[Callable[[str, int], Any]] = None,
    read_fn: Optional[Callable[[str], Dict[str, Any]]] = None,
    x_fn: Optional[Callable[[str, int], Dict[str, Any]]] = None,
) -> DeepResearchReport:
    """跑一轮 DeepSearch。永不抛错：腿级失败记进 round trace 与 error。"""
    fetched_at = _now_iso()
    q = (question or "").strip()
    subs = decompose(q, sub_questions)
    try:
        rounds_wanted = int(max_rounds)
    except (TypeError, ValueError):
        rounds_wanted = 2
    rounds_wanted = max(1, min(MAX_ROUNDS, rounds_wanted))
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        limit = DEFAULT_MAX_RESULTS
    limit = max(1, min(12, limit))

    search = search_fn or _default_search
    read = read_fn or _default_read
    x_search = x_fn or _default_x

    by_url: Dict[str, Dict[str, Any]] = {}
    found_for: Dict[str, List[str]] = {sq: [] for sq in subs}
    rounds: List[Dict[str, Any]] = []
    errors: List[str] = []

    def _collect(query_text: str, sub_q: str, round_no: int) -> int:
        try:
            result = search(query_text, limit)
        except Exception as exc:  # noqa: BLE001 - 腿级隔离，单腿失败不翻整轮
            errors.append(f"R{round_no} 搜「{query_text}」失败：{exc}"[:200])
            return 0
        new_items = _as_source_dicts(result, kind="web")
        count = 0
        for item in new_items:
            url = item["url"]
            if url not in by_url:
                by_url[url] = dict(item)
                by_url[url]["deep_read"] = False
                by_url[url]["deep_read_excerpt"] = ""
            if url not in found_for.setdefault(sub_q, []):
                found_for[sub_q].append(url)
            count += 1
        return count

    # R1：问题 + 每个子问题各搜一次。
    r1_queries = list(subs)
    r1_counts: Dict[str, int] = {}
    for sq in r1_queries:
        r1_counts[sq] = _collect(sq, sq, 1)
    rounds.append(
        {"round": 1, "queries": r1_queries, "new_sources": sum(r1_counts.values())}
    )

    # R2：跟进查询（R1 标题提炼的实词）+ 深读排前的来源全文。
    if rounds_wanted >= 2 and by_url:
        followups: Dict[str, str] = {}
        for sq in subs:
            titles = [by_url[u]["title"] for u in found_for.get(sq, [])]
            for term in _follow_up_terms(titles):
                if term.lower() not in sq.lower():
                    followups[sq] = f"{sq} {term}"
                    break
        r2_counts: Dict[str, int] = {}
        for sq, fq in followups.items():
            r2_counts[fq] = _collect(fq, sq, 2)
        rounds.append(
            {
                "round": 2,
                "queries": list(followups.values()),
                "new_sources": sum(r2_counts.values()),
            }
        )
        deep_read_errors: List[str] = []
        for url in list(by_url)[: max(0, int(deep_read_top))]:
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

    # X 腿（opt-in）：只查主问题；无凭证记 not_configured，不失败整轮。
    x_status = "skipped"
    x_cost = 0.0
    if include_x:
        try:
            res = x_search(q, X_MAX_RESULTS)
            if isinstance(res, dict) and res.get("success"):
                posts = res.get("posts") or []
                for post in posts:
                    if not isinstance(post, dict):
                        continue
                    url = str(post.get("url") or "").strip()
                    if not url:
                        continue
                    item = {
                        "title": str(post.get("text") or "")[:200],
                        "url": url,
                        "site": "x.com",
                        "published_at": str(post.get("created_at") or ""),
                        "snippet": str(post.get("text") or "")[:500],
                        "kind": "x",
                        "live": bool(post.get("live", True)),
                    }
                    if url not in by_url:
                        by_url[url] = dict(item)
                        by_url[url]["deep_read"] = False
                        by_url[url]["deep_read_excerpt"] = ""
                    if url not in found_for.setdefault(q, []):
                        found_for[q].append(url)
                x_status = "ok"
                x_cost = float(res.get("estimated_cost_usd") or 0.0)
            elif isinstance(res, dict) and res.get("status") == "not_configured":
                x_status = "not_configured"
            else:
                x_status = "failed"
                errors.append(f"X 检索失败：{(res or {}).get('error') or '未知错误'}"[:200])
        except Exception as exc:  # noqa: BLE001 - X 腿失败不翻整轮
            x_status = "failed"
            errors.append(f"X 检索失败：{exc}"[:200])

    sources = list(by_url.values())
    findings = [
        {
            "sub_question": sq,
            "source_urls": list(found_for.get(sq, [])),
            "source_count": len(found_for.get(sq, [])),
        }
        for sq in subs
    ]
    unconfirmed = [sq for sq in subs if not found_for.get(sq)]
    if include_x and x_status == "not_configured":
        unconfirmed.append("X 实时未接通（无凭证），X 侧结论未核实")

    ok = bool(sources)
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
        error="" if ok else ("；".join(errors) or "多轮检索没有返回任何来源"),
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
        f"抓取时间 {report.fetched_at}；X 状态 {report.x_status}；"
        f"X 预估费用 ${report.estimated_cost_usd:.4f}。"
    )
    return "\n".join(lines)
