"""图片格式识别唯一权威（全球扩展第二十四批分片 B）。

此前同一判断散在三处手写魔数嗅探：workbench 头像校验、desktop_control
画面帧媒体类型、input_sanitizer 上传 MIME 检测图片段；knowledge 图片
尺寸另有一份 Pillow 打开逻辑。魔数只认文件头前几字节，伪造头
（魔数 + 零填充）全被当真图放行。本模块是唯一实现：Pillow
（MIT-CMU，锁 13.0.0、pyproject 直接声明）真解析文件结构，
调用方只留各自契约（允许格式集、错误文案、回落口径）。

fail-closed 口径：空/非字节/不可识别/截断/伪造/解压炸弹尺寸/
Pillow 缺失一律返回 None，绝不凭魔数或扩展名编造格式；
``allowed_formats`` 含未知格式名是编程错误，抛 ValueError。
``verify=True`` 时另开一份做 Pillow 完整性校验（头像上传面用；
画面帧等高频面只做结构解析，不解码像素）。
"""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass
from typing import Collection, Optional

#: Pillow 格式名 -> 媒体类型（本项目图片面的封闭集）。
FORMAT_MEDIA_TYPES = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "GIF": "image/gif",
    "BMP": "image/bmp",
    "WEBP": "image/webp",
}

#: Pillow 格式名 -> 落盘扩展名（JPEG 沿用头像面既有 ``jpg``）。
FORMAT_EXTENSIONS = {
    "PNG": "png",
    "JPEG": "jpg",
    "GIF": "gif",
    "BMP": "bmp",
    "WEBP": "webp",
}


@dataclass(frozen=True)
class ImageProbe:
    """一次图片识别结果：格式、媒体类型、扩展名与像素尺寸。"""

    format: str
    media_type: Optional[str]
    extension: Optional[str]
    width: int
    height: int


def probe_image(
    data: object,
    *,
    allowed_formats: Optional[Collection[str]] = None,
    verify: bool = False,
) -> Optional[ImageProbe]:
    """识别图片字节；不合规返回 None（见模块 docstring 的 fail-closed 口径）。

    ``allowed_formats`` 为 Pillow 格式名集合（如 ``{"PNG", "JPEG"}``），
    None 表示不限制格式（knowledge 尺寸面）；集合外的真图同样返回 None。
    """
    allowed: Optional[frozenset] = None
    if allowed_formats is not None:
        allowed = frozenset(str(name).upper() for name in allowed_formats)
        unknown = allowed - FORMAT_MEDIA_TYPES.keys()
        if unknown:
            raise ValueError(f"未知图片格式名: {sorted(unknown)}")
    if not isinstance(data, (bytes, bytearray, memoryview)) or not data:
        return None
    raw = bytes(data)
    try:
        from PIL import Image

        with warnings.catch_warnings():
            # 解压炸弹警告按错误处理：超阈值尺寸不报格式/尺寸。
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                fmt = image.format
                width, height = image.size
            if verify:
                with Image.open(io.BytesIO(raw)) as image:
                    image.verify()
    except Exception:  # noqa: BLE001 - 坏图/缺依赖一律 fail-closed
        return None
    if not fmt or width <= 0 or height <= 0:
        return None
    if allowed is not None and fmt not in allowed:
        return None
    return ImageProbe(
        format=fmt,
        media_type=FORMAT_MEDIA_TYPES.get(fmt),
        extension=FORMAT_EXTENSIONS.get(fmt),
        width=int(width),
        height=int(height),
    )


__all__ = ["FORMAT_EXTENSIONS", "FORMAT_MEDIA_TYPES", "ImageProbe", "probe_image"]
