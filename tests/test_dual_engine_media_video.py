"""media/video judgement sole authority is the TS core (167A)."""
from __future__ import annotations

import shutil

import pytest
from PIL import Image

from src.dual_engine import media_video_judgement as contract
from src.media.video import image_to_video


def _img(tmp_path, size=(128, 96)):
    path = tmp_path / "in.png"
    Image.new("RGB", size, (10, 20, 30)).save(path)
    return path


@pytest.mark.skipif(shutil.which("ffmpeg") is None,
                    reason="no ffmpeg on this machine")
def test_video_judged_by_ts_core(tmp_path):
    src = _img(tmp_path)
    video = image_to_video(src, tmp_path / "clip.mp4",
                           duration=0.01, fps=1, zoom=0.0)
    assert video.engine == "kenburns"
    assert video.fps == 12
    assert abs(video.duration - 1.0) < 0.6


def test_missing_and_small_judged_by_ts_core(tmp_path):
    with pytest.raises(ValueError, match="找不到源图片"):
        image_to_video(tmp_path / "nope.png", tmp_path / "o.mp4")
    small = _img(tmp_path, size=(32, 32))
    if shutil.which("ffmpeg"):
        with pytest.raises(ValueError, match="源图片太小"):
            image_to_video(small, tmp_path / "o.mp4")


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        image_to_video(_img(tmp_path), tmp_path / "o.mp4")
