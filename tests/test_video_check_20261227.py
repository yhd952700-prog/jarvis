"""video-check 20261227 guards: VideoPlugin residual shapes.

Probe-proven: extract_subtitles read a pre-existing output file
as subtitle text with success=True (unchecked ffmpeg result),
track_index=-1 fake success, output=source read back binary;
extract_frame returned True when imwrite failed (parent is file);
max_frames=0 meant unlimited; interval=0 looped forever;
get_info returned fake VideoInfo for directories/text files;
negative/NaN/string timestamps crashed or were accepted;
thumbnail garbage dimensions crashed inside OpenCV.
"""
import json
import subprocess
import sys
import types

import pytest

from plugins.plugin_base import PluginExecutionError
from plugins.video.video_plugin import VideoPlugin


class _Frame:
    shape = (96, 128, 3)


class _Cap:
    def __init__(self, path):
        self.path = path

    def isOpened(self):
        return True

    def get(self, prop):
        return {1: 10.0, 2: 20, 3: 128, 4: 96, 5: 0}.get(prop, 0)

    def set(self, prop, value):
        return True

    def read(self):
        return True, _Frame()

    def release(self):
        pass


def _plugin(monkeypatch, imwrite_ok=True):
    cv2 = types.SimpleNamespace(
        VideoCapture=_Cap,
        CAP_PROP_FPS=1, CAP_PROP_FRAME_COUNT=2, CAP_PROP_FRAME_WIDTH=3,
        CAP_PROP_FRAME_HEIGHT=4, CAP_PROP_FOURCC=5,
        CAP_PROP_POS_FRAMES=6, CAP_PROP_POS_MSEC=7,
        INTER_AREA=1,
        imwrite=lambda path, frame: imwrite_ok,
        resize=lambda frame, size, interpolation=None: frame,
    )
    monkeypatch.setitem(sys.modules, "cv2", cv2)
    plugin = VideoPlugin()
    plugin._has_opencv = True
    plugin._has_ffmpeg = True
    plugin.activate()
    return plugin


def _video(tmp_path, name="v.mp4"):
    path = tmp_path / name
    path.write_bytes(b"fake-video-bytes")
    return path


def test_get_info_garbage_neutral(monkeypatch, tmp_path):
    plugin = _plugin(monkeypatch)
    for bad in ({"api_key": "SECRET123"}, None, 42, str(tmp_path),
                str(tmp_path / "missing-SECRET123.mp4")):
        with pytest.raises((PluginExecutionError, FileNotFoundError)) as ei:
            plugin.get_info(bad)
        assert "SECRET123" not in str(ei.value)
    text = tmp_path / "notes.srt"
    text.write_text("hello")
    with pytest.raises(PluginExecutionError):
        plugin.get_info(str(text))
    info = plugin.get_info(str(_video(tmp_path)))
    assert (info.width, info.height, info.fps) == (128, 96, 10.0)


def test_extract_frame_judged_and_honest(monkeypatch, tmp_path):
    plugin = _plugin(monkeypatch)
    src = _video(tmp_path)
    out = tmp_path / "f.jpg"
    assert plugin.extract_frame(str(src), str(out), 0.5) is True
    for bad_ts in (-1, float("nan"), float("inf"), True, [1], None):
        with pytest.raises(PluginExecutionError):
            plugin.extract_frame(str(src), str(out), bad_ts)
    for bad_out in ({"api_key": "SECRET123"}, str(tmp_path), None):
        with pytest.raises(PluginExecutionError) as ei:
            plugin.extract_frame(str(src), bad_out, 0.5)
        assert "SECRET123" not in str(ei.value)
    failing = _plugin(monkeypatch, imwrite_ok=False)
    assert failing.extract_frame(str(src), str(out), 0.5) is False


def test_extract_frames_bounds(monkeypatch, tmp_path):
    plugin = _plugin(monkeypatch)
    src = _video(tmp_path)
    result = plugin.extract_frames(str(src), str(tmp_path / "frames"),
                                   0.5, 0, 0.0, 1.0)
    assert result.frames_extracted == 0 and result.frame_files == []
    result = plugin.extract_frames(str(src), str(tmp_path / "frames"),
                                   0.5, 2, 0.0, 1.0, "PNG")
    assert result.frames_extracted == 2
    assert all(f.endswith(".png") for f in result.frame_files)
    for kwargs in ({"interval_seconds": 0}, {"interval_seconds": -1},
                   {"max_frames": -1}, {"max_frames": True},
                   {"max_frames": 2.5}, {"start_seconds": -1},
                   {"start_seconds": 2.0, "end_seconds": 1.0},
                   {"output_format": "../../evil"},
                   {"output_format": {"api_key": "SECRET123"}}):
        with pytest.raises(PluginExecutionError) as ei:
            plugin.extract_frames(str(src), str(tmp_path / "frames"),
                                  **kwargs)
        assert "SECRET123" not in str(ei.value)


def test_thumbnail_judged_and_honest(monkeypatch, tmp_path):
    plugin = _plugin(monkeypatch)
    src = _video(tmp_path)
    out = tmp_path / "t.jpg"
    assert plugin.generate_thumbnail(str(src), str(out), 0.5, 64) is True
    for bad in (-10, 0, 10.5, True, "64", {"api_key": "SECRET123"}):
        with pytest.raises(PluginExecutionError) as ei:
            plugin.generate_thumbnail(str(src), str(out), 0.5, bad)
        assert "SECRET123" not in str(ei.value)
    with pytest.raises(PluginExecutionError):
        plugin.generate_thumbnail(str(src), str(out), float("nan"))
    failing = _plugin(monkeypatch, imwrite_ok=False)
    assert failing.generate_thumbnail(str(src), str(out), 0.5) is False


def _fake_subprocess(monkeypatch, ffmpeg_ok=True):
    def run(cmd, capture_output=True, text=False, timeout=None):
        if cmd[0] == "ffprobe":
            return subprocess.CompletedProcess(
                cmd, 0, stdout=json.dumps(
                    {"streams": [{"codec_type": "subtitle"}]}))
        if ffmpeg_ok:
            with open(cmd[-1], "w", encoding="utf-8") as fh:
                fh.write("1\n00:00:00,000 --> 00:00:01,000\nhello\n")
            return subprocess.CompletedProcess(cmd, 0, stdout="")
        return subprocess.CompletedProcess(cmd, 1, stdout="")

    monkeypatch.setattr(subprocess, "run", run)


def test_extract_subtitles_no_fake_success(monkeypatch, tmp_path):
    plugin = _plugin(monkeypatch)
    src = _video(tmp_path, "v.mkv")
    existing = tmp_path / "passwd"
    existing.write_text("root:SECRET123\n")
    _fake_subprocess(monkeypatch, ffmpeg_ok=False)
    result = plugin.extract_subtitles(str(src), str(existing), 0)
    assert result["success"] is False
    assert "SECRET123" not in result["subtitle_text"]
    assert existing.read_text() == "root:SECRET123\n"
    for bad_track in (-1, "0", True, 1.5, None):
        result = plugin.extract_subtitles(
            str(src), str(tmp_path / "o.srt"), bad_track)
        assert result["success"] is False
    result = plugin.extract_subtitles(str(src), str(src), 0)
    assert result["success"] is False
    assert src.read_bytes() == b"fake-video-bytes"
    _fake_subprocess(monkeypatch, ffmpeg_ok=True)
    result = plugin.extract_subtitles(str(src), str(existing), 0)
    assert result["success"] is False
    assert "SECRET123" not in result["subtitle_text"]
    assert existing.read_text() == "root:SECRET123\n"
    out = tmp_path / "o.srt"
    result = plugin.extract_subtitles(str(src), str(out), 0)
    assert result["success"] is True and "hello" in result["subtitle_text"]
    assert "hello" in out.read_text()
    result = plugin.extract_subtitles(str(src), str(out), 0)
    assert result["success"] is False
    assert "hello" in out.read_text()


def test_tampered_flags_and_config(monkeypatch):
    plugin = _plugin(monkeypatch)
    plugin._has_opencv = "false"
    plugin._has_ffmpeg = "false"
    assert plugin.is_available() is False
    fresh = VideoPlugin()
    assert fresh.initialize(config={"api_key": "SECRET123"}) in (True, False)
    assert fresh.initialize(config=["SECRET123"]) is False
    assert "SECRET123" not in (fresh._error or "")
