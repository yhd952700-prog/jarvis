"""speech-check-b: synthesis budget/result/ledger shapes fail-closed."""
import json

import pytest

from src.voice import providers
from src.voice.tts import SynthResult

SECRET = "SECRET-VALUE"


@pytest.fixture(autouse=True)
def _ledger(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_VOICE_TTS_SPEND_FILE", str(tmp_path / "spend.json"))
    monkeypatch.delenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", raising=False)
    monkeypatch.delenv("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", raising=False)


def test_budget_garbage_estimate_never_bypasses_or_crashes():
    for bad in (-999.0, float("nan"), float("inf"), "0.01", True,
                {"api_key": SECRET}, None):
        with pytest.raises(ValueError) as exc:
            providers.check_tts_budget(bad, 10, "tts-1")
        assert SECRET not in str(exc.value)
    # Container model reads unknown (conservative), never crashes/echoes.
    providers.check_tts_budget(0.01, 10, {"api_key": SECRET})
    with pytest.raises(providers.TtsBudgetExceededError) as exc:
        providers.check_tts_budget(999.0, {"chars": SECRET},
                                   {"api_key": SECRET})
    assert SECRET not in str(exc.value)
    assert exc.value.model == "unknown"
    assert exc.value.chars == 0


def test_budget_error_direct_garbage_normalized():
    err = providers.TtsBudgetExceededError(
        {"x": SECRET}, "many", {"m": SECRET}, None, [],
        float("inf"), "cap",
        evaluations={"daily": {"note": SECRET, "ok": True},
                     "bad": [SECRET]})
    assert SECRET not in str(err)
    assert err.estimated_cost_usd == 0.0
    assert err.chars == 0
    assert err.model == "unknown"
    assert err.evaluations == {"daily": {"ok": True}}


def test_synth_result_garbage_rejected_valid_normalized():
    for kwargs in (
        dict(wav_bytes=SECRET, sample_rate=24000, voice="zf_001",
             engine="kokoro-onnx"),
        dict(wav_bytes=b"", sample_rate=24000, voice="zf_001",
             engine="kokoro-onnx"),
        dict(wav_bytes=b"RIFF", sample_rate="24000", voice="zf_001",
             engine="kokoro-onnx"),
        dict(wav_bytes=b"RIFF", sample_rate=24000,
             voice={"v": SECRET}, engine="kokoro-onnx"),
        dict(wav_bytes=b"RIFF", sample_rate=24000, voice="zf_001",
             engine=[], estimated_cost_usd=float("nan")),
        dict(wav_bytes=b"RIFF", sample_rate=24000, voice="zf_001",
             engine="kokoro-onnx", estimated_cost_usd=-1.0),
        dict(wav_bytes=b"RIFF", sample_rate=24000, voice="zf_001",
             engine="kokoro-onnx", chars=-5),
    ):
        with pytest.raises(ValueError) as exc:
            SynthResult(**kwargs)
        assert SECRET not in str(exc.value)
    ok = SynthResult(wav_bytes=bytearray(b"RIFF"), sample_rate=24000,
                     voice=" zf_001 ", engine="kokoro-onnx",
                     estimated_cost_usd=0, chars=3)
    assert ok.wav_bytes == b"RIFF" and ok.voice == "zf_001"
    assert ok.estimated_cost_usd == 0.0


def test_ledger_bad_rows_and_garbage_now_do_not_crash(tmp_path):
    path = tmp_path / "spend.json"
    path.write_text(json.dumps({
        "days": {"2026-12-27": SECRET, "bad": 5},
        "months": {},
        "spaces": {"bad\x01id": {"days": {}, "months": {}},
                   "space-a": {"days": {"2026-12-27": 0.25},
                               "months": {}}}}))
    status = providers.tts_cloud_budget_status(now=SECRET)
    assert status["spent_today_usd"] == 0.0
    providers.record_tts_spend(True, now=SECRET)
    providers.record_tts_spend(0.01, now=SECRET)
    assert providers.tts_cloud_budget_status()["spent_today_usd"] == 0.01


def test_cloud_wav_garbage_rejected_before_record(monkeypatch):
    recorded = []
    monkeypatch.setattr(providers, "_require_cloud_config", lambda: {
        "tts_model": "tts-1", "tts_voice": "alloy"})
    monkeypatch.setattr(providers, "check_tts_budget",
                        lambda *a, **k: None)
    monkeypatch.setattr(providers, "record_tts_spend",
                        lambda *a, **k: recorded.append(a))

    class Resp:
        content = SECRET

    monkeypatch.setattr(providers, "_cloud_post",
                        lambda *a, **k: Resp())
    with pytest.raises(RuntimeError) as exc:
        providers.OpenAiTtsProvider().synthesize("你好")
    assert SECRET not in str(exc.value)
    assert recorded == []
