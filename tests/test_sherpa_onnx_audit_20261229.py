"""sherpa-onnx audit guard: wake-word (KWS) verdict.

Always-on keyword spotting must never open listening on
a near-miss, on non-speech, or without the owner's exact
opt-in; garbage never wakes.
"""
from src.common.voice_value import (
    judged_wake_word,
    wake_word_may_listen,
)


def test_exact_phrase_over_threshold_wakes():
    assert judged_wake_word(0.9, 0.5, True, True, True) == "wake"
    assert wake_word_may_listen(0.9, 0.5, True, True, True) is True
    # boundary: score exactly at the per-keyword threshold
    assert judged_wake_word(0.5, 0.5, True, True, True) == "wake"


def test_near_miss_and_non_speech_never_wake():
    # below threshold: a similar-sounding word, not the wake phrase
    assert judged_wake_word(0.4, 0.5, True, True, True) == "ignore"
    # phrase not an exact enrolled match
    assert judged_wake_word(0.99, 0.5, False, True, True) == "ignore"
    # VAD says no speech (TV / noise scored by the spotter)
    assert judged_wake_word(0.99, 0.5, True, False, True) == "ignore"
    assert wake_word_may_listen(0.99, 0.5, False, True, True) is False


def test_no_owner_opt_in_refuses_always_on_listening():
    assert judged_wake_word(
        0.99, 0.5, True, True, False) == "refuse_disabled"
    assert wake_word_may_listen(
        0.99, 0.5, True, True, False) is False


def test_garbage_refuses_never_wakes():
    for args in [
        (None, 0.5, True, True, True),
        (True, 0.5, True, True, True),
        ("0.9", 0.5, True, True, True),
        (float("nan"), 0.5, True, True, True),
        (float("inf"), 0.5, True, True, True),
        (1.5, 0.5, True, True, True),
        (-0.1, 0.5, True, True, True),
        (0.9, None, True, True, True),
        (0.9, 0, True, True, True),
        (0.9, 1.5, True, True, True),
        (0.9, "0.5", True, True, True),
        (0.9, 0.5, 1, True, True),
        (0.9, 0.5, True, "yes", True),
        (0.9, 0.5, True, True, 1),
    ]:
        assert judged_wake_word(*args) is None
        assert wake_word_may_listen(*args) is False
