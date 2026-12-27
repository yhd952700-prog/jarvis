"""brief-check 20261227 guards: briefing-speech residuals fail closed."""
import pytest

from src.dual_engine import briefing_speech as b
from src.tasks import briefing_speech as t

SECRET = {"api_key": "SECRET"}


def test_envelope_and_build_judged():
    assert b.envelope_space_id(SECRET) == "global_legacy"
    assert b.envelope_space_id("x" * 100000) == "global_legacy"
    assert b.envelope_space_id("space-1") == "space-1"
    with pytest.raises(b.BriefingSpeechContractError) as exc:
        b.build_request(["clean"], "global_legacy")
    assert "SECRET" not in str(exc.value)
    with pytest.raises(b.BriefingSpeechContractError) as exc:
        b.build_request("SECRET", "global_legacy")
    assert "SECRET" not in str(exc.value)
    with pytest.raises(b.BriefingSpeechContractError):
        b.build_request("clean", "global_legacy", "abc")
    req = b.build_request("clean", "global_legacy", dict(SECRET))
    assert req["params"] == {}
    with pytest.raises(Exception):
        b.build_request("clean", "x" * 100000)
    assert b.build_request("split", "global_legacy")["method"] == "split"


def test_unwrap_judged():
    with pytest.raises(b.BriefingSpeechContractError):
        b.unwrap_response(["x"])
    with pytest.raises(b.BriefingSpeechContractError) as exc:
        b.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRET" not in str(exc.value)
    assert b.unwrap_response({"ok": True, "result": 3}) == 3
    with pytest.raises(b.BriefingSpeechRefusalError) as exc:
        b.unwrap_response({"ok": False, "error": {
            "name": "BriefingSpeechCoreError",
            "reason": "max_nonpositive", "message": "bad max"}})
    assert exc.value.reason == "max_nonpositive"


def test_client_and_sidecar_fail_closed():
    def bad_transport(req):
        raise RuntimeError("SECRET")

    with pytest.raises(Exception) as exc:
        b.BriefingSpeechClient(bad_transport).call(
            "clean", "global_legacy")
    assert "SECRET" not in str(exc.value)

    touched = []

    class Sidecar:
        def call(self, *a, **k):
            touched.append(a)
            return {"outcome": 1}

    with pytest.raises(Exception):
        b.sidecar_transport(Sidecar())(
            {"space_id": SECRET, "method": ["x"], "params": SECRET})
    assert touched == []

    class BadOutcome:
        def call(self, *a, **k):
            return ["x"]

    with pytest.raises(Exception):
        b.sidecar_transport(BadOutcome())(
            {"space_id": "global_legacy", "method": "clean",
             "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRET")

    with pytest.raises(Exception) as exc:
        b.sidecar_transport(Boom())(
            {"space_id": "global_legacy", "method": "clean",
             "params": {}})
    assert "SECRET" not in str(exc.value)
    ok = b.sidecar_transport(Sidecar())(
        {"space_id": "global_legacy", "method": "clean", "params": {}})
    assert ok == {"ok": True, "result": 1}


def test_refill_and_raw_judged(monkeypatch):
    assert t._refill("ab", [0, -1, 1]) == "a b"
    for units in ([5], [-2], [True], SECRET, "01", [0.0]):
        with pytest.raises(RuntimeError):
            t._refill("ab", units)
    monkeypatch.setattr(t, "_call", lambda m, p: {"units": [0, 99]})
    with pytest.raises(RuntimeError):
        t.speech_text("ab")
    monkeypatch.setattr(
        t, "_call", lambda m, p: {"chunks": [[0], SECRET]})
    with pytest.raises(RuntimeError):
        t.split_speech_chunks("ab")
    monkeypatch.setattr(t, "_call", lambda m, p: {"units": []})
    assert t.speech_text(SECRET) == ""


def test_service_owner_id_index_judged():
    svc = t.BriefingSpeechService()
    bc = t._Broadcast("abc", "owner", "hi", ["hi", "yo"])
    bc.audio = [b"WAV0", b"WAV1"]
    bc.status = "ready"
    svc._by_owner["owner"] = bc
    assert svc.chunk_audio("owner", "abc", 1) == b"WAV1"
    assert svc.chunk_audio("owner", "abc", True) is None
    assert svc.chunk_audio("owner", "abc", "0") is None
    assert svc.chunk_audio("owner", "abc", 0.0) is None
    assert svc.chunk_audio(SECRET, "abc", 0) is None
    assert svc.status(SECRET) == {"status": "idle"}
    assert svc.mark_played("owner", SECRET)["status"] == "ready"
    assert svc.mark_played("owner", "abc")["status"] == "done"
    assert svc.start(SECRET)["status"] == "failed"
