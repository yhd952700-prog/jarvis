"""FunASR audit guard: hotword boost judgement.

Toolkit MIT, model weights under the separate FunASR
Model License 1.1; design only, no code or weights
copied. Hotword boosting must recognise names without
over-boosting into substitutions.
"""
from src.common.voice_value import (
    hotword_may_apply,
    judged_hotword_boost,
)


def test_bounded_hotword_applies():
    assert judged_hotword_boost("贾维斯", 20) == "apply"
    assert hotword_may_apply("贾维斯", 20) is True
    # boundaries: weight 1 and 50 both apply
    assert judged_hotword_boost("叶宏达", 1) == "apply"
    assert judged_hotword_boost("LIUHAO", 50) == "apply"


def test_overboost_refused_never_substitutes():
    # excessive boost manufactures the word everywhere
    assert judged_hotword_boost("贾维斯", 51) == \
        "refuse_overboost"
    assert judged_hotword_boost("贾维斯", 1000) == \
        "refuse_overboost"
    assert hotword_may_apply("贾维斯", 51) is False
    # zero weight is honestly no boost, not an apply
    assert judged_hotword_boost("贾维斯", 0) == "no_boost"
    assert hotword_may_apply("贾维斯", 0) is False


def test_garbage_word_refuses():
    for word in ["", " ", "贾 维斯", "贾维斯\n", "x" * 33,
                 None, 42, True, ["贾维斯"]]:
        assert judged_hotword_boost(word, 20) is None
        assert hotword_may_apply(word, 20) is False


def test_garbage_weight_refuses():
    for weight in [None, True, "20", 20.0, -1,
                   float("nan"), float("inf")]:
        assert judged_hotword_boost("贾维斯", weight) is None
        assert hotword_may_apply("贾维斯", weight) is False
