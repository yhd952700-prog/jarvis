"""Speech judgement sweep 2026-12-26: segment bounds, chunking,
barge-in/silence setting consumption, speaker count.

Defects: NaN/Inf/negative segment bounds passed the simultaneous
commit gate (end < start is False for NaN) and landed in subtitles;
chunk_seconds NaN/Inf crashed wav chunking and negative/zero made
1-sample chunks (unbounded list); injected/mutated voice settings
NaN disabled cooldown / made barge-in unreachable / made end-of-speech
never fire, junk crashed float(); num_speakers float/bool/huge went
straight to sherpa num_clusters.
"""
import math
import queue

import numpy as np
import pytest

from src.ai import simultaneous as si
from src.voice import session as sess
from src.voice.diarization import diarize_audio


def _interp():
    return si.SentenceInterpreter(
        target_language="en",
        translate=lambda t, lang: type("R", (), {
            "text": "Hello", "tier": "model-gateway"})(),
        speak=lambda _t: None)


@pytest.mark.parametrize("start,end", [
    (math.nan, 1.0), (0.0, math.nan), (0.0, math.inf),
    (-math.inf, 1.0), (-1.0, 1.0), (True, 2.0), (0.0, "x"),
])
def test_simultaneous_rejects_bad_segment_bounds(start, end):
    with pytest.raises((si.SimultaneousError, TypeError)):
        _interp().commit_sentence(text="你好。", start=start, end=end)


def test_simultaneous_good_bounds_still_commit():
    entry = _interp().commit_sentence(text="你好。", start=0, end=0)
    assert entry["start"] == 0.0 and entry["end"] == 0.0


@pytest.mark.parametrize("bad", [math.nan, math.inf, -1.0, 0, "x", True, None])
def test_wav_chunks_bad_chunk_seconds_fall_back(bad):
    wav = sess.samples_to_wav_bytes(np.zeros(16000, dtype=np.float32))
    chunks = sess.wav_bytes_to_chunks(wav, chunk_seconds=bad)
    # Default 0.1s at 16k -> ~10 chunks, never 1-sample explosion.
    assert 5 <= len(chunks) <= 20
    assert all(len(c) > 1 for c in chunks[:-1])


def test_barge_in_nan_settings_use_defaults():
    class Detector:
        def is_speech(self, chunk):
            return True

        def reset(self):
            pass

    session = sess.VoiceSession(
        vad_detector=Detector(),
        settings_fn=lambda: {
            "interrupt_cooldown_ms": math.nan,
            "interrupt_min_ms": math.nan,
            "min_silence_duration_ms": "junk",
        })
    inbox = queue.Queue()
    inbox.put(np.zeros(6400, dtype=np.float32))  # 0.4s speech
    captured = session._poll_barge_in(inbox, speaking_since=0.0)
    assert captured is not None and len(captured) == 1


@pytest.mark.parametrize("bad", [10 ** 9, 65, 2.5, True, math.nan, "2"])
def test_diarize_rejects_bad_num_speakers(bad):
    with pytest.raises(ValueError):
        diarize_audio(b"x", num_speakers=bad)
