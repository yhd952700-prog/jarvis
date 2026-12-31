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
判定唯一权威是 TS 核心 ``media.image_format``
（sidecar/src/image-format-judgement.ts，双引擎 288 批 A）：
未知格式拒绝、数据形状拒绝、Pillow 失败 fail-closed、
格式/尺寸/成员门与 media/extension/int 选取全归 TS；
本模块只按旧序探针并提取 typed facts，图片字节、
格式名原文与异常原文不进 IPC、本地回填。探针执行
（Pillow 真解析）留 Python。核心不可用抛错
fail-closed，绝不编造判定。

"""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass
from typing import Any, Collection, Optional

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

    def __post_init__(self) -> None:
        from src.common.vision_value import (label_or_empty,
                                             strict_int_or_none)
        fmt = label_or_empty(self.format, 32).upper()
        width = strict_int_or_none(self.width)
        height = strict_int_or_none(self.height)
        if not fmt or width is None or height is None \
                or width <= 0 or height <= 0:
            raise ValueError("图片探针形状非法")
        for field in ("media_type", "extension"):
            value = getattr(self, field)
            if value is not None and not isinstance(value, str):
                raise ValueError("图片探针形状非法")
            object.__setattr__(
                self, field,
                label_or_empty(value, 64) or None
                if value is not None else None)
        object.__setattr__(self, "format", fmt)
        object.__setattr__(self, "width", width)
        object.__setattr__(self, "height", height)


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.image_format_judgement import judge

    return judge(method, "global_legacy", params)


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
    unknown_sorted: Any = None
    allowed_exc: Any = None
    allowed_facts: dict[str, Any] = {
        "allowed_present": allowed_formats is not None,
        "allowed_outcome": "not_present",
        "unknown_truthy": None,
    }
    if allowed_formats is not None:
        try:
            from src.common.vision_value import allowed_formats_judged
            allowed, unknown_sorted = allowed_formats_judged(
                allowed_formats, FORMAT_MEDIA_TYPES.keys())
            allowed_facts["unknown_truthy"] = bool(unknown_sorted)
            if not allowed_facts["unknown_truthy"]:
                unknown_sorted = None
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            allowed_facts["allowed_outcome"] = "error"
            allowed_facts["unknown_truthy"] = None
            allowed_exc = exc
        else:
            allowed_facts["allowed_outcome"] = "value"
    verdict = _judge("allowed", allowed_facts)
    if verdict.get("pick") == "raise_probe":
        raise allowed_exc
    if verdict.get("pick") == "raise_unknown":
        raise ValueError(f"未知图片格式名: {unknown_sorted}")
    if verdict.get("pick") != "proceed":
        raise RuntimeError("图片格式判定核心返回无效结果")

    data_exc: Any = None
    raw: Any = None
    data_facts: dict[str, Any] = {
        "data_byteslike": isinstance(
            data, (bytes, bytearray, memoryview)),
        "data_truthy": None,
        "raw_outcome": "not_converted",
    }
    if data_facts["data_byteslike"]:
        try:
            data_facts["data_truthy"] = bool(data)
            if data_facts["data_truthy"]:
                raw = bytes(data)  # type: ignore[arg-type]
                data_facts["raw_outcome"] = "value"
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            data_facts["raw_outcome"] = "error"
            data_exc = exc
    verdict = _judge("data", data_facts)
    if verdict.get("pick") == "return_none":
        return None
    if verdict.get("pick") == "raise_probe":
        raise data_exc
    if verdict.get("pick") != "proceed":
        raise RuntimeError("图片格式判定核心返回无效结果")

    fmt: Any = None
    width: Any = None
    height: Any = None
    probe_exc: Any = None
    probe_facts: dict[str, Any] = {
        "probe_outcome": "error",
        "fmt_truthy": None,
        "width_nonpos": None,
        "height_nonpos": None,
        "allowed_present": allowed is not None,
        "fmt_member": None,
    }
    try:
        from PIL import Image

        with warnings.catch_warnings():
            # 解压炸弹警告按错误处理：超阈值尺寸不报格式/尺寸。
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                fmt = image.format
                width, height = image.size
            if verify is True:
                with Image.open(io.BytesIO(raw)) as image:
                    image.verify()
    except Exception:  # noqa: BLE001 - 坏图/缺依赖一律 fail-closed
        probe_facts["probe_outcome"] = "error"
    else:
        probe_facts["probe_outcome"] = "value"
        try:
            probe_facts["fmt_truthy"] = bool(fmt)
            if probe_facts["fmt_truthy"]:
                probe_facts["width_nonpos"] = bool(width <= 0)
                if not probe_facts["width_nonpos"]:
                    probe_facts["height_nonpos"] = bool(height <= 0)
                    if not probe_facts["height_nonpos"] \
                            and allowed is not None:
                        probe_facts["fmt_member"] = bool(fmt in allowed)
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            probe_facts["probe_outcome"] = "post_error"
            probe_exc = exc
    verdict = _judge("probe", probe_facts)
    if verdict.get("pick") == "return_none":
        return None
    if verdict.get("pick") == "raise_probe":
        raise probe_exc
    if verdict.get("pick") != "proceed":
        raise RuntimeError("图片格式判定核心返回无效结果")

    media_type: Any = None
    extension: Any = None
    int_width: Any = None
    int_height: Any = None
    build_exc: Any = None
    build_facts: dict[str, Any] = {
        "build_outcome": "value",
        "media_present": None,
        "extension_present": None,
    }
    try:
        media_type = FORMAT_MEDIA_TYPES.get(fmt)
        extension = FORMAT_EXTENSIONS.get(fmt)
        int_width = int(width)
        int_height = int(height)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        build_facts["build_outcome"] = "error"
        build_exc = exc
    else:
        build_facts["media_present"] = media_type is not None
        build_facts["extension_present"] = extension is not None
    verdict = _judge("build", build_facts)
    if verdict.get("pick") == "raise_probe":
        raise build_exc
    if verdict.get("pick") != "build":
        raise RuntimeError("图片格式判定核心返回无效结果")
    return ImageProbe(
        format=fmt,
        media_type=(
            media_type if verdict.get("media") == "value" else None),
        extension=(
            extension if verdict.get("extension") == "value" else None),
        width=int_width,
        height=int_height,
    )


__all__ = ["FORMAT_EXTENSIONS", "FORMAT_MEDIA_TYPES", "ImageProbe", "probe_image"]
