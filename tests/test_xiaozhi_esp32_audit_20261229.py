"""XiaoZhi ESP32 audit guard: wake-gated audio streaming.

Offline wake word on device; audio streams to cloud only
after exact wake inside a bounded session window.
"""
from src.common.voice_value import (
    judged_wake_stream, wake_stream_may_open)


def test_no_wake_no_stream():
    assert judged_wake_stream(False, 0, True) == "closed"
    assert not wake_stream_may_open(False, 0, True)


def test_wake_opens_full_duplex_with_aec():
    assert judged_wake_stream(True, 1_000, True) == "full_duplex"
    assert wake_stream_may_open(True, 1_000, True)


def test_wake_without_aec_half_duplex():
    assert judged_wake_stream(True, 1_000, False) == "half_duplex"
    assert wake_stream_may_open(True, 1_000, False)


def test_expired_or_garbage_never_opens():
    assert judged_wake_stream(True, 999_999, True) == "closed"
    assert judged_wake_stream("yes", 0, True) is None
    assert judged_wake_stream(True, "0", True) is None
    assert judged_wake_stream(True, -1, True) is None
    assert judged_wake_stream(True, 0, 1) is None
    assert not wake_stream_may_open("yes", 0, True)
