"""Bot 可调用的 DeepSearch 多轮研究工具（能力阶段，宪章决定 ④ 第七项）。

本模块只提供**一件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

一件工具（capability ``research.deep``）：
================  ==============================================
``deep_research`` 拆子问题 → 多轮搜 + 深读 → 带来源引用的报告
================  ==============================================

诚实边界（不假装）：
- 编排器在 ``src/ai/deep_research.py``：两条腿全是已合线的现成能力
  （web_search 免 Key 三源 / 真浏览器深读），不另造搜索；X 实时未提供，
  不含 X 腿。
- 零来源时 ``success`` 为 False（``no_sources``），但 trace 照常返回。
- fixture 只存在于测试里（注入的 ``_search`` / ``_read``）；
  默认路径一律走真实服务。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import deep_research as _deep_research_mod
from src.ai.deep_research import DeepResearchReport, format_report


# --- dual199 A: deep-research-tool judgement sole authority is the
# TS core sidecar/src/deep-research-tool-judgement.ts (IPC
# deep_research.tool, global_legacy envelope). The wrapper below is
# a thin adapter: staged probes in the old order (a failing gate
# never probes later operands) extracting typed facts only (probe
# booleans, numeric decimal strings, probe error kind/source); the
# question string never crosses IPC and error text is refilled
# locally from the verdict. The orchestrator run and format_report
# stay Python data plane. Core unavailable raises (fail-closed);
# no verdict is fabricated locally.


def _judge(phase: str, facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    """One staged judgement call; a probe exception the
    core selects is re-raised locally in the old order."""
    from src.dual_engine.deep_research_tool_judgement import judge

    verdict = judge(
        "deep_research_tool_judgement", {"phase": phase, **facts})
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return verdict


def _int_gate(phase: str, value: Any) -> int:
    """Probe ``int(value)`` in the old order; the TS core
    decides the failure default / re-raise form."""
    errors: dict[str, BaseException] = {}
    try:
        facts: dict[str, Any] = {"value_text": str(int(value))}
    except (TypeError, ValueError):
        facts = {"error_kind": "fail"}
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts = {"error_kind": "raise", "error_probe": "probe"}
    verdict = _judge(phase, facts, errors)
    return int(verdict["value"])


def deep_research(
    question: str = "",
    sub_questions: Optional[List[str]] = None,
    max_rounds: int = 2,
    max_results: int = 6,
    _search: Any = None,
    _read: Any = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """多轮研究：给一个问题，出带来源引用的结构化报告 + Markdown。"""
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {}
    stripped: Any = None
    try:
        facts["question_truthy"] = bool(question)
        if facts["question_truthy"]:
            selected = question
        else:
            kw_value = kwargs.get("q")
            facts["kw_truthy"] = bool(kw_value)
            selected = kw_value if facts["kw_truthy"] else ""
        stripped = selected.strip()
        facts["stripped_nonempty"] = bool(stripped)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["probe"] = exc
        facts["error_source"] = "probe"
    verdict = _judge("question_gate", facts, errors)
    if verdict["action"] == "fail_empty":
        return {
            "success": False,
            "status": "failed",
            "error": "请提供 question 参数（要研究的问题）。",
        }
    rounds = _int_gate("rounds_gate", max_rounds)
    limit = _int_gate("limit_gate", max_results)
    report: DeepResearchReport = _deep_research_mod.run(
        stripped,
        sub_questions=sub_questions,
        max_rounds=rounds,
        max_results=limit,
        search_fn=_search,
        read_fn=_read,
    )
    errors, facts = {}, {}
    ok_success: Any = None
    try:
        ok_success = report.ok
        facts["status_ok"] = bool(report.ok)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["ok_probe"] = exc
        facts["error_source"] = "ok_probe"
        _judge("outcome_gate", facts, errors)
    question_out = report.question
    report_dict = report.as_dict()
    report_markdown = format_report(report)
    try:
        facts["final_ok"] = bool(report.ok)
    except Exception as exc:  # probe failure: core selects re-raise
        errors["ok_probe"] = exc
        facts["error_source"] = "ok_probe"
    verdict = _judge("outcome_gate", facts, errors)
    out: dict[str, Any] = {
        "success": ok_success,
        "status": verdict["status"],
        "question": question_out,
        "report": report_dict,
        "report_markdown": report_markdown,
    }
    if verdict["include_error"]:
        out["error"] = report.error
    return out
