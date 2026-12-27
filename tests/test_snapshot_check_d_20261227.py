"""snapshot-check-d: dual snapshot adapters judged envelope/verdict."""
import pytest

from src.dual_engine import kernels_snapshot_judgement as k
from src.dual_engine import org_snapshot as o

SECRET = "SECRET-VALUE"


@pytest.mark.parametrize("mod,meth,core", [
    (k, "snapshot", "KernelsSnapshotCoreError"),
    (o, "validate_nodes", "OrgSnapshotCoreError"),
])
def test_envelope_and_build(mod, meth, core):
    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(mod.__dict__[
            [n for n in dir(mod) if n.endswith("ContractError")
             and "Refusal" not in n][0]]):
        mod.build_request([meth], "global_legacy")
    with pytest.raises(Exception) as ei:
        mod.build_request("nope", "global_legacy")
    assert "nope" not in str(ei.value)
    with pytest.raises(Exception):
        mod.build_request(meth, "global_legacy", "bare")
    req = mod.build_request(meth, "global_legacy",
                            {"api_key": SECRET, "phase": "entry"})
    assert SECRET not in repr(req) and req["params"]["phase"] == "entry"
    with pytest.raises(Exception):
        mod.build_request(meth, {"s": SECRET})


@pytest.mark.parametrize("mod,meth,core", [
    (k, "snapshot", "KernelsSnapshotCoreError"),
    (o, "validate_nodes", "OrgSnapshotCoreError"),
])
def test_unwrap_and_sidecar(mod, meth, core):
    for bad in ("bare", {"ok": False, "error": "bare"},
                {"ok": False, "error": {"name": {"s": SECRET},
                                        "message": {"s": SECRET}}}):
        with pytest.raises(Exception) as ei:
            mod.unwrap_response(bad)
        assert SECRET not in str(ei.value)
    # true refusal stays typed
    with pytest.raises(Exception) as ei:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_phase", "message": "no",
            "params": {"api_key": SECRET}}})
    assert getattr(ei.value, "reason", None) == "bad_phase"
    assert SECRET not in repr(getattr(ei.value, "params", {}))
    calls = []

    class S:
        def call(self, *a, **kw):
            calls.append(a)
            return {"outcome": {"outcome": "ok"}}

    with pytest.raises(Exception):
        mod.sidecar_transport(S())(
            {"space_id": {"s": SECRET}, "method": meth, "params": {}})
    assert calls == []

    class S2:
        def call(self, *a, **kw):
            raise RuntimeError(SECRET)

    with pytest.raises(Exception) as ei:
        mod.sidecar_transport(S2())(
            {"space_id": "global_legacy", "method": meth, "params": {}})
    assert SECRET not in str(ei.value)

    class S3:
        def call(self, *a, **kw):
            return "bare"

    with pytest.raises(Exception):
        mod.sidecar_transport(S3())(
            {"space_id": "global_legacy", "method": meth, "params": {}})


def test_verdict_judgement():
    from src.common.snapshot_value import (
        kernels_snapshot_verdict_or_none, org_snapshot_verdict_or_none)
    assert kernels_snapshot_verdict_or_none(
        {"outcome": "present", "has_instance": True}) is not None
    assert kernels_snapshot_verdict_or_none(
        {"outcome": "present", "has_instance": "false"}) is None
    assert kernels_snapshot_verdict_or_none(
        {"outcome": "absent", "has_instance": True}) is None
    assert kernels_snapshot_verdict_or_none("bare") is None
    assert kernels_snapshot_verdict_or_none(
        {"outcome": "include", "include": True,
         "api_key": SECRET}) is None
    assert org_snapshot_verdict_or_none({"outcome": "ok"}) is not None
    assert org_snapshot_verdict_or_none(
        {"outcome": "replay", "ref": -1}) is None
    assert org_snapshot_verdict_or_none(
        {"outcome": "replay", "ref": True}) is None
    assert org_snapshot_verdict_or_none(
        {"outcome": "invalid", "code": {"s": SECRET}}) is None
    assert org_snapshot_verdict_or_none(
        {"outcome": "invalid", "code": "node_invalid"}) is not None
