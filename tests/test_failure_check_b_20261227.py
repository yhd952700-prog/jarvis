"""failure-check-b guards: summary failure-record shapes fail closed."""
from __future__ import annotations

from unittest.mock import patch

from src.ai import llm_support as ls

SECRET = "SECRETXYZ"


def _compose(goal, records, generator=None):
    with patch.object(ls, "_retry_advice", return_value=""):
        return ls.compose_execution_summary(goal, records, generator)


def test_bad_rows_do_not_crash_or_poison():
    out = _compose("目标", ["bad", None, 42,
                            {"name": "甲", "status": "failed",
                             "error": "boom"}])
    assert "甲" in out and "boom" in out
    assert _compose("目标", "abc")
    assert _compose("目标", {"name": "甲"})


def test_container_fields_never_ride_repr():
    out = _compose("目标", [{"name": {"k": SECRET}, "status": "completed",
                             "result": "产出文本内容足够长了",
                             "assigned_employee": {"k": SECRET}}])
    assert SECRET not in out
    prompts = []

    def gen(prompt):
        prompts.append(prompt)
        return "结论：部分完成。未检索到来源。"

    out = _compose({"k": SECRET},
                   [{"name": {"k": SECRET}, "status": "completed",
                     "result": "产出文本内容足够长了",
                     "capability": {"k": SECRET},
                     "assigned_employee": {"k": SECRET}},
                    {"name": "乙", "status": "failed",
                     "error": {"k": SECRET}}],
                   generator=gen)
    assert SECRET not in out
    assert prompts and SECRET not in prompts[0]


def test_visibility_bad_rows_and_containers():
    with patch.object(ls, "_retry_advice", return_value=""):
        out = ls._ensure_failure_visibility(
            "全部完成", ["bad", {"name": {"k": SECRET},
                                  "error": {"k": SECRET}}])
    assert SECRET not in out and "没有完成" in out


def test_scrub_container_and_huge_read_empty_or_bounded():
    assert ls.scrub_unverified_staff_mentions({"k": SECRET}, []) == ""
    assert SECRET not in ls.scrub_unverified_staff_mentions(
        {"k": SECRET}, [{"k": SECRET}])
    assert len(ls.scrub_unverified_staff_mentions("长" * 100000, [])) <= 10000
    # legit multiline summary survives
    assert "第一行" in ls.scrub_unverified_staff_mentions(
        "第一行\n第二行", [])
