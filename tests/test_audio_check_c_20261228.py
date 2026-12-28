"""audio-check-c: shadow/reserved identity, -0.0, duration text."""
import math

import pytest

from src.common.audio_value import (
    audio_duration_or_none,
    audio_duration_text_or_none,
    audio_id_or_raise,
    audio_id_read_clean,
    playlist_space_or_none,
    wav_samples_or_raise,
)


def test_shadow_identity_one_identity():
    # Fullwidth was a second playlist/track/space identity.
    assert audio_id_or_raise("ａlice", "id") == "alice"
    assert audio_id_read_clean("ａlice") == "alice"
    assert audio_id_or_raise("café", "id") == "café"
    assert audio_id_or_raise("中文歌单", "id") == "中文歌单"


def test_reserved_homoglyph_punct_refused():
    for bad in ("аlice", "null", "none", "undefined", "n/a",
                "global_legacy", "role:admin", "!!!", "---"):
        with pytest.raises(ValueError):
            audio_id_or_raise(bad, "id")
        assert audio_id_read_clean(bad) is None
    assert playlist_space_or_none("null") is None
    assert playlist_space_or_none("global_legacy") is None


def test_negative_zero_normalised():
    seconds = audio_duration_or_none(-0.0)
    assert seconds == 0.0 and math.copysign(1.0, seconds) == 1.0
    samples = wav_samples_or_raise([-0.0, 0.5])
    assert math.copysign(1.0, samples[0]) == 1.0


def test_duration_text_shadow_spellings():
    # Underscore/fullwidth/padded spellings read the true value
    # or refuse -- never a second spelling of the same duration.
    assert audio_duration_text_or_none("12.5") == 12.5
    assert audio_duration_text_or_none("１２.５") == 12.5
    assert audio_duration_text_or_none(" 12 ") == 12.0
    for bad in ("1_0", "1_000.5"):
        with pytest.raises(ValueError):
            audio_duration_text_or_none(bad)
