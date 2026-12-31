"""Guard: rms_volume must accept numpy sample chunks (CI 52920303145).

Voice session chunks are numpy float32 arrays; rms_volume only
accepted exact list/tuple, so every chunk read as silence 0.0,
the wake spot never fired and 6 voice-session tests FAILED
(empty transcript prompt '', turns_done 0, last_turn None,
wav energy 0.0). Same family as dict_keys in exact_str_items:
the exact-container table missed the real caller's type.
"""
import numpy as np

from src.common import volume_value


def _capture_judge(monkeypatch):
    seen = {}

    def fake_judge(method, params):
        seen["method"] = method
        seen["samples"] = params["samples"]
        return 0.1414

    monkeypatch.setattr(volume_value, "_judge", fake_judge)
    return seen


def test_ndarray_chunk_reaches_judge_as_value_facts(monkeypatch):
    seen = _capture_judge(monkeypatch)
    chunk = np.array([0.1, -0.2, 0.3], dtype=np.float32)
    assert volume_value.rms_volume(chunk) == 0.1414
    assert seen["method"] == "rms"
    assert [fact["kind"] for fact in seen["samples"]] == ["value"] * 3


def test_numpy_scalar_fact_is_value():
    assert volume_value._fact(np.float32(0.5))["kind"] == "value"
    assert volume_value._fact(np.int16(3))["kind"] == "value"
    assert volume_value._fact(np.bool_(True))["kind"] == "bool"


def test_garbage_chunks_still_silence(monkeypatch):
    seen = _capture_judge(monkeypatch)
    assert volume_value.rms_volume("loud") == 0.0
    assert volume_value.rms_volume(None) == 0.0
    assert volume_value.rms_volume(np.array([[0.5]], dtype=np.float32)) == 0.0
    assert volume_value.rms_volume(np.array([True], dtype=bool)) == 0.0
    assert "samples" not in seen
