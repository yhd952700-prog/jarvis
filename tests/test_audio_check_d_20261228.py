"""audio-check-d: namespace identity, invisible text, params -0.0."""
import math

import pytest

from src.common.audio_value import (
    audio_id_or_raise,
    audio_id_read_clean,
    audio_path_or_raise,
    audio_text_or_raise,
    audio_text_read_clean,
    playlist_params_or_none,
    playlist_space_or_none,
)


def test_namespace_prefix_second_identity_refused():
    # agent:/bot:/space:/human: ... rode as a second
    # playlist/track/space identity beside the bare name
    # (approval/budget/member faces already refuse them).
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "human:alice", "owner:alice", "system:alice",
                "company:alice", "ａgent:alice", "human/alice"):
        with pytest.raises(ValueError):
            audio_id_or_raise(bad, "id")
        assert audio_id_read_clean(bad) is None
        assert playlist_space_or_none(bad) is None
    # Real colon names and non-Latin ids keep.
    assert audio_id_or_raise("llama3:8b", "id") == "llama3:8b"
    assert audio_id_or_raise("café", "id") == "café"
    assert audio_id_or_raise("中文歌单", "id") == "中文歌单"
    assert playlist_space_or_none("alice") == "alice"


def test_invisible_shadow_text_refused():
    # Enclosing marks, invisible fillers and private-use /
    # unassigned codepoints rode titles and paths verbatim.
    for bad in ("hello\u20d0", "hello\u2800", "hello\u3164",
                "hello\ufffc", "hello\ue000", "hello\u0378",
                "hello\u034f", "hello\U000e0041"):
        with pytest.raises(ValueError):
            audio_text_or_raise(bad, "title")
        assert audio_text_read_clean(bad) == ""
    with pytest.raises(ValueError):
        audio_path_or_raise("/tmp/a\u20d0.wav")
    # Legit titles keep: emoji, combining accents, CJK.
    assert audio_text_or_raise("My Song 🎵", "title") == "My Song 🎵"
    assert audio_text_or_raise("cafe\u0301", "title") == "cafe\u0301"
    assert audio_text_or_raise("中文标题", "title") == "中文标题"


def test_playlist_params_negative_zero_normalised():
    cleaned = playlist_params_or_none(
        {"position": -0.0, "nested": {"offset": -0.0},
         "items": [-0.0, 1.5]})
    assert cleaned is not None
    assert math.copysign(1.0, cleaned["position"]) == 1.0
    assert math.copysign(1.0, cleaned["nested"]["offset"]) == 1.0
    assert math.copysign(1.0, cleaned["items"][0]) == 1.0
    assert cleaned["items"][1] == 1.5
