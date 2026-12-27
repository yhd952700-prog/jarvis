"""voice-check guards: voice residual shapes fail closed/human."""
import pytest

from src.voice.diarization import SpeakerTurn, assign_speakers
from src.voice.stt import TranscriptSegment
from src.voice.subtitles import _clean_rows
from src.voice.voiceprint import (
    calibrate_threshold, decode_audio, delete_enrollment, enroll,
    verify, voiceprint_status,
)


def test_voiceprint_principal_garbage_no_attribute_error():
    with pytest.raises(ValueError):
        enroll(["x"], [([0.1] * 16000, "a.wav")])
    assert verify(123, [0.1] * 16000)["reason"] == "not_enrolled"
    assert delete_enrollment(["x"]) is False
    assert voiceprint_status(["x"])["enrolled"] is False


def test_voiceprint_clips_and_calibrate_shapes():
    assert calibrate_threshold(None)[1]["calibrated"] is False
    assert calibrate_threshold("0.9")[1]["calibrated"] is False
    with pytest.raises(ValueError):
        enroll("u", "abc")
    with pytest.raises(ValueError):
        enroll("u", [([0.1] * 16000, "a.wav", "extra")])
    with pytest.raises(ValueError):
        enroll("u", [("hello", "a.wav")])
    with pytest.raises(ValueError):
        enroll("u", [([[0.1] * 16000, [0.1] * 16000], "a.wav")])
    with pytest.raises(ValueError):
        enroll("u", [([float("nan")] * 16000, "a.wav")])


def test_decode_audio_shape_human_errors():
    with pytest.raises(ValueError):
        decode_audio(b"x" * 10, ["a.wav"])
    with pytest.raises(ValueError):
        decode_audio("hello world hello", "a.wav")
    with pytest.raises(ValueError):
        decode_audio([1, 2, 3], "a.wav")


def test_speaker_turn_and_assign_shapes():
    with pytest.raises(ValueError):
        SpeakerTurn(start="x", end=1.0, speaker=0)
    with pytest.raises(ValueError):
        SpeakerTurn(start=0.0, end=1.0, speaker={"token": "s"})
    seg = TranscriptSegment(0, 1, "hi")
    # duck-typed garbage turn speaker reads honest unknown, never rides
    class Turn:
        start, end, speaker = 0.0, 1.0, {"token": "secret"}
    assert assign_speakers([seg], [Turn()])[0].speaker is None
    with pytest.raises(ValueError):
        assign_speakers(
            [TranscriptSegment(0, 1, {"token": "s"})],
            [SpeakerTurn(0, 1, 0)])
    with pytest.raises(ValueError):
        assign_speakers(
            [TranscriptSegment("0", 1, "hi")], [SpeakerTurn(0, 1, 0)])


def test_subtitle_segment_shapes():
    with pytest.raises(ValueError):
        _clean_rows([TranscriptSegment(0, 1, {"token": "s"})])
    with pytest.raises(ValueError):
        _clean_rows([TranscriptSegment(0, 1, "hi", speaker=True)])
    with pytest.raises(ValueError):
        _clean_rows([TranscriptSegment(0, 1, "hi", speaker=1.9)])
    with pytest.raises(ValueError):
        _clean_rows([TranscriptSegment(0, 1, "hi", speaker=-3)])
    with pytest.raises(ValueError):
        _clean_rows([TranscriptSegment(True, 2, "hi")])
    with pytest.raises(ValueError):
        _clean_rows("hello")
    # empty-text segment still skipped without time validation
    assert _clean_rows([TranscriptSegment(9.0, 1.0, "   ")]) == []
