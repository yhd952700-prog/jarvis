"""verdict-check-d: entity/injection space, outcome alias,
params space disagreement, evil params keys, shadow error name."""
from src.common.verdict_value import (
    judged_verdict_outcome,
    judged_verdict_params,
    judged_verdict_space,
    verdict_error_parts,
)
from src.dual_engine.verification_verdict import (
    VerificationVerdictContractError,
    build_request,
    unwrap_response,
)


def test_space_entity_injection_case():
    for bad in ("&#110;ull", "role&#58;alice", "alice&#59;bob",
                "alice&sol;bob", "alice;bob", "alice|bob",
                "alice/bob", "alice:bob", "alice,bob",
                "alice<bob", "alice?bob", "alice#bob",
                "alice\\bob", "global&#95;legacy"):
        assert judged_verdict_space(bad) is None, bad
    assert judged_verdict_space("GLOBAL_LEGACY") == "global_legacy"
    assert judged_verdict_space("Global_Legacy") == "global_legacy"
    assert judged_verdict_space("caf\u00e9") == "caf\u00e9"
    assert judged_verdict_space("alice-1") == "alice-1"


def test_outcome_exact_copy_no_second_payload():
    outcome = {"outcome": {"verdict": "failed", "score": -0.0}}
    ok, result = judged_verdict_outcome(outcome)
    outcome["outcome"]["verdict"] = "verified"
    assert ok and result == {"verdict": "failed", "score": 0.0}
    assert judged_verdict_outcome(
        {"outcome": 1, "error": "refused"}) == (False, None)
    assert judged_verdict_outcome(
        {"%6futcome": 1}) == (False, None)
    assert judged_verdict_outcome(
        {"outcome": {"score": float("nan")}}) == (False, None)
    assert judged_verdict_outcome(
        {"outcome": {"n": 10 ** 5000}}) == (False, None)


def test_params_space_disagreement_refused():
    for params in ({"space_id": "bob"},
                   {"\uff53pace_id": "bob"},
                   {"verification_verdict_space_id": "bob"},
                   {"space%5fid": "bob"}):
        try:
            build_request("verdict", "alice", params)
        except VerificationVerdictContractError:
            pass
        else:
            raise AssertionError(params)
    req = build_request("verdict", "alice", {"space_id": "alice"})
    assert req["space_id"] == "alice"


def test_params_encoded_duplicate_and_evil_key():
    assert judged_verdict_params(
        {"a": 1, "&#97;": 2}) is None
    assert judged_verdict_params(
        {"x": {"a": 1, "%61": 2}}) is None

    class Evil(str):
        # Hashable at insertion, hook raises on any later hash:
        # judgement must never re-hash a params key.
        def __hash__(self):
            if getattr(self, "_seen", False):
                raise RuntimeError("hook")
            self._seen = True
            return str.__hash__(self)

    assert judged_verdict_params({Evil("a"): 1, "b": 2}) == {"a": 1, "b": 2}
    assert judged_verdict_params({"x": {Evil("a"): 1}}) == {"x": {"a": 1}}


def test_error_name_shadow_reads_core():
    for name in ("Verificati\u043enVerdictCoreError",
                 "VerificationVerdictCoreErro&#114;"):
        parts = verdict_error_parts(
            {"name": name, "reason": "bad", "message": "no"})
        assert parts["name"] == "VerificationVerdictCoreError"
        try:
            unwrap_response({"ok": False, "error": {
                "name": name, "reason": "bad", "message": "no"}})
        except Exception as exc:
            assert getattr(exc, "reason", None) == "bad"
        else:
            raise AssertionError(name)
