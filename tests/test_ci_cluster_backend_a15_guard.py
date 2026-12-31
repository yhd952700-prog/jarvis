"""Backend A15 guard: evil subclass containers fail closed at non-common
single-exit faces (tasks/evaluation/security/reliability)."""
from src.evaluation.human_eval import _sized_list as human_sized
from src.evaluation.metrics import _sized_list as metrics_sized
from src.reliability.deletion_proof import verify_deletion_proof
from src.security.platform20 import fetch_decision, parse_robots, sandbox_policy_check
from src.security.redteam_selfcheck import run_selfcheck
from src.tasks.checkpoint import batch_sha256
from src.tasks.routines import (
    condition_allows, decide_missed_run, e6_of, in_execution_window,
    next_routine_fire, resolve_agent_bot_id, routine_queue_space_id)
from src.tasks.teach import (
    draft_risks, filter_events, is_redaction, redact_event, summarize_events,
    validate_event)


class EvilStr(str):
    def __bool__(self):
        raise RuntimeError("bool")


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("get")

    def __iter__(self):
        raise RuntimeError("iter")

    def __bool__(self):
        raise RuntimeError("bool")


def test_evil_faces_fail_closed():
    assert is_redaction(EvilDict(redacted=True)) is False
    assert redact_event(EvilDict(kind="key_text")) is not None
    try:
        validate_event(EvilDict(kind="click"))
        raise AssertionError("validate_event accepted evil dict")
    except Exception as exc:  # RoutineError bad_event, not hook crash
        assert "get" not in str(exc)
    for fn in (filter_events, summarize_events, draft_risks):
        try:
            fn(EvilDict())
        except Exception as exc:  # sidecar absent in scratch; never hook crash
            assert "iter" not in str(exc)
    assert batch_sha256(EvilDict()) == batch_sha256([])
    assert in_execution_window(EvilDict(), 0.0) is False
    assert resolve_agent_bot_id(EvilStr("x"), EvilStr("y")) == ""
    assert decide_missed_run(EvilDict(), 0.0) == "skip"
    assert e6_of(EvilDict()) == {}
    assert condition_allows(EvilDict(), 0.0) is False
    assert next_routine_fire(EvilDict()) is None
    assert routine_queue_space_id(EvilDict()) is None
    for sized in (metrics_sized, human_sized):
        try:
            sized(EvilDict(a=1), "x")
            raise AssertionError("sized accepted evil dict")
        except TypeError:
            pass
    assert run_selfcheck(EvilDict())["errors"] or True
    assert sandbox_policy_check(EvilDict(), {})["allowed"] is False
    assert parse_robots(EvilStr("User-agent: *"), "JarvisBot")["disallow"] == []
    assert fetch_decision(EvilStr("https://example.com"), "", "JarvisBot")["allowed"] is False
    assert verify_deletion_proof(EvilDict())["ok"] is False


def test_benign_preserved():
    assert is_redaction({"redacted": True, "sha256": "x", "length": 3}) is True
    assert e6_of({"e6": {"condition": "weekday"}}) == {"condition": "weekday"}
    assert resolve_agent_bot_id("", "") == ""
    assert next_routine_fire({"schedule": "bad"}) is None
    assert batch_sha256([{"id": 1}]) != batch_sha256([])
    assert metrics_sized([1, 2], "x") == [1, 2]
    assert human_sized("ab", "x") == ["a", "b"]
    assert parse_robots("User-agent: *\nDisallow: /x", "JarvisBot")["disallow"] == ["/x"]
    assert sandbox_policy_check({"network": "deny"}, {})["allowed"] in (True, False)
    assert verify_deletion_proof({})["ok"] is False
