"""gate-check-c 20261227 guards: ops/automation/canary gate adapters.

Residual surfaces: the three dual-engine gate adapters
(ops_guard / automation_gate / canary_gate_judgement)
stringified a container space into IPC, crashed on an
unhashable method / bare params / non-mapping response,
rode secret params and container error reprs, echoed
transport exceptions raw, and let a garbage envelope touch
the sidecar. Caller verdict backfill was unjudged:
forbidden_entry=-1 wrapped to an innocent key, flush /
empty / ok "false" read truthy, a tampered automation
allowed=True opened the gate with every sub-gate closed,
observe bool("false") allowed, and a canary verdict could
ride bypasses_release_gate=True / container decision.
Garbage now fails closed; only the exact TS-core shape
consistent with the staged facts is accepted.
"""
import pytest

SECRET = {"api_key": "sk-fake-secret-123"}


class _Fake:
    def __init__(self, verdicts):
        self.verdicts = list(verdicts)

    def call(self, method, space, params=None):
        return self.verdicts.pop(0)


def _adapters():
    from src.dual_engine import automation_gate, canary_gate_judgement
    from src.dual_engine import ops_guard
    return [ops_guard, automation_gate, canary_gate_judgement]


def test_envelope_and_build_judged():
    for mod in _adapters():
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id(" space-1 ") == "space-1"
        method = sorted(mod.METHODS)[0]
        with pytest.raises(Exception) as exc:
            mod.build_request(["unhashable"], "global_legacy", {})
        assert "unhashable" not in str(exc.value) or \
            "unknown" in str(exc.value)
        with pytest.raises(Exception):
            mod.build_request("nope-" + "x" * 5000,
                              "global_legacy", {})
        req = mod.build_request(
            method, "global_legacy",
            {"api_key": "sk-fake", "keep": 1})
        assert req["params"] == {"keep": 1}
        with pytest.raises(Exception):
            mod.build_request(method, "global_legacy", "bare")
        with pytest.raises(Exception):
            mod.build_request(method, SECRET, {})
        with pytest.raises(Exception):
            mod.build_request(method, "x" * 100000, {})


def test_unwrap_and_transport_judged():
    for mod in _adapters():
        for resp in ["bare", {"ok": False, "error": "bare"},
                     {"ok": False, "error": {
                         "name": SECRET, "message": SECRET,
                         "reason": SECRET, "params": SECRET}}]:
            with pytest.raises(Exception) as exc:
                mod.unwrap_response(resp)
            assert "sk-fake" not in str(exc.value)
        client_cls = [v for k, v in vars(mod).items()
                      if k.endswith("Client")
                      and isinstance(v, type)][0]

        def boom(req):
            raise RuntimeError(f"down {SECRET}")

        with pytest.raises(Exception) as exc:
            client_cls(boom).call(
                sorted(mod.METHODS)[0], "global_legacy", {})
        assert "sk-fake" not in str(exc.value)


def test_sidecar_garbage_never_touches():
    for mod in _adapters():
        seen = []

        class FakeSidecar:
            def call(self, *a, **k):
                seen.append(a)
                return "garbage-outcome"

        transport = mod.sidecar_transport(FakeSidecar())
        with pytest.raises(Exception):
            transport({"space_id": SECRET,
                       "method": sorted(mod.METHODS)[0],
                       "params": {"api_key": "sk-fake"}})
        assert seen == []
        with pytest.raises(Exception) as exc:
            transport({"space_id": "global_legacy",
                       "method": sorted(mod.METHODS)[0],
                       "params": {}})
        assert "sk-fake" not in str(exc.value)


def test_ops_verdict_backfill(monkeypatch):
    from src.dual_engine import ops_guard as og
    import src.ai.ops_console as ops

    def set_ops(verdicts):
        monkeypatch.setattr(og, "default_client",
                           lambda fake=_Fake(verdicts): fake)

    # forbidden_entry wrap/bool/out-of-range/container error:
    # never an innocent key, never a crash, never clean-pass
    for verdict in [
            {"forbidden_entry": -1, "error": None},
            {"forbidden_entry": True, "error": None},
            {"forbidden_entry": 999, "error": None},
            {"forbidden_entry": None, "error": SECRET},
            {"forbidden_entry": None, "error": None,
             "api_key": "sk-fake"},
            {"forbidden_entry": 0, "error": None}]:
        set_ops([verdict])
        with pytest.raises(Exception) as exc:
            ops.assert_owner_clean({"a": 1, "b": 2})
        assert "sk-fake" not in str(exc.value)
        assert "forbidden owner-facing key: b" not in str(exc.value)
    # true forbidden key still caught; clean payload passes
    set_ops([{"forbidden_entry": 1, "error": None}])
    with pytest.raises(ValueError, match="forbidden"):
        ops.assert_owner_clean(
            {"a": 1, sorted(ops.FORBIDDEN_OWNER_KEYS)[0]: 2})
    set_ops([{"forbidden_entry": None, "error": None}])
    ops.assert_owner_clean({"a": {"b": [1, {"c": 2}]}})

    # export format garbage never rides
    for verdict in [
            {"format": SECRET, "content_type": SECRET,
             "error": None},
            {"format": "csv", "content_type": SECRET,
             "error": None},
            {"format": "json", "content_type": "text/csv",
             "error": None}]:
        set_ops([verdict])
        with pytest.raises(Exception) as exc:
            ops.export_drilldown("csv")
        assert "sk-fake" not in str(exc.value)

    # batch verdicts judged against staged counts
    for verdict in [{"max_batch": "garbage", "error": None},
                    {"max_batch": "-5", "error": None},
                    {"max_batch": "999999999999", "error": None},
                    {"max_batch": SECRET, "error": None}]:
        set_ops([verdict])
        with pytest.raises(Exception):
            ops.BatchMerger(lambda ps: ps, max_batch=8)
    set_ops([{"max_batch": "8", "error": None},
             {"flush": "false", "error": None}])
    merger = ops.BatchMerger(lambda ps: ["r"] * len(ps))
    with pytest.raises(Exception):
        merger.add("p1")
    set_ops([{"max_batch": "8", "error": None},
             {"empty": "false", "batch_size": 0, "error": None}])
    merger = ops.BatchMerger(lambda ps: ["r"] * len(ps))
    with pytest.raises(Exception):
        merger.flush()
    set_ops([{"max_batch": "8", "error": None},
             {"empty": False, "batch_size": 1, "error": None},
             {"ok": "false", "error": None}])
    merger = ops.BatchMerger(lambda ps: ["r1", "extra"])
    merger._queue = ["p1"]
    with pytest.raises(Exception):
        merger.flush()


def test_automation_verdict_backfill(monkeypatch):
    from src.dual_engine import automation_gate as ag
    from src.automation.gate import AutomationGate

    gate = AutomationGate(env={},
                          principal_kind_resolver=lambda p: "unknown")
    monkeypatch.setattr(ag, "default_client", lambda fake=_Fake([{
        "allowed": True, "reason": "open", "assembly_open": False,
        "backend_open": False, "principal_open": False,
        "space_open": False, "backend_kind": None,
        "principal_kind": "unknown"}]): fake)
    decision = gate.evaluate("alice")
    assert decision.allowed is False
    assert decision.reason == "core_unavailable"

    from src.automation.observe import ObservationGate
    monkeypatch.setattr(ag, "default_client", lambda fake=_Fake([{
        "allowed": "false", "reason": SECRET, "enabled": "false",
        "principal_open": "false", "principal_kind": SECRET}]): fake)
    observed = ObservationGate(
        principal_kind_resolver=lambda p: "human").evaluate("alice")
    assert observed.allowed is False
    assert "sk-fake" not in observed.reason
    assert "sk-fake" not in observed.principal_kind


def test_canary_verdict_backfill(monkeypatch):
    from src.dual_engine import canary_gate_judgement as cg
    from src.common.canary_gate import decide_canary

    metrics = {"rollout_pct": 50, "error_rate": 0.01,
               "max_error_rate": 0.05, "samples": 1000,
               "min_samples": 100, "channel_from": "a",
               "channel_to": "b"}
    for verdicts in [
            [{"action": "ok"},
             {"action": "decision", "decision": "promote",
              "reason": SECRET, "bypasses_release_gate": True}],
            [{"action": "garbage"},
             {"action": "decision", "decision": SECRET,
              "reason": "x", "bypasses_release_gate": "false"}],
            [{"action": "ok"}, {"action": "refuse", "check": SECRET}],
            ["garbage",
             {"action": "decision", "decision": "promote",
              "reason": "gates passed",
              "bypasses_release_gate": False}],
            # shape-valid but fact-inconsistent: samples suffice
            # and error rate is under the gate, hold is a lie
            [{"action": "ok"},
             {"action": "decision", "decision": "hold",
              "reason": "insufficient samples",
              "bypasses_release_gate": False}]]:
        monkeypatch.setattr(cg, "default_client",
                           lambda fake=_Fake(verdicts): fake)
        with pytest.raises(Exception) as exc:
            decide_canary(dict(metrics))
        assert "sk-fake" not in str(exc.value)
