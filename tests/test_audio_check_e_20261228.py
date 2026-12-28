"""audio-check-e: split secret, ADS identity, encoded path,
params shadow/synonym keys, giant cap crash, evil verdict."""
import pytest

from src.common.audio_value import (
    audio_duration_or_none,
    audio_id_or_raise,
    audio_id_read_clean,
    audio_path_or_raise,
    audio_text_or_raise,
    audio_text_read_clean,
    audio_verdict_or_raise,
    playlist_params_or_none,
    playlist_space_or_none,
)

SPLIT = "s.k-" + "A" * 24


def test_split_secret_and_leading_mark_refused():
    for bad in (SPLIT, "ghp/" + "A" * 30, "́hello"):
        with pytest.raises(ValueError):
            audio_text_or_raise(bad, "title")
        assert audio_text_read_clean(bad) == ""
    with pytest.raises(ValueError):
        audio_path_or_raise(f"/tmp/{SPLIT}.mp3")
    assert playlist_params_or_none({"x": SPLIT}) is None
    # Legit prose/titles keep.
    assert audio_text_or_raise("100% coverage café 🎵", "t")
    assert audio_text_or_raise("café", "t")


def test_ads_and_double_dot_identity_refused():
    for bad in ("alice:ads", "alice:ADS", "a..b"):
        with pytest.raises(ValueError):
            audio_id_or_raise(bad, "id")
        assert audio_id_read_clean(bad) is None
        assert playlist_space_or_none(bad) is None
    assert audio_id_or_raise("llama3:8b", "id") == "llama3:8b"
    assert audio_id_or_raise("track.1", "id") == "track.1"


def test_encoded_traversal_path_refused():
    for bad in ("/tmp/%2e%2e/etc/passwd.mp3",
                "/tmp/a%2fb.mp3", "/tmp/%2e%2e%2fetc.mp3"):
        with pytest.raises(ValueError):
            audio_path_or_raise(bad)
    assert str(audio_path_or_raise("/tmp/my song.mp3"))


def test_params_case_dup_and_sensitive_synonyms_refused():
    assert playlist_params_or_none(
        {"Phase": 1, "phase": 2}) is None
    assert playlist_params_or_none({"jwt": "abc"}) is None
    assert playlist_params_or_none({"csrf": "abc"}) is None
    assert playlist_params_or_none(
        {"nested": {"jwt": "abc"}}) is None
    assert playlist_params_or_none({"phase": 1}) == {"phase": 1}
    assert playlist_params_or_none(
        {"author": "alice"}) == {"author": "alice"}


def test_giant_duration_cap_judged_not_crash():
    with pytest.raises(ValueError):
        audio_duration_or_none(1, 10 ** 400)
    with pytest.raises(ValueError):
        audio_duration_or_none(1, float("inf"))
    assert audio_duration_or_none(1.5, 10) == 1.5


def test_evil_verdict_keys_refused():
    class EvilStr(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("ok")

    with pytest.raises(ValueError):
        audio_verdict_or_raise({EvilStr("ok"): True})
    with pytest.raises(ValueError):
        audio_verdict_or_raise({1: True})
    assert audio_verdict_or_raise(
        {"action": "ok"}) == {"action": "ok"}
