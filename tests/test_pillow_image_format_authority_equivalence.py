"""Pillow 图片格式识别唯一权威等价/负测（全球扩展第二十四批分片 B）。

旧面三处手写魔数嗅探：workbench 头像校验、desktop_control 画面帧
媒体类型、input_sanitizer 上传 MIME 检测图片段。探针实测旧面缺陷：
伪造文件头（PNG/JPEG/GIF/WebP/BMP 魔数 + 零填充）全被当真图放行，
头像可存不可显示的假图、桌面帧可把假字节当画面、上传检测把假图
报成 image/*。Pillow 已直接声明（Pillow>=13.0.0）、锁 13.0.0、
used:yes（media 渲染/托盘 ICO/知识库图片尺寸权威）。本批扩面为
图片格式识别唯一权威（src/common/image_format.py 单出口），删三处
魔数表，knowledge 图片尺寸的 Pillow 打开逻辑一并收进同一出口；
真图契约不变，伪造/截断/炸弹头一律 fail-closed。
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image

from src.ai.desktop_control.service import _image_media_type
from src.common.image_format import probe_image
from src.security.input_sanitizer import FileUploadSecurity
from src.workbench.store import avatar_media_type, validate_avatar_bytes

REPO_ROOT = Path(__file__).resolve().parents[1]


def _image_bytes(fmt: str, size=(3, 2), **kwargs) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (10, 20, 30)).save(buffer, fmt, **kwargs)
    return buffer.getvalue()


FAKE_HEADERS = [
    b"\x89PNG\r\n\x1a\n" + b"0" * 8,
    b"\xff\xd8\xff\xe0" + b"0" * 8,
    b"GIF87a" + b"0" * 8,
    b"GIF89a" + b"0" * 8,
    b"RIFF\x04\x00\x00\x00WEBP" + b"0" * 4,
    b"BM" + b"0" * 20,
]


def test_pillow_is_sole_image_format_authority() -> None:
    common = (REPO_ROOT / "src/common/image_format.py").read_text(encoding="utf-8")
    assert "from PIL import Image" in common
    for rel in (
        "src/workbench/store.py",
        "src/ai/desktop_control/service.py",
        "src/security/input_sanitizer.py",
        "src/ai/knowledge/text.py",
    ):
        source = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "probe_image" in source, rel
        # 手写魔数标记必须删净，不留第二实现。
        for marker in ("GIF87a", "GIF89a", "\\x89PNG", "\\xff\\xd8"):
            assert marker not in source, (rel, marker)


@pytest.mark.parametrize(
    "fmt,media,ext",
    [
        ("PNG", "image/png", "png"),
        ("JPEG", "image/jpeg", "jpg"),
        ("GIF", "image/gif", "gif"),
        ("BMP", "image/bmp", "bmp"),
        ("WEBP", "image/webp", "webp"),
    ],
)
def test_probe_real_images(fmt, media, ext) -> None:
    probe = probe_image(_image_bytes(fmt))
    assert probe is not None
    assert probe.format == fmt
    assert probe.media_type == media
    assert probe.extension == ext
    assert (probe.width, probe.height) == (3, 2)


def test_probe_animated_and_cmyk() -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (2, 2)).save(
        buffer, "GIF", save_all=True,
        append_images=[Image.new("RGB", (2, 2), (0, 255, 0))],
    )
    assert probe_image(buffer.getvalue(), verify=True).format == "GIF"
    buffer = io.BytesIO()
    Image.new("CMYK", (2, 2)).save(buffer, "JPEG")
    assert probe_image(buffer.getvalue(), verify=True).format == "JPEG"


@pytest.mark.parametrize("data", FAKE_HEADERS)
def test_probe_forged_headers_fail_closed(data: bytes) -> None:
    assert probe_image(data) is None
    assert probe_image(data, verify=True) is None


@pytest.mark.parametrize(
    "data", [b"", b"not an image", None, "PNG", 123, b"RIFF\x04\x00\x00\x00WAVE"]
)
def test_probe_garbage_fails_closed(data) -> None:
    assert probe_image(data) is None


def test_probe_allowed_formats_whitelist() -> None:
    png = _image_bytes("PNG")
    assert probe_image(png, allowed_formats={"PNG"}) is not None
    assert probe_image(png, allowed_formats={"JPEG"}) is None
    with pytest.raises(ValueError):
        probe_image(png, allowed_formats={"NOPE"})


@pytest.mark.parametrize(
    "fmt,ext", [("PNG", "png"), ("JPEG", "jpg"), ("GIF", "gif"), ("WEBP", "webp")]
)
def test_avatar_real_formats(fmt, ext) -> None:
    assert validate_avatar_bytes(_image_bytes(fmt)) == ext
    assert avatar_media_type(ext).startswith("image/")


@pytest.mark.parametrize("data", FAKE_HEADERS)
def test_avatar_forged_headers_rejected(data: bytes) -> None:
    with pytest.raises(ValueError):
        validate_avatar_bytes(data)


def test_avatar_bmp_not_allowed() -> None:
    with pytest.raises(ValueError):
        validate_avatar_bytes(_image_bytes("BMP"))
    assert avatar_media_type("bmp") == "application/octet-stream"


@pytest.mark.parametrize(
    "fmt,media",
    [
        ("PNG", "image/png"), ("JPEG", "image/jpeg"), ("GIF", "image/gif"),
        ("BMP", "image/bmp"), ("WEBP", "image/webp"),
    ],
)
def test_desktop_frame_media_type(fmt, media) -> None:
    assert _image_media_type(_image_bytes(fmt)) == media


@pytest.mark.parametrize("data", FAKE_HEADERS)
def test_desktop_frame_forged_headers_rejected(data: bytes) -> None:
    assert _image_media_type(data) is None


def test_upload_detect_real_and_forged() -> None:
    guard = FileUploadSecurity()
    assert guard._detect_mime_type(_image_bytes("PNG"), ".png") == "image/png"
    assert guard._detect_mime_type(_image_bytes("JPEG"), ".jpg") == "image/jpeg"
    # 伪造 PNG 头不再报 image/png（扩展名回落也不给图片类型）。
    assert guard._detect_mime_type(FAKE_HEADERS[0], ".png") is None
    # 非图片段契约不变。
    assert guard._detect_mime_type(b"%PDF-1.7", ".pdf") == "application/pdf"
    assert guard._detect_mime_type(b"PK\x03\x04rest", ".zip") == "application/zip"
    assert guard._detect_mime_type(b"hello", ".txt") == "text/plain"


def test_upload_check_forged_png_warns() -> None:
    result = FileUploadSecurity().check_upload("a.png", FAKE_HEADERS[0])
    assert result.mime_type is None
    assert any("PNG" in warning for warning in result.warnings)
    ok = FileUploadSecurity().check_upload("a.png", _image_bytes("PNG"))
    assert ok.mime_type == "image/png"
    assert ok.warnings == []
