"""Dual-engine subtitle segments core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.subtitle_segments as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_clean_through_ts_core(ts_core):
    from src.voice.stt import TranscriptSegment
    from src.voice.subtitles import segments_to_srt

    srt = segments_to_srt([
        TranscriptSegment(start=2.0, end=3.0, text="后", speaker=1),
        TranscriptSegment(start=9.0, end=1.0, text="   "),
        TranscriptSegment(start=0.0, end=1.5, text="先", speaker=0),
    ])
    assert srt.index("[说话人1] 先") < srt.index("[说话人2] 后")
    with pytest.raises(ValueError, match="字幕段时间不合法"):
        segments_to_srt([TranscriptSegment(start=2.0, end=1.0, text="x")])
    with pytest.raises(OverflowError):
        segments_to_srt([TranscriptSegment(
            start=0.0, end=float("inf"), text="x")])


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.subtitle_segments as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.voice.stt import TranscriptSegment
    from src.voice.subtitles import segments_to_srt

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        segments_to_srt([TranscriptSegment(start=0.0, end=1.0, text="x")])
