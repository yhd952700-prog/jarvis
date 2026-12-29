"""whisper.cpp audit guard: ASR model fit judgement."""
from src.common.voice_value import (
    asr_model_may_load,
    judged_asr_model,
)


def test_fitting_model_loads():
    assert judged_asr_model("small", "zh", 2048) == "fit"
    assert asr_model_may_load("small", "zh", 2048) is True
    # boundary: README runtime memory for base ~388 MB
    assert judged_asr_model("base", "en", 388) == "fit"
    # english-only model with english is fine
    assert judged_asr_model("base.en", "en", 1024) == "fit"
    assert judged_asr_model("large-v3-turbo", "zh", 4096) == "fit"


def test_too_large_and_language_mismatch_refuse():
    # large needs ~3.9 GB; 1 GB machine must not load it
    assert judged_asr_model("large-v3", "zh", 1024) == "too_large"
    assert asr_model_may_load("large-v3", "zh", 1024) is False
    assert judged_asr_model("base", "en", 387) == "too_large"
    # english-only weights cannot transcribe chinese
    assert judged_asr_model("base.en", "zh", 8192) == \
        "language_mismatch"
    assert asr_model_may_load("tiny.en", "zh", 8192) is False


def test_garbage_refuses_never_loads():
    for args in [
        (None, "zh", 2048),
        ("huge", "zh", 999999),
        ("SMALL", "zh", 2048),
        ("small ", "zh", 2048),
        ("large", "zh", 999999),
        ("small", None, 2048),
        ("small", "ZH", 2048),
        ("small", "zh-CN", 2048),
        ("small", "", 2048),
        ("small", "zh", None),
        ("small", "zh", True),
        ("small", "zh", "2048"),
        ("small", "zh", 0),
        ("small", "zh", -1),
        ("small", "zh", 10 ** 9),
    ]:
        assert judged_asr_model(*args) is None
        assert asr_model_may_load(*args) is False
