"""binding-check-e: residual new shapes (a/b/c/d judged faces
not redone).  Probe temp-only, fake secret, all confirmed
before fix: entity/injection identity second ledger, encoded
secret riding reason/goal, encoded shadow keys reading
unnamed, governance allow/allowed conflict passing estop,
executor outcome shadow faces, garbage-prefix employee scan
hiding a probation Bot as legacy."""
from src.common.binding_value import (
    bot_key_state, executor_item_or_none, executor_out_or_none,
    gate_verdict_or_none, governance_block_or_none,
    judged_id_or_none, reason_or_empty)

FAKE = "sk-" + "A" * 24


def test_entity_injection_identity_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "caf&eacute;", "alice;bob", "alice|bob",
                "alice,bob", "alice?bob", "alice#bob",
                "alice<bob", "alice。bob"):
        assert judged_id_or_none(bad) is None, bad
        assert bot_key_state({"bot_id": bad})[0] == "invalid"
    for good in ("alice", "AT&T", "café", "llama3:8b",
                 "alice@example.com", "员工甲", "a.b"):
        assert judged_id_or_none(good) == good, good


def test_encoded_secret_never_rides():
    for bad in ("%73k-" + "A" * 24, "sk&#45;" + "A" * 24,
                "sk‐" + "A" * 24, "sk‑" + "A" * 24,
                "&#115;k-" + "A" * 24, "\\u0073k-" + "A" * 24,
                "note %73k-" + "A" * 24 + " end"):
        assert reason_or_empty(bad) == "", bad
        assert executor_item_or_none(
            {"description": bad}) is None, bad
        out = executor_out_or_none(
            {"status": "completed", "result_text": bad}, "r")
        assert out["status"] == "failed", bad
    assert reason_or_empty("fish & chips") == "fish & chips"
    assert reason_or_empty("100% coverage") == "100% coverage"
    assert executor_item_or_none(
        {"description": "fish & chips, 100% coverage"})


def test_encoded_shadow_keys_fail_closed():
    for key in ("bot&#95;id", "%62ot_id", "bot%5fid",
                "bot&lowbar;id"):
        assert bot_key_state({key: "mallory"})[0] == "invalid", key
        assert executor_item_or_none(
            {"description": "do x", key: "mallory"}) is None, key
    assert bot_key_state({"bot_id": "alice"}) == ("named", "alice")


def test_governance_conflicting_faces_block():
    assert governance_block_or_none(
        {"allowed": True, "allow": False}) is not None
    assert governance_block_or_none(
        {"allowed": True, "error": "estop"}) is not None
    assert governance_block_or_none(
        {"allowed": True, "blocked_by": "emergency_stop"}
    ) is not None
    assert governance_block_or_none(
        {"allowed": True, "blocked_by": "", "reason": ""}) is None
    assert gate_verdict_or_none(
        {"allowed": True, "error": "nope"}) is None
    assert gate_verdict_or_none(
        {"allowed": True, "reason": "ok"})["allow"] is True


def test_executor_outcome_shadow_faces_fail():
    ok = {"status": "completed", "result_text": "done well"}
    assert executor_out_or_none(ok, "r")["status"] == "completed"
    for extra in ({"Status": "failed"},
                  {"result_text": "done well",
                   "ｒesult_text": "evil"},
                  {"ｔokens_used": 999999},
                  {"ａggregate": {"usage_total": {
                      "tokens_in": 9, "tokens_out": 9,
                      "calls": 9}}}):
        out = executor_out_or_none({**ok, **extra}, "r")
        assert out["status"] == "failed", extra
    usage = executor_out_or_none(
        {**ok, "tokens_used": 3,
         "aggregate": {"usage_total": {
             "tokens_in": 1, "tokens_out": 2, "calls": 1}}},
        "r")["usage"]
    assert usage["total_tokens"] == 3


def test_employee_scan_garbage_prefix(monkeypatch):
    import src.ai.employee_store as store_mod
    from src.ai.pump_binding import _resolve_employee

    class Emp:
        pass

    real = Emp()
    real.name = "alice"
    garbage = []
    for i in range(10001):
        emp = Emp()
        emp.name = f"garbage-{i}"
        garbage.append(emp)

    class Store:
        def load(self, key):
            return None

        def load_many(self, names):
            return garbage + [real]

    monkeypatch.setattr(store_mod, "EmployeeStore", Store)
    assert _resolve_employee("alice") is real
