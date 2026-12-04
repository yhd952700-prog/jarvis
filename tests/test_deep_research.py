"""DeepSearch 多轮研究烟测（能力阶段，宪章决定 ④ 第七项）。

全部 fixture 驱动：注入的 search/read/x 函数只返回本地数据，不碰外网、
不花钱。默认路径（真实 web_search / 真浏览器 / 真 X）不在本文件里调用。
"""

from __future__ import annotations

from src.ai import deep_research
from src.ai.deep_research import DeepResearchReport, decompose, format_report, run
from src.ai.tools.deep_research_tools import deep_research as deep_research_tool
from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
from src.ai.web_research import ResearchReport, SourceItem
from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES

QUESTION = "太阳能和风能的成本对比"


def _src(url, title, site="example.com", snippet=""):
    return {
        "title": title,
        "url": url,
        "site": site,
        "published_at": "2026-12-01",
        "snippet": snippet or title,
        "live": True,
    }


def fixture_search(query, limit=6):
    """按查询关键字返回本地来源；R2 跟进词 fall 命中一条新来源。"""
    out = []
    if "太阳能" in query:
        out.append(_src("https://example.com/solar", "Solar costs fall in 2026"))
    if "风能" in query:
        out.append(_src("https://example.com/wind", "Wind power record output"))
    if "fall" in query:
        out.append(_src("https://example.com/solar-fall", "Why solar costs keep falling"))
    return out[:limit]


def fixture_read(url):
    return {"text": f"全文内容：{url} 的详细正文，足够长以证明深读发生。", "url": url}


def fixture_x_ok(query, max_results=5):
    return {
        "success": True,
        "status": "ok",
        "estimated_cost_usd": 0.01,
        "posts": [
            {
                "url": "https://x.com/solar_daily/status/123",
                "text": "Solar is now the cheapest new power in many markets.",
                "created_at": "2026-12-03T10:00:00Z",
                "live": True,
            }
        ],
    }


def fixture_x_not_configured(query, max_results=5):
    return {"success": False, "status": "not_configured", "error": "未配置 X 凭证"}


def test_decompose_heuristic_and_explicit():
    assert decompose(QUESTION) == [
        "太阳能和风能的成本对比",
        "太阳能",
        "风能的成本对比",
    ]
    assert decompose(QUESTION, ["太阳能成本", "风能成本"]) == [
        "太阳能和风能的成本对比",
        "太阳能成本",
        "风能成本",
    ]
    assert decompose("") == []
    # 上限 4 个（单字片段不足 2 字被丢弃，只留整问；多字片段才切分）
    assert decompose("甲和乙和丙和丁和戊") == ["甲和乙和丙和丁和戊"]
    assert len(decompose("甲甲和乙乙和丙丙和丁丁和戊戊")) == 4


def test_two_round_flow_with_fixtures():
    report = run(
        QUESTION,
        search_fn=fixture_search,
        read_fn=fixture_read,
    )
    assert report.ok is True
    assert len(report.rounds) == 2
    assert report.rounds[0]["round"] == 1
    # R2 跟进查询非空（R1 标题提炼出 fall/output/power）
    assert report.rounds[1]["queries"], "R2 应有跟进查询"
    # 三个不同来源：solar、wind、solar-fall（R2 新来源）
    urls = [s["url"] for s in report.sources]
    assert urls == [
        "https://example.com/solar",
        "https://example.com/wind",
        "https://example.com/solar-fall",
    ]
    # 深读：排前 3 个来源都有摘要
    assert all(s["deep_read"] for s in report.sources)
    assert all("全文内容" in s["deep_read_excerpt"] for s in report.sources)
    # findings 按子问题分组，子问题 0 汇总全部
    by_sq = {f["sub_question"]: f for f in report.findings}
    assert by_sq["太阳能"]["source_count"] >= 1
    assert by_sq["风能的成本对比"]["source_count"] >= 1
    assert report.unconfirmed == []
    md = format_report(report)
    assert "https://example.com/solar" in md
    assert "## 未确认项" in md
    assert "X 状态 skipped" in md


def test_dedupe_across_rounds():
    """R2 跟进查询返回已见 URL 时不重复计数。"""
    seen = {"n": 0}

    def search_dup(query, limit=6):
        seen["n"] += 1
        return [_src("https://example.com/only", "Only source ever")]

    report = run("只查一个", search_fn=search_dup, read_fn=fixture_read)
    assert report.ok is True
    assert len(report.sources) == 1
    assert seen["n"] >= 2  # R1 + R2 都跑了


def test_x_opt_in_ok_merges_posts_and_cost():
    report = run(
        QUESTION,
        include_x=True,
        search_fn=fixture_search,
        read_fn=fixture_read,
        x_fn=fixture_x_ok,
    )
    assert report.ok is True
    assert report.x_status == "ok"
    assert report.estimated_cost_usd == 0.01
    kinds = {s["url"]: s["kind"] for s in report.sources}
    assert kinds["https://x.com/solar_daily/status/123"] == "x"


def test_x_not_configured_skips_gracefully():
    report = run(
        QUESTION,
        include_x=True,
        search_fn=fixture_search,
        read_fn=fixture_read,
        x_fn=fixture_x_not_configured,
    )
    assert report.ok is True  # web 腿有来源，整轮不失败
    assert report.x_status == "not_configured"
    assert report.estimated_cost_usd == 0.0
    assert any("X 实时未接通" in u for u in report.unconfirmed)


def test_no_sources_honest_failure():
    report = run("查无此物", search_fn=lambda q, limit=6: [], read_fn=fixture_read)
    assert report.ok is False
    assert report.error
    assert len(report.rounds) == 1  # 无来源，R2 不跑
    assert report.findings[0]["source_count"] == 0
    assert report.unconfirmed == ["查无此物"]
    md = format_report(report)
    assert "未完成" in md


def test_search_fn_accepts_research_report_shape():
    def search_report(query, limit=6):
        return ResearchReport(
            query=query,
            search_phrase=query,
            fetched_at="2026-12-04T00:00:00+00:00",
            sources=[
                SourceItem(
                    title="Arxiv preprint on solar",
                    url="https://arxiv.org/abs/1234.5678",
                    site="arxiv.org",
                    published_at="2026-11-01",
                    snippet="abstract",
                )
            ],
            providers=["arxiv"],
            ok=True,
        )

    report = run("太阳能论文", search_fn=search_report, read_fn=fixture_read)
    assert report.ok is True
    assert report.sources[0]["url"] == "https://arxiv.org/abs/1234.5678"


def test_tool_wrapper_success_and_empty_question():
    out = deep_research_tool(
        QUESTION, _search=fixture_search, _read=fixture_read
    )
    assert out["success"] is True
    assert out["status"] == "ok"
    assert "https://example.com/solar" in out["report_markdown"]
    assert out["report"]["ok"] is True
    assert deep_research_tool("")["success"] is False
    assert deep_research_tool("")["status"] == "failed"


def test_tool_registered_in_catalog_and_grades():
    names = {entry["name"] for entry in PLUGIN_TOOL_CATALOG}
    assert "deep_research" in names
    assert "deep_research" in {t.name for t in build_plugin_tools()}
    assert "jarvis.research.deep" in CHAT_TOOL_GRADES
    assert CHAT_TOOL_GRADES["jarvis.research.deep"]["default_enabled"] is False


def test_format_report_citations_numbered():
    report = DeepResearchReport(
        question="Q",
        sub_questions=["Q"],
        rounds=[{"round": 1, "queries": ["Q"], "new_sources": 1}],
        findings=[{"sub_question": "Q", "source_urls": ["https://a.example/1"], "source_count": 1}],
        sources=[
            {
                "title": "A",
                "url": "https://a.example/1",
                "site": "a.example",
                "published_at": "",
                "snippet": "",
                "kind": "web",
                "live": True,
                "deep_read": False,
                "deep_read_excerpt": "",
            }
        ],
        unconfirmed=[],
        x_status="skipped",
        estimated_cost_usd=0.0,
        fetched_at="2026-12-04T00:00:00+00:00",
        ok=True,
    )
    md = format_report(report)
    assert "- [1] A" in md
    assert "1. A — a.example — https://a.example/1" in md
