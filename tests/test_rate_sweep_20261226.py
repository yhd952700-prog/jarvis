"""Rate-sweep 2026-12-26: rates must never fail open.

A rate (actions per window, requests per minute/hour, samples per
second) supplied as NaN/Inf/bool/negative/zero/junk used to become
"unlimited", silently disable throttling, crash int()/division, or
allocate an unbounded tail buffer. Invalid rates land on the shipped
default; explicit 0 stays an opt-out only where it already was one.
"""
import io
import wave

NAN = float("nan")
INF = float("inf")


def test_rate_value_authority():
    from src.common.rate_value import (
        bounded_rate, clamped_rate, rate_or_default,
        rate_window_or_default)

    assert bounded_rate(60, low=0, high=1000) == 60
    assert bounded_rate("60", low=0, high=1000) == 60
    for bad in (NAN, INF, -1, True, "junk", None):
        assert bounded_rate(bad, low=0, high=1000) is None
        assert rate_or_default(bad, 60, low=0, high=1000) == 60
    assert rate_or_default(0, 60, low=0, high=1000) == 0  # opt-out
    assert clamped_rate(10 ** 12, default=0, low=0, high=1000000) == 1000000
    assert clamped_rate(NAN, default=0, low=0, high=1000000) == 0
    assert rate_window_or_default(10, 60.0, low=0.1, high=86400.0) == 10.0
    for bad in (NAN, INF, -60.0, 0, True, "junk", None):
        assert rate_window_or_default(
            bad, 60.0, low=0.1, high=86400.0) == 60.0


def test_guard_bad_rate_never_unlimited():
    from src.automation.contracts import ActionRequest, Observation
    from src.computer.guard import Guard

    now = [100.0]
    request = ActionRequest(
        session_id="s", step_no=1, action="click", target_ref="notepad")
    for bad in (NAN, INF, -1, 0, True, "junk"):
        guard = Guard(allowlist={"notepad"}, rate_limit_max=bad,
                      clock=lambda: now[0])
        assert guard.rate_limit_max == 30
        for _ in range(30):
            guard.record_attempt()
        decision = guard.check(request, Observation(focus="notepad"))
        assert decision.allowed is False
        assert decision.reason == "rate_limited"
    for bad in (NAN, INF, -60.0, 0, True, "junk"):
        guard = Guard(allowlist={"notepad"}, rate_limit_window=bad,
                      clock=lambda: now[0])
        assert guard.rate_limit_window == 60.0
    # Valid custom rate preserved; mutated bad window re-normalized.
    guard = Guard(allowlist={"notepad"}, rate_limit_max=2,
                  rate_limit_window=10.0, clock=lambda: now[0])
    assert (guard.rate_limit_max, guard.rate_limit_window) == (2, 10.0)
    guard.rate_limit_window = -1.0
    guard.record_attempt()
    guard.record_attempt()
    decision = guard.check(request, Observation(focus="notepad"))
    assert decision.allowed is False
    assert decision.reason == "rate_limited"


def test_integration_config_bad_rate_defaults_zero_optout():
    from src.integrations.base_adapter import IntegrationConfig

    cfg = IntegrationConfig(
        name="x", base_url="https://example.invalid",
        rate_limit_per_minute=NAN, rate_limit_per_hour=INF)
    assert cfg.rate_limit_per_minute == 60
    assert cfg.rate_limit_per_hour == 1000
    cfg = IntegrationConfig(
        name="x", base_url="https://example.invalid",
        rate_limit_per_minute=-5, rate_limit_per_hour=True)
    assert (cfg.rate_limit_per_minute, cfg.rate_limit_per_hour) == (60, 1000)
    cfg = IntegrationConfig(
        name="x", base_url="https://example.invalid",
        rate_limit_per_minute="120", rate_limit_per_hour=0)
    assert cfg.rate_limit_per_minute == 120
    assert cfg.rate_limit_per_hour == 0  # explicit opt-out preserved
    cfg.rate_limit_per_minute = NAN  # mutated stored value
    cfg.normalize_rate_limits()
    assert cfg.rate_limit_per_minute == 60


def test_gateway_rate_config_helper_never_crashes_or_silently_opens():
    from src.gateway.main import _rate_limit_per_minute

    assert _rate_limit_per_minute(None) == 0
    assert _rate_limit_per_minute(0) == 0  # shipped opt-out
    assert _rate_limit_per_minute(60) == 60
    assert _rate_limit_per_minute("60") == 60
    assert _rate_limit_per_minute(60.9) == 60
    assert _rate_limit_per_minute(10 ** 12) == 1000000
    for bad in (NAN, INF, -60, True, "junk"):
        assert _rate_limit_per_minute(bad) == 0


def test_voice_sample_rate_normalized(monkeypatch):
    from src.voice.session import VoiceSession
    from src.voice.wav_codec import samples_to_wav_bytes

    for bad in (0, -16000, NAN, INF, True, "junk", 10 ** 12):
        data = samples_to_wav_bytes([0.0, 0.0], sample_rate=bad)
        with wave.open(io.BytesIO(data), "rb") as wav:
            assert wav.getframerate() == 16000
    data = samples_to_wav_bytes([0.0], sample_rate=24000)
    with wave.open(io.BytesIO(data), "rb") as wav:
        assert wav.getframerate() == 24000
    assert VoiceSession(sample_rate=0)._sample_rate == 16000
    assert VoiceSession(sample_rate=44100)._sample_rate == 44100

    # Wake tail allocation follows the normalized rate, never negative.
    import src.voice.wake as wake

    seen = []

    class _Stream:
        def accept_waveform(self, rate, audio):
            seen.append((rate, len(audio)))

        def input_finished(self):
            pass

    class _Spotter:
        def create_stream(self):
            return _Stream()

        def is_ready(self, stream):
            return False

        def decode_stream(self, stream):
            pass

        def get_result(self, stream):
            return ""

    monkeypatch.setattr(wake, "_get_spotter", lambda: _Spotter())
    assert wake.spot_samples([0.1, 0.2], sample_rate=-16000) is False
    assert seen[0][0] == 16000
    assert seen[1] == (16000, int(0.66 * 16000))
