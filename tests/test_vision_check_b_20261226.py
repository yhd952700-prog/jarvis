"""vision-check-b guards: image_batch/image_format residual shapes."""
import io

import pytest
from PIL import Image

from src.ai.image_batch import ImageBatchError, convert_batch
from src.common.image_format import ImageProbe, probe_image


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, format="PNG")
    return buf.getvalue()


PNG = _png()
BASE = dict(space_id="s1", images=[{"name": "a", "data": PNG}],
            target_format="PNG")


def test_space_and_format_shapes_judged():
    with pytest.raises(ImageBatchError):
        convert_batch(**{**BASE, "space_id": ["s1"]})
    with pytest.raises(ImageBatchError) as exc:
        convert_batch(**{**BASE, "target_format": {"token": "SECRET"}})
    assert "SECRET" not in str(exc.value)


def test_images_shape_and_items():
    with pytest.raises(ImageBatchError):
        convert_batch(**{**BASE, "images": "abc"})
    with pytest.raises(ImageBatchError):
        convert_batch(**{**BASE, "images": {"name": "a", "data": PNG}})
    out = convert_batch(**{**BASE, "images": [["x"], None,
                                                {"name": "a", "data": PNG}]})
    assert out["ok"] == 1 and out["failed"] == 2


def test_bounds_and_quality_strict_int():
    for bad in (True, 2.9, [2]):
        with pytest.raises(ImageBatchError):
            convert_batch(**{**BASE, "max_width": bad})
    out = convert_batch(**{**BASE, "target_format": "JPEG",
                           "quality": True})
    assert out["ok"] == 0 and out["failed"] == 1
    out = convert_batch(space_id=123, target_format="webp",
                        images=None, max_width="3", quality=0)
    assert out == {"results": [], "ok": 0, "failed": 0}
    out = convert_batch(**{**BASE, "max_width": 2})
    assert out["results"][0]["width"] == 2


def test_name_and_data_shapes():
    out = convert_batch(**{**BASE, "images": [
        {"name": {"token": "SECRET"}, "data": PNG},
        {"name": "a\nFAKE", "data": PNG},
        {"name": "b", "data": "notbytes"},
        {"name": "c", "data": memoryview(PNG)},
    ]})
    names = [r["name"] for r in out["results"]]
    assert "SECRET" not in str(names)
    assert all("\n" not in n for n in names)
    assert out["ok"] == 3 and out["failed"] == 1


def test_allowed_formats_shapes():
    assert probe_image(PNG, allowed_formats="PNG").format == "PNG"
    with pytest.raises(ValueError) as exc:
        probe_image(PNG, allowed_formats=[{"token": "SECRET"}])
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ValueError):
        probe_image(PNG, allowed_formats=123)
    assert probe_image(PNG, verify="false").format == "PNG"


def test_image_probe_direct_judged():
    with pytest.raises(ValueError):
        ImageProbe(format=["PNG"], media_type=123, extension=None,
                   width="x", height=-1)
    probe = ImageProbe(format="png", media_type="image/png",
                       extension="png", width=4, height=4)
    assert probe.format == "PNG"
