"""Guard patrol112: tinytag audio_tag_summary + audio-tag-check entry."""
import base64
import io
import struct
import wave

import pytest
from fastapi import HTTPException

from src.common.audio_tag import audio_tag_summary
from src.gateway.text_tools_api import (
    _CATALOG, _EXAMPLES, _RUNNERS, _run_audio_tag_check)


def _wav(seconds=1, rate=8000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<h", 0) * rate * seconds)
    return buf.getvalue()


def test_wav_known_answer():
    out = audio_tag_summary(_wav())
    assert out["duration_s"] == pytest.approx(1.0, abs=0.01)
    assert out["sample_rate"] == 8000
    assert out["channels"] == 1
    assert out["has_title"] is False


def test_fail_closed():
    assert audio_tag_summary(b"") is None
    assert audio_tag_summary(None) is None
    assert audio_tag_summary("not-bytes") is None
    assert audio_tag_summary(b"garbage-not-audio") is None


def test_entry_catalog_and_run():
    ids = [t[0] for t in _CATALOG]
    assert "audio-tag-check" in ids
    assert "audio-tag-check" in _RUNNERS
    assert "audio-tag-check" in _EXAMPLES
    out = _run_audio_tag_check(
        base64.b64encode(_wav()).decode(), {})
    assert out["sample_rate"] == 8000
    with pytest.raises(HTTPException) as exc:
        _run_audio_tag_check("!!!not-base64!!!", {})
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        _run_audio_tag_check(
            base64.b64encode(b"garbage").decode(), {})
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        _run_audio_tag_check(
            base64.b64encode(_wav()).decode(), {"x": 1})
    assert exc.value.status_code == 400
