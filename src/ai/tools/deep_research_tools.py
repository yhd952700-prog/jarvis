"""Bot 可调用的 DeepSearch 多轮研究工具（能力阶段，宪章决定 ④ 第七项）。

本模块只提供**一件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

一件工具（capability ``research.deep``）：
================  ==============================================
``deep_research`` 拆子问题 → 多轮搜 + 深读 → 带来源引用的报告
================  ==============================================

诚实边界（不假装）：
- 编排器在 ``src/ai/deep_research.py``：三条腿全是已合线的现成能力
  （web_search 免 Key 三源 / 真浏览器深读 / X 实时 opt-in），不另造搜索。
- X 默认不启用；开启且无凭证时记 ``not_configured``、不让整轮失败，
  费用累进 ``estimated_cost_usd``。
- 零来源时 ``success`` 为 False（``no_sources``），但 trace 照常返回。
- fixture 只存在于测试里（注入的 ``_search`` / ``_read`` / ``_x``）；
  默认路径一律走真实服务。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import deep_research as _deep_research_mod
from src.ai.deep_research import DeepResearchReport, format_report


def deep_research(
    question: str = "",
    sub_questions: Optional[List[str]] = None,
    max_rounds: int = 2,
    include_x: bool = False,
    max_results: int = 6,
    _search: Any = None,
    _read: Any = None,
    _x: Any = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """多轮研究：给一个问题，出带来源引用的结构化报告 + Markdown。"""
    q = (question or kwargs.get("q") or "").strip()
    if not q:
        return {
            "success": False,
            "status": "failed",
            "error": "请提供 question 参数（要研究的问题）。",
        }
    try:
        rounds = int(max_rounds)
    except (TypeError, ValueError):
        rounds = 2
    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        limit = 6
    report: DeepResearchReport = _deep_research_mod.run(
        q,
        sub_questions=sub_questions,
        max_rounds=rounds,
        include_x=bool(include_x),
        max_results=limit,
        search_fn=_search,
        read_fn=_read,
        x_fn=_x,
    )
    out: Dict[str, Any] = {
        "success": report.ok,
        "status": "ok" if report.ok else "no_sources",
        "question": report.question,
        "report": report.as_dict(),
        "report_markdown": format_report(report),
    }
    if not report.ok:
        out["error"] = report.error
    return out
