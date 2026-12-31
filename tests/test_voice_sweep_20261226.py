"""Voice-sweep 2026-12-26: human-voice judgements never fail open.

Voiceprint similarity/threshold, voice settings, VAD/STT segment
judgements already sit behind ratio/TS authorities. The remaining
voice surfaces judged raw numbers: session latency budgets (env
digits unbounded, transcribe budget crashed on Inf audio seconds),
cloud TTS spend ledger reads (float() crashed on junk, NaN/negative
spend poisoned or widened the budget verdict), TTS char count
(int() crashed on NaN/Inf), and turn timing diagnostics (NaN/Inf/
negative/huge timings stored and returned as invalid JSON values).
"""


def test_voice_value_authority():
    from src.common.voice_value import (
        MAX_BUDGET_MS, budget_ms_or_default, char_count_or_zero,
        spend_usd_or_zero, timing_ms_or_none,
        transcribe_budget_ms_value)

    assert budget_ms_or_default("5000", 3000) == 5000
    assert budget_ms_or_default(5000, 3000) == 5000
    for bad in ("", "0", "-5", "abc", "999999999999", None, True,
                float("nan"), float("inf"), 0, -1):
        assert budget_ms_or_default(bad, 3000) == 3000
    assert budget_ms_or_default(str(MAX_BUDGET_MS), 3000) == MAX_BUDGET_MS

    assert transcribe_budget_ms_value(0, "") == 2000
    assert transcribe_budget_ms_value(10, "") == 4500
    assert transcribe_budget_ms_value(10, "7000") == 7000
    for bad in (float("nan"), float("inf"), -5, None, True, "x"):
        assert transcribe_budget_ms_value(bad, "") == 2000
    assert transcribe_budget_ms_value(1e12, "") <= MAX_BUDGET_MS
    assert transcribe_budget_ms_value(10, "999999999999") == 4500

    assert spend_usd_or_zero(1.5) == 1.5
    assert spend_usd_or_zero("1.5") == 1.5
    for bad in (None, True, "junk", float("nan"), float("inf"), -3):
        assert spend_usd_or_zero(bad) == 0.0

    assert char_count_or_zero(33) == 33
    assert char_count_or_zero(33.9) == 33
    for bad in (None, True, "x", float("nan"), float("inf"), -1):
        assert char_count_or_zero(bad) == 0

    assert timing_ms_or_none(123.0) == 123.0
    assert timing_ms_or_none(0) == 0.0
    for bad in (None, True, "x", float("nan"), float("inf"), -1, 1e15):
        assert timing_ms_or_none(bad) is None


def test_session_budgets_never_crash_or_unbounded(monkeypatch):
    import src.voice.session as sess

    assert sess.transcribe_budget_ms(0) == 2000
    assert sess.transcribe_budget_ms(10) == 4500
    assert sess.transcribe_budget_ms(float("inf")) == 2000
    assert sess.transcribe_budget_ms(float("nan")) == 2000
    monkeypatch.setenv("JARVIS_VOICE_BUDGET_TRANSCRIBE_MS",
                       "999999999999")
    assert sess.transcribe_budget_ms(10) == 4500
    monkeypatch.setenv("JARVIS_VOICE_BUDGET_FIRST_AUDIO_MS",
                       "999999999999")
    assert sess._budget_ms("first_audio") == 3000
    monkeypatch.setenv("JARVIS_VOICE_BUDGET_FIRST_AUDIO_MS", "5000")
    assert sess._budget_ms("first_audio") == 5000


def test_tts_spend_ledger_junk_never_crashes_or_widens(
        monkeypatch, tmp_path):
    import json
    from datetime import datetime, timezone

    import src.voice.providers as providers

    ledger = tmp_path / "spend.json"
    now = datetime.now(timezone.utc)
    day = now.strftime("%Y-%m-%d")
    month = now.strftime("%Y-%m")
    ledger.write_text(json.dumps({
        "days": {day: "junk"},
        "months": {month: float("nan")},
        "spaces": {"s1": {"days": {day: -50},
                          "months": {month: "also-junk"}}},
    }), encoding="utf-8")
    monkeypatch.setenv("JARVIS_VOICE_TTS_SPEND_FILE", str(ledger))
    status = providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == 0.0
    assert status["spent_this_month_usd"] == 0.0
    # Recording over a junk ledger must not crash either.
    providers.record_tts_spend(0.01)
    status = providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == 0.01


def test_estimate_tts_cost_junk_chars():
    import src.voice.providers as providers

    assert providers.estimate_tts_cost_usd(
        "tts-1", float("nan"))["chars"] == 0
    assert providers.estimate_tts_cost_usd(
        "tts-1", float("inf"))["estimated_cost_usd"] == 0.0
    assert providers.estimate_tts_cost_usd("tts-1", 33)["chars"] == 33


def test_turn_timing_junk_not_stored():
    from src.voice import turns

    turns.reset_turns()
    turn = turns.start_turn("conv-voice-sweep")
    turns.note_timing(turn["turn_id"], "transcribe", float("nan"))
    turns.note_timing(turn["turn_id"], "first_audio", -5)
    turns.note_timing(turn["turn_id"], "first_token", 123.0)
    listed = turns.list_turns("conv-voice-sweep")
    timings = listed[-1]["timings_ms"]
    assert timings["transcribe"] is None
    assert timings["first_audio"] is None
    assert timings["first_token"] == 123.0
    turns.reset_turns()
