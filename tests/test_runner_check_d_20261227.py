"""runner-check-d: verdict reconciliation + exact/secret facts."""
from __future__ import annotations

import pytest

from src.common.runner_value import (
    judged_runner_params,
    judged_runner_space,
    runner_verdict_or_none,
)
from src.dual_engine import code_runner_judgement as m

SECRET = "sk-proj-" + "A" * 40
BIDI = "a\u202eb"


def test_params_known_facts_only_secret_bidi_rejected():
    req = m.build_request("code_runner_judgement", "global_legacy", {
        "phase": "availability", "available": False,
        "note": SECRET, "extra": {"x": SECRET}})
    assert SECRET not in repr(req)
    assert req["params"] == {"phase": "availability",
                             "available": False}
    assert judged_runner_params({"phase": SECRET}) is None
    assert judged_runner_params({"phase": BIDI}) is None
    assert judged_runner_params({"available": "false"}) is None
    assert judged_runner_params(
        {"error_source": SECRET}) is None
    assert judged_runner_params({"value": {
        "kind": "int", "value": "9" * 100000}}) is None
    assert judged_runner_params({"value": {
        "kind": "int", "value": "12x"}}) is None
    assert judged_runner_space(SECRET) is None
    assert judged_runner_space(BIDI) is None
    assert m.envelope_space_id(SECRET) == "global_legacy"


def test_verdict_reconciles_with_staged_facts():
    # Tampered verdict cannot fake availability/outcome success.
    assert runner_verdict_or_none(
        {"action": "proceed"},
        {"phase": "availability", "available": False,
         "reason_truthy": False}) is None
    assert runner_verdict_or_none(
        {"action": "unavailable_default"},
        {"phase": "availability", "available": False,
         "reason_truthy": False}) == {
             "action": "unavailable_default"}
    assert runner_verdict_or_none(
        {"action": "proceed"},
        {"phase": "outcome", "success": False,
         "error_truthy": True, "rejected": False}) is None
    assert runner_verdict_or_none(
        {"action": "failed", "msg_form": "status_value"},
        {"phase": "outcome", "success": False,
         "error_truthy": True, "rejected": False}) is None
    assert runner_verdict_or_none(
        {"action": "clamped", "value": "999"},
        {"phase": "timeout_first",
         "value": {"kind": "int", "value": "5"}}) is None
    assert runner_verdict_or_none(
        {"action": "clamped", "value": "5"},
        {"phase": "timeout_first",
         "value": {"kind": "int", "value": "5"}}) == {
             "action": "clamped", "value": "5"}
    assert runner_verdict_or_none(
        {"action": "raise", "source": SECRET},
        {"phase": "outcome",
         "error_source": "outcome_probe"}) is None
    assert runner_verdict_or_none(
        {"action": "parsed"},
        {"phase": "result_form", "raw_truthy": True,
         "parse_outcome": "fallback"}) is None


def test_verdict_exact_bounded_no_alias_secret():
    class EvilDict(dict):
        def get(self, k, d=None):
            return "proceed"

    assert runner_verdict_or_none(
        EvilDict(action="proceed"),
        {"phase": "availability", "available": True}) is None
    verdict = {"action": "proceed", "note": SECRET}
    assert runner_verdict_or_none(
        verdict, {"phase": "availability",
                  "available": True}) is None
    assert runner_verdict_or_none(
        {"action": "x" * 100000}) is None


def test_unwrap_sidecar_secret_neutral():
    class EvilDict(dict):
        def get(self, k, d=None):
            return True

    with pytest.raises(m.CodeRunnerContractError):
        m.unwrap_response(EvilDict(ok=True, result=1))
    with pytest.raises(m.CodeRunnerRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "CodeRunnerCoreError", "reason": "bad_phase",
            "message": SECRET, "params": {"note": SECRET}}})
    assert SECRET not in str(e.value)
    assert SECRET not in repr(e.value.params)

    class Fake:
        def call(self, *a, **k):
            raise Exception(
                f"CodeRunnerCoreError[bad_phase]: {SECRET}")

    out = m.sidecar_transport(Fake())({
        "space_id": "global_legacy",
        "method": "code_runner_judgement", "params": {}})
    assert SECRET not in repr(out)
