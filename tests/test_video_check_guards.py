"""video-check guards: frame extraction + ffmpeg convert residual shapes."""
import sys, types
import pytest
from src.ai.perception import _extract_video_frames

class _Stream: type = "video"
class _Frame:
    def __init__(self, w=64, h=64, t=0.0): self.width, self.height, self.time = w, h, t
    def to_image(self):
        from PIL import Image
        return Image.new("RGB", (min(self.width,64), min(self.height,64)))
class _Container:
    duration = 2_000_000
    streams = [_Stream()]
    def __init__(self, frames): self._frames = frames
    def decode(self, stream):
        yield from self._frames
    def close(self): pass

def _fake_av(monkeypatch, frames):
    av = types.SimpleNamespace(open=lambda buf: _Container(frames))
    monkeypatch.setitem(sys.modules, "av", av)

def test_extract_max_frames_garbage(monkeypatch):
    _fake_av(monkeypatch, [_Frame()])
    for bad in (0, -1, True, 2.9, "3", [3], None):
        with pytest.raises(ValueError):
            _extract_video_frames(b"vid", bad)
    assert len(_extract_video_frames(b"vid", 99999)) == 1  # clamped, no crash

def test_extract_data_garbage(monkeypatch):
    _fake_av(monkeypatch, [_Frame()])
    for bad in ("str", [1], None, b""):
        with pytest.raises(ValueError):
            _extract_video_frames(bad, 12)

def test_extract_decode_crash_wrapped(monkeypatch):
    def boom(buf):
        c = _Container([])
        def decode(stream): raise RuntimeError("avcodec_send_packet token=secret")
        c.decode = decode
        return c
    monkeypatch.setitem(sys.modules, "av", types.SimpleNamespace(open=boom))
    with pytest.raises(ValueError) as ei:
        _extract_video_frames(b"vid", 12)
    assert "secret" not in str(ei.value)

def test_extract_huge_frame_capped(monkeypatch):
    _fake_av(monkeypatch, [_Frame(8000, 8000)])
    with pytest.raises(ValueError):
        _extract_video_frames(b"vid", 12)

def test_convert_parent_file_and_format(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    src = tmp_path / "in.mp4"; src.write_bytes(b"x")
    (tmp_path / "blocker").write_text("x")
    from src.ai.tools.oss_tools import media_convert_ffmpeg
    r = media_convert_ffmpeg(input_path=str(src), out_format="mp4",
                             out_path="blocker/x.mp4")
    assert r["success"] is False
    r = media_convert_ffmpeg(input_path=str(src), out_format=" MP4 ",
                             out_path="blocker/x.mp4")
    assert "只支持" not in r.get("error", "")  # format normalized, parent fails
    r = media_convert_ffmpeg(input_path=str(src), out_format="mp4",
                             out_path="in.mp4")
    assert r["success"] is False  # same src/target refused, source intact
    assert src.read_bytes() == b"x"
