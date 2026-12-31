"""RTK audit guard (queue 139, design learned).

rtk-ai/rtk: Rust CLI proxy compressing command output before the
agent reads it (failures only, grouped, deduplicated), hook
rewrites shell commands, raw recall/bypass, gain measured in
output bytes not bill. CLI/filters Apache-2.0; engine/ and
proxy/ BUSL-1.1, not taken. Jarvis stricter: registered filter
only, never worse than raw, exit code preserved, failures never
hidden, raw retrievable, rewrite never bypasses approval of the
original command, savings claim labelled output-bytes estimate,
garbage None never filters.
"""
from src.common.context_value import (
    command_output_filter_may_apply,
    judged_command_output_filter,
)

GOOD = dict(
    space_id="space-1",
    command_kind="pytest",
    raw_chars=40000,
    filtered_chars=3000,
    exit_code_preserved=True,
    failures_shown=True,
    raw_retrievable=True,
    approval_on_original=True,
    savings_basis="output_bytes_estimate",
)


def test_registered_filter_applies():
    assert judged_command_output_filter(**GOOD) == "filter"
    assert command_output_filter_may_apply(**GOOD) is True
    for kind in ("git_status", "git_diff", "cargo_test",
                 "ruff", "ls", "grep"):
        assert judged_command_output_filter(
            **{**GOOD, "command_kind": kind}) == "filter"


def test_never_worse_and_failures_never_hidden():
    assert judged_command_output_filter(
        **{**GOOD, "filtered_chars": 40001}
    ) == "refuse_filtered_larger_than_raw"
    assert judged_command_output_filter(
        **{**GOOD, "failures_shown": False}
    ) == "refuse_failures_hidden"
    assert judged_command_output_filter(
        **{**GOOD, "exit_code_preserved": False}
    ) == "refuse_exit_code_changed"
    assert judged_command_output_filter(
        **{**GOOD, "raw_retrievable": False}
    ) == "refuse_raw_not_retrievable"


def test_rewrite_never_bypasses_approval():
    assert judged_command_output_filter(
        **{**GOOD, "approval_on_original": False}
    ) == "refuse_rewrite_bypasses_approval"
    assert judged_command_output_filter(
        **{**GOOD, "command_kind": "rm_rf"}
    ) == "refuse_unregistered_filter"
    assert judged_command_output_filter(
        **{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"


def test_savings_claim_honest():
    assert judged_command_output_filter(
        **{**GOOD, "savings_basis": "bill_reduction"}
    ) == "refuse_savings_claim_unlabelled"
    assert judged_command_output_filter(
        **{**GOOD, "raw_chars": 0}) == "refuse_size_unbounded"
    assert judged_command_output_filter(
        **{**GOOD, "filtered_chars": 0}) == "refuse_size_unbounded"


def test_garbage_none_never_filters():
    for bad in (None, True, 5, [], {}):
        assert judged_command_output_filter(
            **{**GOOD, "command_kind": bad}) is None
    for bad in (None, True, "40000", [], {}):
        assert command_output_filter_may_apply(
            **{**GOOD, "raw_chars": bad}) is False
    assert judged_command_output_filter(
        **{**GOOD, "failures_shown": 1}) is None
