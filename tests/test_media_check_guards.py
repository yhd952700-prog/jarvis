"""media-check guards: video residual shapes fail closed, tool not shadowed."""
from pathlib import Path

import pytest
from PIL import Image

from src.ai.tools.media_tools import video_generate
from src.media.video import MediaVideo, image_to_video


def _img(tmp_path, size=(128, 128)):
    p = tmp_path / "a.png"
    Image.new("RGB", size).save(p)
    return p


def test_video_generate_image_path_not_shadowed(tmp_path):
    img = _img(tmp_path)
    result = video_generate(image_path=str(img), duration=1)
    assert result["success"] is True
    assert Path(result["path"]).is_file()


def test_video_generate_duration_bool_container_fail(tmp_path):
    img = _img(tmp_path)
    for bad in (True, [5], {"s": 5}, float("nan"), float("inf")):
        result = video_generate(image_path=str(img), duration=bad)
        assert result["success"] is False


def test_image_to_video_shape_garbage_value_error(tmp_path):
    img = _img(tmp_path)
    with pytest.raises(ValueError):
        image_to_video([str(img)], tmp_path / "v.mp4", duration=1)
    with pytest.raises(ValueError):
        image_to_video(img, [str(tmp_path / "v.mp4")], duration=1)
    with pytest.raises(ValueError):
        image_to_video(img, tmp_path, duration=1)
    with pytest.raises(ValueError):
        image_to_video(img, img / "v.mp4", duration=1)
    with pytest.raises(ValueError):
        image_to_video(img, tmp_path / "v.mp4", duration=True)
    with pytest.raises(ValueError):
        image_to_video(img, tmp_path / "v.mp4", duration=1, fps=24.9)
    with pytest.raises(ValueError):
        image_to_video(img, tmp_path / "v.mp4", duration=1, fps=True)
    with pytest.raises(ValueError):
        image_to_video(img, tmp_path / "v.mp4", duration=1, zoom=True)


def test_media_video_direct_garbage():
    with pytest.raises(ValueError):
        MediaVideo(path=["x"], engine={"a": 1}, width="wide", height=-1,
                   duration=float("nan"), fps="x", source_image=None)


def test_odd_dimensions_render_even(tmp_path):
    img = _img(tmp_path, (127, 127))
    video = image_to_video(img, tmp_path / "odd.mp4", duration=1)
    assert video.width % 2 == 0 and video.height % 2 == 0
    assert Path(video.path).is_file()
