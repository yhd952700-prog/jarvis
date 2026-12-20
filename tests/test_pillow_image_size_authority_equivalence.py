"""Pillow 图片尺寸唯一权威等价/负测（全球扩展第十七批分片 B）。

旧面：src/ai/knowledge/text.py 手写 PNG/GIF/BMP/WebP/JPEG 文件头解析
（注释明示「只读文件头，不依赖 Pillow」）。探针实测旧面缺陷：

* VP8L 无损 WebP 漏检，合法图片尺寸报 (None, None)；
* 截断/伪造文件头照单全收：24 字节 PNG 头编造尺寸、全零 IHDR 报
  (0, 0)，把不存在的尺寸写进企业知识库元数据；
* 超大尺寸头（100000x100000）不设防，尺寸原样入账。

Pillow 已直接声明（Pillow>=13.0.0）、锁 13.0.0、used:yes（media 渲染/
验盘与托盘 ICO 编码权威）。本批扩面为图片尺寸唯一权威，删手写解析；
合法图片尺寸契约不变，坏图一律 (None, None) fail-closed，调用方省略
尺寸行、元数据 width/height 为 None，绝不编造。
"""

from __future__ import annotations

import io
import struct
import zlib
from pathlib import Path

import pytest
from PIL import Image

from src.ai.knowledge.text import _image_size, extract_content

REPO_ROOT = Path(__file__).resolve().parents[1]


def _image_bytes(fmt: str, size=(37, 23), **kwargs) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (10, 20, 30)).save(buffer, fmt, **kwargs)
    return buffer.getvalue()


def test_pillow_is_sole_image_size_authority() -> None:
    source = (REPO_ROOT / "src/ai/knowledge/text.py").read_text(encoding="utf-8")
    # 第二十四批 B：Pillow 打开逻辑收进 common/image_format 单出口，
    # knowledge 只委托 probe_image，不再自开 Pillow。
    assert "probe_image" in source
    common = (REPO_ROOT / "src/common/image_format.py").read_text(encoding="utf-8")
    assert "from PIL import Image" in common
    # 手写文件头解析的签名/偏移标记必须删净，不留第二实现。
    for marker in ("GIF87a", "VP8X", "VP8 ", "int.from_bytes"):
        assert marker not in source, marker


@pytest.mark.parametrize(
    "fmt,kwargs",
    [
        ("PNG", {}),
        ("JPEG", {}),
        ("GIF", {}),
        ("BMP", {}),
        ("WEBP", {}),
        # VP8L 无损 WebP：旧手写面漏检，本批治愈。
        ("WEBP", {"lossless": True}),
    ],
)
def test_valid_image_sizes(fmt: str, kwargs: dict) -> None:
    assert _image_size(_image_bytes(fmt, **kwargs)) == (37, 23)


@pytest.mark.parametrize("size", [(1, 1), (640, 480), (3, 1024)])
def test_valid_png_odd_sizes(size) -> None:
    assert _image_size(_image_bytes("PNG", size=size)) == size


def test_truncated_png_header_fails_closed() -> None:
    png = _image_bytes("PNG")
    # 旧面仅凭 24 字节头就编造 (37, 23)；截断文件不得报尺寸。
    assert _image_size(png[:24]) == (None, None)
    assert _image_size(png[:40]) == (None, None)


def test_forged_zero_png_header_fails_closed() -> None:
    forged = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
    assert _image_size(forged) == (None, None)


def test_decompression_bomb_header_fails_closed() -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = struct.pack(">I", len(data)) + kind + data
        return body + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 100000, 100000, 8, 2, 0, 0, 0)
    bomb = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")
    assert _image_size(bomb) == (None, None)


@pytest.mark.parametrize(
    "data",
    [b"", b"not an image at all", b"\xff\xd8\xff", b"GIF89a", b"BM" + b"\x00" * 10],
)
def test_garbage_fails_closed(data: bytes) -> None:
    assert _image_size(data) == (None, None)


def test_extract_content_image_metadata_contract(tmp_path: Path) -> None:
    path = tmp_path / "org-chart.webp"
    path.write_bytes(_image_bytes("WEBP", size=(640, 480), lossless=True))
    result = extract_content(path, "org-chart.webp", description="组织架构")
    assert result.file_type == "webp"
    assert result.text_source == "image_metadata"
    assert "尺寸：640×480" in result.text
    assert result.metadata == {"width": 640, "height": 480, "ocr": False}


def test_extract_content_corrupt_image_omits_size(tmp_path: Path) -> None:
    path = tmp_path / "broken.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)
    result = extract_content(path, "broken.png")
    assert "尺寸：" not in result.text
    assert result.metadata == {"width": None, "height": None, "ocr": False}
