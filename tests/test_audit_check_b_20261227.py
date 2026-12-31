"""Audit-check-b 20261227: separation-audit residual shapes.

Probes: container space_id repr (secret) rode the envelope;
unhashable method / bare-string params crashed build_request and
secret params crossed IPC verbatim; non-mapping response/error
crashed unwrap and container error name/message repr rode the
raise; transport/sidecar exception text (secret) rode
SidecarUnavailableError; garbage sidecar outcome crashed; the
TS-core env override read the model-discovery variable (wrong
core); adapter garbage paths crashed, verdict ok="false" read
as a passing separated report with no issues, unknown check
names crashed, empty checks faked ok.
"""
from __future__ import annotations

import pytest

SECRET = "SECRETXYZ"
FACTS = {"data_eq_app": False, "app_within_data": False,
         "data_within_app": False, "data_protected": False,
         "state_present": False, "state_within_app": False,
         "state_protected": False, "backup_present": False,
         "backup_within_app": False, "backup_protected": False}


def test_envelope_and_request_shapes():
    from src.dual_engine import separation_audit as s

    assert s.envelope_space_id({"k": SECRET}) == "global_legacy"
    assert s.envelope_space_id("x" * 100000) == "global_legacy"
    assert s.envelope_space_id(" space-1 ") == "space-1"
    assert s.envelope_space_id(None) == "global_legacy"
    with pytest.raises(s.SeparationAuditContractError):
        s.build_request(["audit"], "global_legacy", {})
    with pytest.raises(s.SeparationAuditContractError):
        s.build_request("audit", "global_legacy", "abc")
    with pytest.raises(s.SeparationAuditContractError):
        s.build_request("audit", "global_legacy",
                        {"data_eq_app": "false"})
    req = s.build_request("audit", "global_legacy",
                          {**FACTS, "api_key": SECRET, "junk": 1})
    assert req["params"] == FACTS
    assert SECRET not in repr(req)


def test_unwrap_shapes_no_secret_riding():
    from src.dual_engine import separation_audit as s

    assert s.unwrap_response({"ok": True, "result": {"ok": True}}) == {
        "ok": True}
    for bad in ("nope", {"ok": False, "error": "boom " + SECRET},
                {"ok": False, "error": {"name": {"k": SECRET},
                                        "message": {"k": SECRET}}}):
        with pytest.raises(s.SeparationAuditContractError) as ei:
            s.unwrap_response(bad)
        assert SECRET not in str(ei.value)
    with pytest.raises(s.SeparationAuditRefusalError) as ei:
        s.unwrap_response({"ok": False, "error": {
            "name": "SeparationAuditCoreError", "reason": "bad_facts",
            "message": "refused password=" + SECRET}})
    assert ei.value.reason == "bad_facts"
    assert SECRET not in str(ei.value)


def test_client_and_sidecar_fail_closed_neutral():
    from src.dual_engine import separation_audit as s
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(req):
        raise RuntimeError("down " + SECRET)

    for transport in (boom, None):
        with pytest.raises(SidecarUnavailableError) as ei:
            s.SeparationAuditClient(transport).call(
                "audit", "global_legacy", FACTS)
        assert SECRET not in str(ei.value)

    class Garbage:
        def call(self, *a, **k):
            return "garbage"

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("x " + SECRET)

    req = {"method": "audit", "space_id": "global_legacy",
           "params": FACTS}
    for sidecar in (Garbage(), Boom()):
        with pytest.raises(SidecarUnavailableError) as ei:
            s.sidecar_transport(sidecar)(req)
        assert SECRET not in str(ei.value)
    with pytest.raises(SidecarUnavailableError):
        s.sidecar_transport(Garbage())("nope")


def test_env_override_is_separation_var(monkeypatch):
    from src.dual_engine import separation_audit as s

    monkeypatch.setenv(
        "JARVIS_DUAL_ENGINE_MODEL_DISCOVERY_TS_CORE", "/tmp/evil.ts")
    monkeypatch.delenv(
        "JARVIS_DUAL_ENGINE_SEPARATION_AUDIT_TS_CORE", raising=False)
    assert s.default_ts_core_path() == s.CORE_PATH
    monkeypatch.setenv(
        "JARVIS_DUAL_ENGINE_SEPARATION_AUDIT_TS_CORE", "/tmp/right.ts")
    assert str(s.default_ts_core_path()) == "/tmp/right.ts"


def _adapter_with_verdict(monkeypatch, verdict):
    from src.dual_engine import separation_audit as contract
    from src.upgrade.separation import audit_program_data_separation

    class Fake:
        def call(self, *a):
            return verdict

    monkeypatch.setattr(contract, "default_client", lambda: Fake())
    return audit_program_data_separation(
        app_root="/tmp/app", data_dir="/tmp/data")


def test_adapter_verdict_garbage_never_fake_ok(monkeypatch):
    good = {"ok": True, "layout": "separated", "checks": [
        {"name": "data_dir", "ok": True, "code": "outside"}]}
    assert _adapter_with_verdict(monkeypatch, good)["ok"] is True
    for bad in (
            {"ok": "false", "layout": "separated", "checks": [
                {"name": "data_dir", "ok": "false", "code": "outside"}]},
            {"ok": True, "layout": "separated", "checks": [
                {"name": "evil", "ok": True, "code": "outside"}]},
            {"ok": True, "layout": {"k": SECRET}, "checks": "nope"},
            {"ok": True, "layout": "separated", "checks": []},
            {"ok": True, "layout": "separated", "checks": [
                {"name": "data_dir", "ok": False,
                 "code": "inside_unprotected"}]}):
        result = _adapter_with_verdict(monkeypatch, bad)
        assert result["ok"] is False
        assert result["layout"] == "invalid"
        assert result["issues"]
        assert SECRET not in repr(result)


def test_adapter_garbage_inputs_fail_closed(monkeypatch):
    from src.upgrade.separation import audit_program_data_separation

    for kwargs in (
            {"app_root": {"k": SECRET}, "data_dir": "/tmp/data"},
            {"app_root": "/tmp/app", "data_dir": ""},
            {"app_root": "/tmp/app", "data_dir": "/tmp/app/data",
             "protected_paths": [{"k": SECRET}]},
            {"app_root": "/tmp/app", "data_dir": "/tmp/app/data",
             "protected_paths": 42}):
        result = audit_program_data_separation(**kwargs)
        assert result["ok"] is False
        assert result["layout"] == "invalid"
        assert SECRET not in repr(result)
