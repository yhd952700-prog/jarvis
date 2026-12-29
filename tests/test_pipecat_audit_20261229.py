"""Pipecat audit guard: barge-in vs backchannel vs noise."""
from src.common.voice_value import (
    barge_in_may_stop_tts,
    judged_barge_in,
)


def test_real_interruption_stops_tts():
    # confident, sustained, multi-word speech over the agent
    assert judged_barge_in(0.9, 800, 4, True) == "interrupt"
    assert barge_in_may_stop_tts(0.9, 800, 4, True) is True
    # boundary: Pipecat VAD defaults 0.7 confidence / 0.2s start
    assert judged_barge_in(0.7, 200, 2, True) == "interrupt"
    # long single word is still a real interruption
    assert judged_barge_in(0.9, 900, 1, True) == "interrupt"


def test_backchannel_and_noise_never_stop_tts():
    # short single-word acknowledgement: keep talking
    assert judged_barge_in(0.9, 300, 1, True) == "backchannel"
    assert barge_in_may_stop_tts(0.9, 300, 1, True) is False
    # low confidence or too brief: noise / cough
    assert judged_barge_in(0.5, 800, 4, True) == "ignore"
    assert judged_barge_in(0.9, 100, 4, True) == "ignore"
    assert barge_in_may_stop_tts(0.5, 800, 4, True) is False
    # agent not speaking: nothing to interrupt
    assert judged_barge_in(0.9, 800, 4, False) == "ignore"
    assert barge_in_may_stop_tts(0.9, 800, 4, False) is False


def test_garbage_refuses_never_stops():
    for args in [
        (None, 800, 4, True),
        (True, 800, 4, True),
        ("0.9", 800, 4, True),
        (float("nan"), 800, 4, True),
        (float("inf"), 800, 4, True),
        (1.5, 800, 4, True),
        (-0.1, 800, 4, True),
        (0.9, True, 4, True),
        (0.9, "800", 4, True),
        (0.9, -1, 4, True),
        (0.9, 10 ** 9, 4, True),
        (0.9, 800, True, True),
        (0.9, 800, -1, True),
        (0.9, 800, 4, "yes"),
        (0.9, 800, 4, 1),
        (0.9, 800, 4, None),
    ]:
        assert judged_barge_in(*args) is None
        assert barge_in_may_stop_tts(*args) is False


def test_zero_words_is_noise_not_backchannel():
    assert judged_barge_in(0.9, 800, 0, True) == "ignore"
    assert judged_barge_in(1, 200, 2, True) == "interrupt"
