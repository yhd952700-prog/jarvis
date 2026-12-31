"""twin-check-c 20261227: residual twin surfaces fail-closed."""
import json
import shutil
import subprocess

import pytest
from fastapi import HTTPException

from src.ai import decision_twin as dt
from src.dual_engine.computer import SidecarUnavailableError
from src.dual_engine.decision_twin import (
    DecisionTwinContractError, sidecar_transport,
)
from src.gateway import simulation_api as api

SECRET = "secret-xyz"


def _ts_like_judge(method, space, params):
    if params["consent_is_true"] is not True:
        return {"ok": False, "reason": "consent_required"}
    kind = params["kind"]
    if kind.get("kind") != "text" or kind.get("text") not in dt.KINDS:
        return {"ok": False, "reason": "unknown_kind"}
    n = params["clean_length"]
    if n == 0:
        return {"ok": False, "reason": "empty_text"}
    if n > 500:
        return {"ok": False, "reason": "text_too_long"}
    return {"ok": True, "reason": None}


class _K:
    def recall(self, *a, **k):
        return None

    def store(self, *a, **k):
        pass

    def delete_by_key(self, *a, **k):
        pass


def test_text_shape_honest_reason_gate_order(monkeypatch):
    monkeypatch.setattr(dt, "_judge", _ts_like_judge)
    with pytest.raises(dt.DecisionTwinError, match="超过 500"):
        dt.add_entry("boundary", "x" * 600, consent=True, kernel=_K())
    with pytest.raises(dt.DecisionTwinError, match="超过 500"):
        dt.add_entry("boundary", "x" * 6000, consent=True, kernel=_K())
    for bad in ({"api_key": SECRET}, "a\ud800b", 123):
        with pytest.raises(dt.DecisionTwinError, match="须为文字") as ei:
            dt.add_entry("boundary", bad, consent=True, kernel=_K())
        assert SECRET not in str(ei.value)
    # Gate order preserved: consent, then kind, before text shape.
    with pytest.raises(dt.DecisionTwinError, match="未获"):
        dt.add_entry("boundary", {"x": 1}, consent=False, kernel=_K())
    with pytest.raises(dt.DecisionTwinError, match="未知条目类"):
        dt.add_entry("nope", {"x": 1}, consent=True, kernel=_K())
    with pytest.raises(dt.DecisionTwinError, match="不能为空"):
        dt.add_entry("boundary", "   ", consent=True, kernel=_K())


def test_kernel_factory_failure_neutral(monkeypatch):
    def boom():
        raise RuntimeError(SECRET)
    monkeypatch.setattr(dt, "get_memory_kernel", boom)
    monkeypatch.setattr(dt, "_judge", _ts_like_judge)
    calls = [
        lambda: dt.list_entries(),
        lambda: dt.summary(),
        lambda: dt.clear_entries(),
        lambda: dt.delete_entry("abc"),
        lambda: dt.add_entry("boundary", "x", consent=True),
    ]
    for call in calls:
        with pytest.raises(dt.DecisionTwinError) as ei:
            call()
        assert SECRET not in str(ei.value)


def test_gateway_contract_error_503_and_after_write(monkeypatch):
    def contract_boom(*a, **k):
        raise DecisionTwinContractError(SECRET)
    monkeypatch.setattr(api.decision_twin, "snapshot", contract_boom)
    with pytest.raises(HTTPException) as ei:
        api.twin()
    assert ei.value.status_code == 503
    assert SECRET not in str(ei.value.detail)
    monkeypatch.setattr(api.decision_twin, "add_entry", contract_boom)
    with pytest.raises(HTTPException) as ei:
        api.twin_add(api.TwinEntryBody(
            kind="boundary", text="t", consent=True))
    assert ei.value.status_code == 503
    # Write already succeeded: summary contract failure must not
    # report failure (client retry would duplicate the entry).
    monkeypatch.setattr(
        api.decision_twin, "add_entry",
        lambda *a, **k: {"id": "x", "kind": "boundary", "text": "t"})
    monkeypatch.setattr(api.decision_twin, "summary", contract_boom)
    out = api.twin_add(api.TwinEntryBody(
        kind="boundary", text="t", consent=True))
    assert out["entry"]["id"] == "x" and out["summary"] is None
    monkeypatch.setattr(
        api.decision_twin, "delete_entry", lambda *a, **k: True)
    out = api.twin_delete("abc")
    assert out["deleted"] == "abc" and out["summary"] is None


def test_sidecar_transport_evil_and_refusal_neutral():
    class EvilExc(Exception):
        @property
        def message(self):
            raise RuntimeError(SECRET)

    class Sidecar:
        def call(self, *a, **k):
            raise EvilExc("boom")

    with pytest.raises(SidecarUnavailableError) as ei:
        sidecar_transport(Sidecar())(
            {"method": "add", "space_id": "s1", "params": {}})
    assert SECRET not in str(ei.value)

    class Sidecar2:
        def call(self, *a, **k):
            exc = Exception("x")
            exc.message = (
                "DecisionTwinCoreError[space_mismatch]: "
                + SECRET + " " + "y" * 5000)
            raise exc

    out = sidecar_transport(Sidecar2())(
        {"method": "add", "space_id": "s1", "params": {}})
    assert out["error"]["reason"] == "space_mismatch"
    assert SECRET not in out["error"]["message"]
    assert len(out["error"]["message"]) <= 200


def test_ts_prototype_method_refused_not_crash():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not on PATH")
    from src.dual_engine.decision_twin import CORE_PATH
    for method in ("constructor", "toString", "__proto__"):
        proc = subprocess.run(
            [node, str(CORE_PATH)],
            input=json.dumps({
                "space_id": "s1", "method": method,
                "params": {"x": 1}}),
            capture_output=True, text=True, timeout=20)
        payload = json.loads(proc.stdout)
        assert payload["error"]["name"] == "DecisionTwinCoreError"
        assert payload["error"]["reason"] == "unknown_method"
        assert method not in payload["error"]["message"]
