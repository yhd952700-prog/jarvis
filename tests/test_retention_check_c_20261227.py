"""Retention-check-c guards: dual-engine retention contract shapes.

Probes: retention_planning + backup_retention hand-rolled contracts
stringified container space (secret included) into the IPC envelope,
accepted astronomic space, crashed on unhashable method / bare-string
params / non-mapping response, rode secret params and container error
reprs, and echoed transport/sidecar exception text. Retention
judgement itself stays with the TS cores; only shapes are judged.
"""
from __future__ import annotations

import pytest

from src.dual_engine import backup_retention as br
from src.dual_engine import retention_planning as rp

SECRET = {"api_key": "SECRET123"}
MODULES = [
    (rp, "parse_spec", rp.RetentionPlanningClient,
     rp.RetentionPlanningContractError, rp.RetentionPlanningRefusalError,
     "RetentionPlanningCoreError"),
    (br, "apply", br.BackupRetentionClient,
     br.BackupRetentionContractError, br.BackupRetentionRefusalError,
     "BackupRetentionCoreError"),
]


def test_envelope_space_judged():
    for mod, *_ in MODULES:
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id("a b") == "global_legacy"
        assert mod.envelope_space_id(None) == "global_legacy"
        assert mod.envelope_space_id(" space-1 ") == "space-1"


def test_build_request_garbage_fail_closed_no_echo():
    for mod, method, _cls, err, _ref, _name in MODULES:
        for bad_method, params in ((["x"], {}), (SECRET, {}),
                                   ("nope", {}), (method, "abc"),
                                   (method, ["x"]), (method, 123)):
            with pytest.raises(err) as exc:
                mod.build_request(bad_method, "global_legacy", params)
            assert "SECRET123" not in str(exc.value)
        req = mod.build_request(
            method, "global_legacy",
            {"spec": "x", "api_key": "SECRET123", "nested": SECRET})
        assert req["params"] == {"spec": "x", "nested": {}}
        assert "SECRET123" not in repr(req)


def test_unwrap_garbage_neutral_and_refusal_typed():
    for mod, _m, _cls, err, refusal, name in MODULES:
        for bad in ("x", None, 123, {"ok": False, "error": "x"},
                    {"ok": False, "error": {"name": SECRET,
                                            "message": SECRET}}):
            with pytest.raises(err) as exc:
                mod.unwrap_response(bad)
            assert "SECRET123" not in str(exc.value)
        assert mod.unwrap_response({"ok": True, "result": 7}) == 7
        with pytest.raises(refusal) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": name, "reason": "bad_spec", "message": "no"}})
        assert exc.value.reason == "bad_spec"


def test_client_transport_echo_and_noncallable():
    for mod, method, cls, *_ in MODULES:
        def boom(_req):
            raise RuntimeError("SECRET123 boom")
        for transport in (boom, None, "x"):
            with pytest.raises(Exception) as exc:
                cls(transport).call(method, "global_legacy", {})
            assert "SECRET123" not in str(exc.value)
        ok = cls(lambda req: {"ok": True, "result": req["method"]})
        assert ok.call(method, "global_legacy", {}) == method


def test_sidecar_judged_envelope_and_malformed_outcome():
    for mod, method, _cls, _err, _ref, name in MODULES:
        seen = {}

        class Sidecar:
            def call(self, ipc, payload, space_id=None):
                seen.update(ipc=ipc, payload=payload, space_id=space_id)
                return {"outcome": {"done": True}}

        transport = mod.sidecar_transport(Sidecar())
        out = transport({"space_id": "global_legacy", "method": method,
                         "params": {"api_key": "SECRET123", "n": 1}})
        assert out == {"ok": True, "result": {"done": True}}
        assert seen["payload"]["payload"] == {"n": 1}
        assert "SECRET123" not in repr(seen)
        seen.clear()
        with pytest.raises(Exception):
            transport({"space_id": SECRET, "method": ["x"],
                       "params": "abc"})
        assert seen == {}

        class Junk:
            def call(self, *a, **k):
                return "junk"

        with pytest.raises(Exception) as exc:
            mod.sidecar_transport(Junk())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})
        assert "SECRET123" not in str(exc.value)

        class Down:
            def call(self, *a, **k):
                raise RuntimeError("SECRET123 down")

        with pytest.raises(Exception) as exc:
            mod.sidecar_transport(Down())(
                {"space_id": "global_legacy", "method": method,
                 "params": {}})
        assert "SECRET123" not in str(exc.value)

        class Refusing:
            def call(self, *a, **k):
                raise RuntimeError(f"{name}[bad_spec]: nope")

        out = mod.sidecar_transport(Refusing())(
            {"space_id": "global_legacy", "method": method, "params": {}})
        assert out["ok"] is False
        assert out["error"]["reason"] == "bad_spec"
