"""ci-check-cluster-a45: non-first parameter garbage must not crash.

Probe mutated every non-first parameter of public *_value faces from a
valid baseline; key/forbidden/cap/max_bytes/services/roles/pattern/
binary/runs_key/binaries/preset_args/prefix/start/method garbage crashed
23 faces with TypeError/AttributeError.  Each face now judges the
parameter exact-type first and reads its existing garbage form.
Internal _budget/_cache recursion params excluded by口径.
"""
import re

import pytest

from src.common import (
    aggregate_value, alert_value, computer_value, crm_value,
    diagnostics_value, enterprise_value, executor_value, failure_value,
    import_value, installer_value, member_value, pagerduty_value,
    policy_value, quit_value, subtitle_value, upgrade_value,
)

GARBAGE = ["false", None, [], {}, 1.5, float("nan"), True, b"x"]


def test_key_garbage_reads_garbage_form():
    for g in GARBAGE:
        assert aggregate_value.aggregate_verdict_count({}, g) is None
        assert aggregate_value.aggregate_verdict_float({}, g) is None
        assert failure_value.failure_verdict_text({}, g) == ""
        assert subtitle_value.verdict_flag({"a": True}, g) is False
    assert subtitle_value.verdict_flag({"a": True}, "a") is True


def test_container_param_garbage():
    assert computer_value.forbidden_keys({"a": 1}, None) == {"a"}
    assert computer_value.forbidden_keys(
        {"a": 1}, frozenset({"b"})) == set()
    with pytest.raises(ValueError):
        crm_value.filename_or_raise("alice.txt", "doc", forbidden=None)
    assert crm_value.filename_or_raise("alice.txt", "doc") == "alice.txt"
    with pytest.raises(ValueError):
        enterprise_value.ent_service("alice", None)
    assert member_value.team_member_row_out({"role": "dev"}, "false") is None
    with pytest.raises(ValueError):
        pagerduty_value.pagerduty_string_list_or_raise(
            ["alice"], "tags", pattern="false")
    assert pagerduty_value.pagerduty_string_list_or_raise(
        ["alice"], "tags", pattern=re.compile("a.*")) == ["alice"]


def test_cap_and_status_param_garbage(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("alice", encoding="utf-8")
    for g in GARBAGE:
        assert diagnostics_value.tail_bytes(f, g) == b""
        assert diagnostics_value.bounded_read_text(f, g) == ""
        assert import_value.judged_label_or("alice", "dflt", cap=g) == "dflt"
        assert upgrade_value.read_bounded_json_file(str(f), cap=g) == (
            "unreadable", None)
    assert diagnostics_value.bounded_read_text(f, 100) == "alice"
    st = policy_value.opponent_status("p", "MIT", None, "n", runs_key=[])
    assert st["installed"] is False and st["runs_agent"] is False
    st = policy_value.cli_tool_status("p", "MIT", "1", None, "n")
    assert st["cli_present"] is False
    st = policy_value.path_tool_status("p", "MIT", None, [], "n")
    assert st["installed"] is False and st["runs_code"] is False
    st = policy_value.preset_status("p", "1", "MIT", None, None, [], "n")
    assert st["preset_args"] == [] and st["runs_code"] is False


def test_misc_param_garbage():
    assert alert_value.alert_tag(None, "alice") == "alice"
    assert executor_value.verb_negated("do not search", "false") is False
    assert installer_value.same_path("/tmp", None) is True
    quit_value.call_quietly(object(), None)  # must not raise
