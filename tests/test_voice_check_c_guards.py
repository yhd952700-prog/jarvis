"""voice-check-c guards: gateway voice residual shapes fail closed."""
import asyncio
import types

import pytest
from fastapi import HTTPException

from src.gateway import voice as V

CTX = types.SimpleNamespace(viewed_as_by=None, principal="p1", is_root=True)


class Up:
    filename = "a.webm"

    async def read(self, n):
        return b"x"


def test_space_container_and_huge_neutral_404(monkeypatch):
    seen = []
    monkeypatch.setattr(V, "require_space_context",
                        lambda c, s: seen.append(s))
    for bad in ({"k": "SECRET"}, "x" * 100000, "a b", ["s"]):
        with pytest.raises(HTTPException) as ei:
            V._validated_voice_space_id(CTX, bad)
        assert ei.value.status_code == 404
        assert "SECRET" not in str(ei.value.detail)
    assert seen == []
    assert V._validated_voice_space_id(CTX, "") == ""
    assert V._validated_voice_space_id(CTX, "global") == ""
    assert V._validated_voice_space_id(CTX, "space-a") == "space-a"
    assert seen == ["space-a"]


def test_status_tampered_pipeline_and_settings(monkeypatch):
    monkeypatch.setattr(V, "voice_pipeline_status", lambda space_id="": {
        "providers": {"tts": {"x": "SECRET"}, "stt": "openai"},
        "stt": "SECRET", "tts": {}, "wake": {}, "ready": "false",
        "session": "SECRET"})
    monkeypatch.setattr(V, "load_voice_settings", lambda: {
        "interrupt_min_ms": "SECRET", "interrupt_cooldown_ms": True})
    out = V.voice_status("", CTX)
    assert out["ready"] is False
    assert out["providers"] == {"stt": "openai"}
    assert "SECRET" not in str(out)
    assert isinstance(out["interrupt"]["interrupt_min_ms"], int)
    monkeypatch.setattr(V, "voice_pipeline_status",
                        lambda space_id="": "SECRET")
    out = V.voice_status("", CTX)
    assert out["ready"] is False and out["providers"] == {}


def test_transcribe_tampered_result_and_error(monkeypatch):
    res = types.SimpleNamespace(text={"s": "SECRET"}, language=["SECRET"],
                                engine="e" * 5000, model=None)
    monkeypatch.setattr(V, "get_stt_provider", lambda: types.SimpleNamespace(
        transcribe=lambda d, f, l: res))
    out = asyncio.run(V.voice_transcribe(Up(), "zh"))
    assert out["text"] == "" and out["language"] == ""
    assert len(out["engine"]) <= 256 and out["model"] == ""

    def boom(*a):
        raise ValueError("x" * 5000 + "\nSECRET")
    monkeypatch.setattr(V, "get_stt_provider", lambda: types.SimpleNamespace(
        transcribe=boom))
    with pytest.raises(HTTPException) as ei:
        asyncio.run(V.voice_transcribe(Up(), "zh"))
    assert "SECRET" not in str(ei.value.detail)


def test_speak_headers_and_budget_tampered(monkeypatch):
    sres = types.SimpleNamespace(
        voice="v\r\nX-Evil: SECRET", engine={"s": "SECRET"},
        estimated_cost_usd=float("nan"), chars=True, wav_bytes=b"RIFF")
    monkeypatch.setattr(V, "get_tts_provider", lambda: types.SimpleNamespace(
        synthesize=lambda t, v, s, **k: sres))
    r = asyncio.run(V.voice_speak(V.SpeakRequest(text="hi"), CTX))
    assert "SECRET" not in str(dict(r.headers))
    assert r.headers["x-estimated-cost-usd"] == "0.000000"
    assert r.headers["x-tts-chars"] == "0"
    sres.wav_bytes = "SECRET"
    with pytest.raises(HTTPException) as ei:
        asyncio.run(V.voice_speak(V.SpeakRequest(text="hi"), CTX))
    assert ei.value.status_code == 502

    exc = V.TtsBudgetExceededError(0.1, 10, "m", 1, 2, 3, 4)
    for a, v in dict(estimated_cost_usd={"s": "SECRET"}, chars="SECRET",
                     model={"s": 1}, daily_spent_usd=float("inf"),
                     daily_cap_usd=None, monthly_spent_usd=-1,
                     monthly_cap_usd=True).items():
        setattr(exc, a, v)

    def boom(*a, **k):
        raise exc
    monkeypatch.setattr(V, "get_tts_provider", lambda: types.SimpleNamespace(
        synthesize=boom))
    with pytest.raises(HTTPException) as ei:
        asyncio.run(V.voice_speak(V.SpeakRequest(text="hi"), CTX))
    d = ei.value.detail
    assert ei.value.status_code == 429
    assert "SECRET" not in str(d)
    assert d["estimated_cost_usd"] == 0.0 and d["chars"] == 0
    assert d["daily_spent_usd"] == 0.0 and d["monthly_cap_usd"] == 0.0


def test_segments_translate_diarize_deep_tampered(monkeypatch):
    import src.voice.diarization as di
    import src.voice.stt as stt
    import src.voice.subtitles as subs
    import src.voice.translate as tr

    seg = types.SimpleNamespace(start=True, end=float("inf"),
                                text={"s": "SECRET"}, speaker="SECRET")
    monkeypatch.setattr(stt, "transcribe_segments", lambda d, f, l:
                        types.SimpleNamespace(
                            text="hi", language="zh", engine="e", model="m",
                            segments=[seg]))
    monkeypatch.setattr(subs, "segments_to_srt", lambda s: "")
    monkeypatch.setattr(subs, "segments_to_vtt", lambda s: "")
    with pytest.raises(HTTPException) as ei:
        asyncio.run(V.voice_transcribe_segments(Up(), "zh", False, CTX))
    assert "SECRET" not in str(ei.value.detail)

    monkeypatch.setattr(tr, "translate_text", lambda *a: types.SimpleNamespace(
        text={"s": "SECRET"}, source_language="en", target_language="zh",
        tier=["x"], model=None))
    out = asyncio.run(V.voice_translate(
        V.VoiceTranslateRequest(text="hi", target_language="zh"), CTX))
    assert out["text"] == "" and out["tier"] == "" and out["model"] == ""

    monkeypatch.setattr(di, "diarize_audio", lambda d, n=-1: [
        types.SimpleNamespace(start="SECRET", end=None, speaker={"s": 1})])
    with pytest.raises(HTTPException) as ei:
        asyncio.run(V.voice_diarize(Up(), -1, CTX))
    assert "SECRET" not in str(ei.value.detail)

    monkeypatch.setattr(di, "diarization_status", lambda: "SECRET")
    monkeypatch.setattr(stt, "stt_status", lambda: "SECRET")
    out = V.voice_deep_status(CTX)
    assert out["diarization"] == {}
    assert out["subtitles"]["available"] is False


def test_turn_timings_bool_nan_not_noted(monkeypatch):
    import src.voice.turns as turns
    noted = {}
    monkeypatch.setattr(turns, "finish_turn", lambda tid, **k: {"turn_id": tid})
    monkeypatch.setattr(turns, "start_turn", lambda cid: {"turn_id": "t1"})
    monkeypatch.setattr(turns, "note_timing",
                        lambda tid, k, v: noted.update({k: v}))
    body = V.TurnReportRequest(
        conversation_id="c", turn_id="t",
        timings_ms={"transcribe": True, "first_audio": float("nan"),
                    "first_token": "SECRET", "speech_end_to_transcribe": 12})
    V.report_voice_turn(body, "root")
    assert noted == {"speech_end_to_transcribe": 12.0}
