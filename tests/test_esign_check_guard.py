"""esign-check guard: adapter envelope + store path/digest fail-closed.

office-check judged the ledger row/verdict shapes; this batch
covers the residual dual-engine adapter envelope/build/unwrap/
client/sidecar, the store path shape, and document digest
coherence. Probes/guard use temp dirs only.
"""
from __future__ import annotations

import hashlib

import pytest

import src.dual_engine.office_esign_judgement as contract
from src.common.office_value import document_digest_or_none
from src.office import OfficeError
from src.office.esign import ESignStore

SECRET = "sk-esignsecretvalue123"


def test_build_request_garbage_refused_no_echo():
    for method, space, params in [
            ({"api_key": SECRET}, "s1", {}),
            ("x" * 5000 + SECRET, "s1", {}),
            ("create", {"api_key": SECRET}, {}),
            ("create", "s1", "abc"),
            ("create", "s1", {"api_key": SECRET, "phase": "space"}),
            ("create", "s1", {"phase": "x" * 100000})]:
        with pytest.raises(Exception) as exc:
            contract.build_request(method, space, params)
        assert SECRET not in str(exc.value)
        assert len(str(exc.value)) < 300
    ok = contract.build_request("create", "s1", {"phase": "space"})
    assert ok == {"method": "create", "space_id": "s1",
                  "params": {"phase": "space"}}


def test_unwrap_garbage_neutral_no_echo():
    for response in [
            ["x"], None, "x",
            {"ok": "false", "result": {"action": "proceed"}},
            {"ok": False, "error": {"name": {"api_key": SECRET},
                                    "message": {"api_key": SECRET}}},
            {"ok": False, "error": "boom " + SECRET}]:
        with pytest.raises(contract.OfficeEsignContractError) as exc:
            contract.unwrap_response(response)
        assert SECRET not in str(exc.value)
    with pytest.raises(contract.OfficeEsignRefusalError) as exc:
        contract.unwrap_response({"ok": False, "error": {
            "name": "OfficeEsignCoreError", "reason": "refuse_space",
            "message": "no", "params": {"api_key": SECRET}}})
    assert SECRET not in str(exc.value.params)
    assert contract.unwrap_response(
        {"ok": True, "result": {"action": "proceed"}}) == {
            "action": "proceed"}


def test_client_and_sidecar_neutral_no_echo():
    def boom(_request):
        raise RuntimeError("boom " + SECRET)

    with pytest.raises(Exception) as exc:
        contract.OfficeEsignClient(boom).call("create", "s1", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception) as exc:
        contract.OfficeEsignClient(None).call("create", "s1", {})
    assert SECRET not in str(exc.value)

    class NoOutcome:
        def call(self, *a, **k):
            return {"nope": 1}

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("boom " + SECRET)

    request = {"method": "create", "space_id": "s1", "params": {}}
    for sidecar in (NoOutcome(), Boom()):
        with pytest.raises(Exception) as exc:
            contract.sidecar_transport(sidecar)(request)
        assert SECRET not in str(exc.value)
        assert not isinstance(exc.value, KeyError)
    for bad in (None, {"method": {"api_key": SECRET},
                       "space_id": "s1", "params": {}},
                {"method": "create", "space_id": {"api_key": SECRET},
                 "params": {}},
                {"method": "create", "space_id": "s1",
                 "params": {"api_key": SECRET}}):
        with pytest.raises(Exception) as exc:
            contract.sidecar_transport(NoOutcome())(bad)
        assert SECRET not in str(exc.value)


def test_digest_coherence():
    digest = hashlib.sha256(b"doc").hexdigest()
    assert document_digest_or_none(b"doc", digest)[2] == digest
    assert document_digest_or_none(b"doc", None)[2] == digest
    # Both given but disagreeing: never silently pick one identity.
    assert document_digest_or_none(b"doc", "0" * 64)[2] == ""
    # Empty document is not a signable document.
    assert document_digest_or_none(b"", None)[2] == ""
    assert document_digest_or_none(b"", digest)[2] == digest


def test_store_path_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_OFFICE_ESIGN_DB",
                       str(tmp_path / "default.db"))
    for bad in ("", "   ", "a\x00b", "x" * 5000, 0, False, [],
                {"api_key": SECRET}):
        with pytest.raises(OfficeError) as exc:
            ESignStore(bad)
        assert SECRET not in str(exc.value)
    assert not (tmp_path / "default.db").exists()
    store = ESignStore(tmp_path / "ok.db")
    assert store.path == tmp_path / "ok.db"
