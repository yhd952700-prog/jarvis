"""LiveKit Agents audit guard: turn-end judgement.

Semantic turn detection design only; the LiveKit turn
models are under the restricted LiveKit Model License
(framework-only), so no verdict may require them: a
silence-only fallback must exist.
"""
from src.common.voice_value import (
    judged_turn_end,
    turn_may_respond,
)


def test_semantic_turn_end_responds():
    assert judged_turn_end(600, 0.9, True, False) == "respond"
    assert turn_may_respond(600, 0.9, True, False) is True
    # boundary: 500ms silence floor, 0.7 semantic floor
    assert judged_turn_end(500, 0.7, True, False) == "respond"


def test_wait_while_talking_or_unfinished():
    # user still speaking: never respond over them
    assert judged_turn_end(5000, 0.99, True, True) == "wait"
    # transcript not final: partial words are not a turn
    assert judged_turn_end(5000, 0.99, False, False) == "wait"
    # too little silence even if semantics look done
    assert judged_turn_end(100, 0.99, True, False) == "wait"
    # semantics say mid-thought: keep waiting
    assert judged_turn_end(2000, 0.3, True, False) == "wait"
    assert turn_may_respond(2000, 0.3, True, False) is False


def test_silence_fallback_without_restricted_model():
    # no semantic model at all: longer silence still ends
    assert judged_turn_end(1500, None, True, False) == "respond"
    assert judged_turn_end(1000, None, True, False) == "wait"
    # max-wait cap: low semantics cannot hang forever
    assert judged_turn_end(6000, 0.1, True, False) == "respond"
    assert judged_turn_end(6000, None, True, False) == "respond"


def test_garbage_refuses_never_responds():
    for args in [
        (None, 0.9, True, False),
        (True, 0.9, True, False),
        ("600", 0.9, True, False),
        (-1, 0.9, True, False),
        (10 ** 9, 0.9, True, False),
        (600, True, True, False),
        (600, "0.9", True, False),
        (600, float("nan"), True, False),
        (600, float("inf"), True, False),
        (600, 1.5, True, False),
        (600, -0.1, True, False),
        (600, 0.9, "yes", False),
        (600, 0.9, 1, False),
        (600, 0.9, True, "no"),
        (600, 0.9, True, 0),
        (600, 0.9, None, False),
    ]:
        assert judged_turn_end(*args) is None
        assert turn_may_respond(*args) is False
