"""Evidence-check 20261227 guards: dual evidence adapter fail-closed."""
from __future__ import annotations

import pytest

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    from src.dual_engine import evidence_chain as ec

    assert ec.envelope_space_id(SECRET) == "global_legacy"
    assert ec.envelope_space_id("x" * 100000) == "global_legacy"
    assert ec.envelope_space_id(" sp-a ") == "sp-a"
    for method, params in [(["judge"], {}), ("evilSECRET", {}),
                           ("judge", "abc")]:
        with pytest.raises(ec.EvidenceChainContractError) as caught:
            ec.build_request(method, "s1", params)
        assert "SECRET123" not in str(caught.value)
    built = ec.build_request(
        "judge", "s1", {"api_key": "SECRET123", "sources": []})
    assert built["params"] == {"sources": []}
    with pytest.raises(Exception):
        ec.build_request("judge", SECRET, {})


def test_unwrap_judged():
    from src.dual_engine import evidence_chain as ec

    with pytest.raises(ec.EvidenceChainContractError):
        ec.unwrap_response("nope")
    with pytest.raises(ec.EvidenceChainContractError) as caught:
        ec.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "params": SECRET}})
    assert "SECRET123" not in str(caught.value)
    with pytest.raises(ec.EvidenceChainRefusalError) as refusal:
        ec.unwrap_response({"ok": False, "error": {
            "name": "EvidenceChainCoreError", "reason": "space_mismatch",
            "message": "mismatch", "params": SECRET}})
    assert refusal.value.reason == "space_mismatch"
    assert "SECRET123" not in str(refusal.value)


def test_client_and_sidecar_judged():
    from src.dual_engine import evidence_chain as ec

    def bad_transport(req):
        raise RuntimeError("boom SECRET123")

    with pytest.raises(ec.SidecarUnavailableError) as caught:
        ec.EvidenceChainClient(bad_transport).call("judge", "s1", {})
    assert "SECRET123" not in str(caught.value)

    class FakeSidecar:
        def __init__(self, outcome=None, exc=None):
            self.calls = []
            self.outcome = outcome
            self.exc = exc

        def call(self, *a, **k):
            self.calls.append((a, k))
            if self.exc:
                raise self.exc
            return self.outcome

    garbage = FakeSidecar(outcome={"outcome": {}})
    with pytest.raises(ec.SidecarUnavailableError):
        ec.sidecar_transport(garbage)(
            {"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert garbage.calls == []
    with pytest.raises(ec.SidecarUnavailableError):
        ec.sidecar_transport(FakeSidecar(outcome="nope"))(
            {"space_id": "s1", "method": "judge", "params": {}})
    with pytest.raises(ec.SidecarUnavailableError) as caught:
        ec.sidecar_transport(
            FakeSidecar(exc=RuntimeError("down SECRET123")))(
            {"space_id": "s1", "method": "judge", "params": {}})
    assert "SECRET123" not in str(caught.value)


def _fake_client(monkeypatch, verdict):
    from src.dual_engine import evidence_chain as ec

    class FakeClient:
        def call(self, *a, **k):
            return verdict

    monkeypatch.setattr(ec, "default_client", lambda: FakeClient())
    return ec


def test_verdict_backfill_judged(monkeypatch):
    fake = {"tiers": [SECRET],
            "claims": [{"status": "supported", "guard_kind": "",
                        "valid_source_indices": [-1]}],
            "conflicts": [{"topic_code": -1, "values": [
                {"value_code": -1, "claim_indices": [-1]}]}],
            "counts": {"supported": 999}, "run_status": "supported",
            "run_reason": SECRET, "extra": SECRET}
    ec = _fake_client(monkeypatch, fake)
    with pytest.raises(ec.EvidenceChainContractError) as caught:
        ec.judge_evidence(
            [{"host": "example.com", "provider": ""}],
            [{"topic": "t", "value": "1", "sources": [
                {"valid": False, "stance": "supports",
                 "excerpt_contains_value": False}]}])
    assert "SECRET123" not in str(caught.value)
    ec = _fake_client(monkeypatch, "nope")
    with pytest.raises(ec.EvidenceChainContractError):
        ec.judge_evidence([], [])
    # Garbage facts never stringify into IPC.
    ec = _fake_client(monkeypatch, {})
    with pytest.raises(ec.EvidenceChainContractError):
        ec.judge_evidence([{"host": SECRET, "provider": ""}], [])


def test_verdict_true_shape_kept(monkeypatch):
    verdict = {
        "tiers": ["primary"],
        "claims": [
            {"status": "conflict", "guard_kind": "",
             "valid_source_indices": [0]},
            {"status": "conflict", "guard_kind": "",
             "valid_source_indices": [0]}],
        "conflicts": [{"topic_code": 0, "values": [
            {"value_code": 0, "claim_indices": [0]},
            {"value_code": 1, "claim_indices": [1]}]}],
        "counts": {"supported": 0, "conflict": 2,
                   "not_found": 0, "unverified": 0},
        "run_status": "conflict",
        "run_reason": "多源数值冲突，已并排标记，未擅自裁决"}
    ec = _fake_client(monkeypatch, verdict)
    out = ec.judge_evidence(
        [{"host": "example.gov", "provider": ""}],
        [{"topic": "moons", "value": "293", "sources": [
            {"valid": True, "stance": "supports",
             "excerpt_contains_value": True}]},
         {"topic": "moons", "value": "274", "sources": [
            {"valid": True, "stance": "supports",
             "excerpt_contains_value": True}]}])
    assert out["tiers"] == ["primary"]
    assert out["conflicts"][0]["topic"] == "moons"
    assert [v["value"] for v in out["conflicts"][0]["values"]] == [
        "293", "274"]
    assert out["counts"]["conflict"] == 2
