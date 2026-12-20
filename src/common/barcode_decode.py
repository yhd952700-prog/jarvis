"""条码/二维码解码唯一权威（zxing-cpp，后端新增第二批分片 B，2026-12-20）。

QR 生成面已是 segno（BSD-3-Clause，TOTP 设置码）；解码面此前没有
生产实现——拍照识码只能靠 OCR 猜字。本模块单出口委托 zxing-cpp
（Apache-2.0，实测 3.2.2，wheel 1.1MiB）解码图片中的条码/二维码，
结果只回文本与格式，不回坐标/原始字节，不新增第二解码权威
（pyzbar 依赖 zbar LGPL 原生库，登记不装）。

fail-closed 限额（进解码器前检查）：文件大小、Pillow 真解析格式
白名单（复用 image_format.probe_image 唯一权威，不认扩展名）、
像素上限防解压炸弹、结果条数与单条文本长度上限。引擎缺失抛
BarcodeUnavailableError（调用方映射 503 + 安装提示），不编结果。
Space/owner 门在网关层（media_tools），本模块不接触账号。
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any

from src.common.image_format import probe_image

__all__ = [
    "MAX_IMAGE_BYTES",
    "MAX_IMAGE_PIXELS",
    "BarcodeDecodeError",
    "BarcodeResult",
    "BarcodeUnavailableError",
    "barcode_status",
    "decode_barcodes",
]

#: 单张图片上限 10MB：条码照片/截图远小于此，超限直接拒。
MAX_IMAGE_BYTES = 10 * 1024 * 1024
#: 像素上限：压缩图可展开成上亿像素，进解码器前按 probe 实测拦。
MAX_IMAGE_PIXELS = 40_000_000
#: 单图最多回的结果条数与单条文本长度（防条码墙刷屏/超长载荷）。
MAX_RESULTS = 32
MAX_TEXT_CHARS = 4096

_ALLOWED_FORMATS = frozenset({"PNG", "JPEG", "WEBP", "BMP", "GIF"})

_INSTALL_HINT = "条码解码还没装好：先装 zxing-cpp（pip install zxing-cpp）。"


class BarcodeDecodeError(ValueError):
    """图片不合法/超限（调用方映射 400）。"""


class BarcodeUnavailableError(RuntimeError):
    """zxing-cpp 未安装（调用方映射 503 + 安装提示）。"""

    install_hint = _INSTALL_HINT


@dataclass(frozen=True)
class BarcodeResult:
    """一条解码结果：只回文本与格式。"""

    text: str
    format: str


def _load_engine():
    try:
        import zxingcpp
    except ImportError as exc:
        raise BarcodeUnavailableError(_INSTALL_HINT) from exc
    return zxingcpp


def decode_barcodes(data: bytes) -> list[BarcodeResult]:
    """图片字节 -> 条码/二维码结果列表（无码返回空列表，不报错）。"""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise BarcodeDecodeError("图片是空的。")
    if len(data) > MAX_IMAGE_BYTES:
        raise BarcodeDecodeError(
            f"图片太大（{len(data) // (1024 * 1024)}MB），"
            f"单张上限 {MAX_IMAGE_BYTES // (1024 * 1024)}MB。")
    probe = probe_image(bytes(data), allowed_formats=_ALLOWED_FORMATS,
                        verify=True)
    if probe is None:
        raise BarcodeDecodeError(
            "不支持的图片格式或图片已损坏："
            "只接受 PNG / JPEG / WebP / BMP / GIF 真图。")
    if probe.width * probe.height > MAX_IMAGE_PIXELS:
        raise BarcodeDecodeError(
            f"图片像素太多（{probe.width}x{probe.height}），"
            f"上限 {MAX_IMAGE_PIXELS // 1_000_000}MP，请缩小后再解码。")
    zxingcpp = _load_engine()
    from PIL import Image

    try:
        with Image.open(io.BytesIO(bytes(data))) as image:
            image.load()
            found = zxingcpp.read_barcodes(image)
    except BarcodeUnavailableError:
        raise
    except Exception as exc:
        raise BarcodeDecodeError(f"条码解码失败：{exc}") from exc
    results: list[BarcodeResult] = []
    for item in found or []:
        text = str(getattr(item, "text", "") or "")
        if not text:
            continue
        results.append(BarcodeResult(
            text=text[:MAX_TEXT_CHARS],
            format=str(getattr(item, "format", "") or "未知格式"),
        ))
        if len(results) >= MAX_RESULTS:
            break
    return results


def barcode_status() -> dict[str, Any]:
    """计数-only 状态档：解码引擎是否可用（前端设置 ops 行呈现）。"""
    try:
        import importlib.metadata as metadata

        version = metadata.version("zxing-cpp")
        enabled = True
    except Exception:
        version = ""
        enabled = False
    return {
        "engine": "zxing-cpp",
        "enabled": enabled,
        "version": version or None,
        "max_image_mb": MAX_IMAGE_BYTES // (1024 * 1024),
    }
