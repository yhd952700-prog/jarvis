"""V3 多模态 B 分片差分测试：视觉/屏幕/OCR 唯一权威。

旧行为（基线 eaabf18d 实测）：
- ocr._check_image 只看后缀，垃圾字节命名 .png 放行；
- Windows 截图返回 BMPRAW32 假格式，probe_image 判 None，
  真机画面永远渲染不出。
新行为：OCR 校验归 probe_image（Pillow 真解析）；GDI BGRA 经
Pillow 编真 PNG。RapidOCR 本体不在测试环境，用假引擎模块验
接线（单例、EXIF 摆正、结果形状），不编造识别质量。
"""

from __future__ import annotations

import io
import sys
import types

import pytest
from PIL import Image

from src import ocr
from src.common.image_format import probe_image
from src.computer.backends.windows import _bgra_to_png


def _img(fmt: str, size=(8, 6), color=(200, 30, 30)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format=fmt)
    return buf.getvalue()


# ---- OCR 校验：内容为权威，后缀不作数 ----

def test_garbage_named_png_rejected():
    with pytest.raises(ValueError, match="不支持的图片格式"):
        ocr._check_image(b"not an image at all", "x.png")


def test_forged_png_header_rejected():
    with pytest.raises(ValueError):
        ocr._check_image(b"\x89PNG\r\n\x1a\n" + bytes(64), "x.png")


def test_real_formats_accepted_regardless_of_name():
    for fmt in ("PNG", "JPEG", "WEBP", "BMP"):
        ocr._check_image(_img(fmt), "whatever.bin")  # 不抛即过


def test_real_gif_rejected():
    with pytest.raises(ValueError):
        ocr._check_image(_img("GIF"), "a.gif")


def test_pixel_bomb_gate(monkeypatch):
    monkeypatch.setattr(ocr, "MAX_IMAGE_PIXELS", 10)
    with pytest.raises(ValueError, match="像素太多"):
        ocr._check_image(_img("PNG", size=(8, 6)), "a.png")


def test_truncated_png_rejected():
    data = _img("PNG", size=(64, 64))
    with pytest.raises(ValueError):
        ocr._check_image(data[: len(data) // 2], "a.png")


# ---- 假引擎：单例 + EXIF 摆正 + 结果形状 ----

@pytest.fixture()
def fake_engine(monkeypatch):
    calls = {"constructed": 0, "shapes": []}

    class FakeRapidOCR:
        def __init__(self):
            calls["constructed"] += 1

        def __call__(self, array):
            calls["shapes"].append(array.shape)
            return ([[None, " 你好 ", 0.98], [None, "", 0.1]], 0.01)

    module = types.ModuleType("rapidocr_onnxruntime")
    module.RapidOCR = FakeRapidOCR
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", module)
    monkeypatch.setattr(ocr, "_engine", None)
    return calls


def test_engine_singleton_and_result_shape(fake_engine):
    first = ocr.ocr_image_bytes(_img("PNG"), "a.png")
    second = ocr.ocr_image_bytes(_img("JPEG"), "b.jpg")
    assert fake_engine["constructed"] == 1  # 旧版每张图重载三模型
    assert first.text == "你好" and first.needs_review is True
    assert first.lines[0].confidence == pytest.approx(0.98)
    assert second.engine == "rapidocr"


def test_exif_orientation_applied_before_engine(fake_engine):
    # 8x6 横图 + EXIF Orientation=6（顺时针 90 度）：摆正后应为 6x8，
    # 引擎收到的数组 shape (高, 宽, 3) = (8, 6, 3)。
    image = Image.new("RGB", (8, 6), (10, 20, 30))
    exif = Image.Exif()
    exif[274] = 6
    buf = io.BytesIO()
    image.save(buf, format="JPEG", exif=exif)
    ocr.ocr_image_bytes(buf.getvalue(), "photo.jpg")
    assert fake_engine["shapes"][-1] == (8, 6, 3)


# ---- Windows 截图：BGRA -> 真 PNG ----

def test_bgra_to_png_is_real_png_with_right_colors():
    # 2x1：像素1 BGRA=(0,0,255,0) 纯红 alpha=0；像素2 (255,0,0,255) 纯蓝
    raw = bytes([0, 0, 255, 0, 255, 0, 0, 255])
    png = _bgra_to_png(raw, 2, 1)
    probe = probe_image(png, allowed_formats={"PNG"}, verify=True)
    assert probe is not None and (probe.width, probe.height) == (2, 1)
    with Image.open(io.BytesIO(png)) as image:
        assert image.convert("RGB").getpixel((0, 0)) == (255, 0, 0)
        assert image.convert("RGB").getpixel((1, 0)) == (0, 0, 255)


def test_bgra_to_png_fail_closed_on_mismatch():
    with pytest.raises(ValueError):
        _bgra_to_png(bytes(10), 2, 1)
    with pytest.raises(ValueError):
        _bgra_to_png(b"", 0, 0)


def test_no_bmpraw_fake_format_left():
    import pathlib

    source = pathlib.Path("src/computer/backends/windows.py").read_text(
        encoding="utf-8"
    )
    assert "BMPRAW32:" not in source.replace("``BMPRAW32:``", "")
    ocr_source = pathlib.Path("src/ocr/__init__.py").read_text(encoding="utf-8")
    assert "probe_image" in ocr_source and "IMAGE_SUFFIXES" not in ocr_source
