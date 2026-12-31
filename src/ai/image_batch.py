"""批量修图薄切片一期（创作组候选审计 2026-12-21）。

复用树内 Pillow 13.0.0（MIT-CMU/HPND，oss-registry 已登记为图片
唯一权威）做批量尺寸/格式转换，不引入第二图片引擎。逐项
fail-closed：坏图只记该项 error，不拖垮整批；像素上限防解压炸弹；
不放大（只缩小到上限内）。字节进字节出，不碰文件系统路径，
落盘与 Space 文件归属由调用面负责。

成熟开源裁定：Pillow A 保留唯一权威；ImageMagick（Apache 式许可）
F 参考、libvips（LGPL-2.1+）/sharp（Apache-2.0，Node）H 暂缓——
高吞吐批量实测成瓶颈才触发评估；Thumbor（MIT）G 第二服务拒绝。

判定唯一权威是 TS 核心 ``media.image_batch``
（sidecar/src/image-batch-judgement.ts，双引擎 229 批 A）：
space/格式/批量/尺寸上限门、逐项像素上限、缩略与 JPEG 模式
转换计划、质量钳制、错误截断与 ok/failed 计数全归 TS；本模块
只按旧序探针并提取 typed facts（真值/等值布尔、计数、尺寸/
上限/质量十进制文本、公开格式索引），图片字节、文件名、
Space 原文（信封除外）、目标格式原文与异常原文不进 IPC、
本地回填。Pillow 解码/编码留 Python 探针/执行。信封为调用方
真 Space；空白 Space 主张走 global_legacy 信封由 TS 裁定旧
拒绝。核心不可用抛错 fail-closed，绝不编造判定。冷路径
（无生产调用方）。
"""
from __future__ import annotations

import io
from typing import Any, Dict, List, Optional

# Public format table; only the index crosses IPC.
_FORMATS = ("PNG", "JPEG", "WEBP", "GIF", "BMP")
_MAX_PIXELS = 40_000_000
_MAX_BATCH = 100


class ImageBatchError(ValueError):
    """批量修图输入非法（fail-closed）。"""


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.image_batch_judgement import judge

    return judge("image_batch", envelope, params)


def convert_batch(*, space_id: str, images: List[Dict[str, Any]],
                  target_format: str,
                  max_width: Optional[int] = None,
                  max_height: Optional[int] = None,
                  quality: int = 85) -> Dict[str, Any]:
    from src.dual_engine.image_batch_judgement import GLOBAL_SPACE

    # Preflight probes staged in legacy order, stopping
    # where the old gates would have raised; the TS core
    # decides the refusal itself.
    from src.common.vision_value import (filename_or_default,
                                         label_or_empty,
                                         space_id_or_empty,
                                         bound_int_or_none, strict_int_or_none)
    space_text = space_id_or_empty(space_id)
    space_blank = not bool(space_text)
    envelope = space_text or GLOBAL_SPACE
    format_is_jpg: bool | None = None
    format_index: int | None = None
    batch_count: int | None = None
    width_present: bool | None = None
    width_le_zero: bool | None = None
    height_present: bool | None = None
    height_le_zero: bool | None = None
    items: list[Any] = []
    if not space_blank:
        fmt = label_or_empty(target_format, 32).upper()
        format_is_jpg = fmt == "JPG"
        format_index = _FORMATS.index(fmt) if fmt in _FORMATS else -1
        if format_is_jpg or format_index >= 0:
            if images is None:
                items = []
            elif not isinstance(images, (list, tuple)):
                raise ImageBatchError("images 须为列表")
            else:
                items = list(images)
            batch_count = len(items)
            if batch_count <= _MAX_BATCH:
                width_present = max_width is not None
                if width_present:
                    width_value = bound_int_or_none(max_width)
                    width_le_zero = width_value is None or width_value <= 0
                if not width_le_zero:
                    height_present = max_height is not None
                    if height_present:
                        height_value = bound_int_or_none(max_height)
                        height_le_zero = (height_value is None
                                          or height_value <= 0)
    verdict = _judge(envelope, {
        "phase": "preflight", "space_blank": space_blank,
        "format_is_jpg": format_is_jpg,
        "format_index": format_index,
        "batch_count": batch_count,
        "width_present": width_present,
        "width_le_zero": width_le_zero,
        "height_present": height_present,
        "height_le_zero": height_le_zero})
    action = verdict.get("action")
    if action == "refuse_space":
        raise ImageBatchError("必须带 space_id（Space 隔离，fail-closed）")
    if action == "refuse_format":
        raise ImageBatchError(
            f"不支持的目标格式：{label_or_empty(target_format, 32)}")
    if action == "refuse_batch":
        raise ImageBatchError(f"单批上限 {_MAX_BATCH} 张")
    if action == "refuse_bound":
        raise ImageBatchError("尺寸上限必须为正")
    fmt = _FORMATS[verdict["format_index"]]
    quality_applies = bool(verdict["quality_applies"])

    from PIL import Image

    staged: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            staged.append({"name": "image", "ok": False,
                           "error": "ImageBatchError: 条目须为对象",
                           "result": None})
            continue
        name = filename_or_default(item.get("name"), "image")
        row: dict[str, Any] = {"name": name, "ok": False,
                               "error": None, "result": None}
        staged.append(row)
        # Stage 1 probes (legacy order): data, decode,
        # dimensions, copy, bound/mode facts. A probe
        # failure is this item's error, never the batch's.
        try:
            raw_data = item.get("data")
            if not isinstance(raw_data, (bytes, bytearray, memoryview)):
                raise ImageBatchError("图片数据须为字节")
            data = bytes(raw_data)
            with Image.open(io.BytesIO(data)) as im:
                # 像素上限必须在解码前判：load() 先把整图展开，
                # 小文件声明巨尺寸时上限检查排在分配之后等于没上限
                # （screen_privacy/providers 同口径）。
                width, height = im.width, im.height
                pixel_over = width * height > _MAX_PIXELS
                if not pixel_over:
                    im.load()
                img = None if pixel_over else im.copy()
            if pixel_over:
                facts = {"phase": "item",
                         "width_text": str(int(width)),
                         "height_text": str(int(height)),
                         "format_index": verdict["format_index"],
                         "any_bound": False,
                         "thumb_width_text": None,
                         "thumb_height_text": None,
                         "mode_is_rgb": False, "mode_is_l": False}
            else:
                any_bound = True
                if not max_width:
                    if not max_height:
                        any_bound = False
                thumb_width = thumb_height = None
                if any_bound:
                    thumb_width = bound_int_or_none(max_width) or img.width
                    thumb_height = bound_int_or_none(max_height) or img.height
                facts = {"phase": "item",
                         "width_text": str(int(width)),
                         "height_text": str(int(height)),
                         "format_index": verdict["format_index"],
                         "any_bound": any_bound,
                         "thumb_width_text": (
                             str(thumb_width)
                             if thumb_width is not None else None),
                         "thumb_height_text": (
                             str(thumb_height)
                             if thumb_height is not None else None),
                         "mode_is_rgb": img.mode == "RGB",
                         "mode_is_l": img.mode == "L"}
        except Exception as exc:  # 逐项 fail-closed，不拖垮整批
            row["error"] = label_or_empty(
                f"{type(exc).__name__}: {exc}", 300)
            continue
        plan = _judge(envelope, facts)
        if plan.get("action") == "refuse_pixels":
            exc = ImageBatchError("图片像素超上限，拒绝处理")
            row["error"] = label_or_empty(
                f"{type(exc).__name__}: {exc}", 300)
            continue
        # Stage 2 execution per TS plan, then the quality
        # probe at its legacy point (after convert).
        try:
            if plan.get("thumbnail") is not None:
                img.thumbnail(
                    (int(plan["thumbnail"][0]),
                     int(plan["thumbnail"][1])),
                    Image.LANCZOS)
            if plan.get("convert"):
                img = img.convert("RGB")
        except Exception as exc:  # 逐项 fail-closed，不拖垮整批
            row["error"] = label_or_empty(
                f"{type(exc).__name__}: {exc}", 300)
            continue
        save_kw: dict[str, Any] = {}
        if quality_applies:
            quality_value = strict_int_or_none(quality)
            if quality_value is None:
                row["error"] = "ImageBatchError: quality 须为整数"
                continue
            save_kw["quality"] = _judge(envelope, {
                "phase": "quality",
                "quality_text": str(quality_value)})["quality"]
        try:
            buf = io.BytesIO()
            img.save(buf, format=fmt, **save_kw)
            row["result"] = {"name": name, "format": fmt,
                             "width": img.width,
                             "height": img.height,
                             "data": buf.getvalue(), "error": None}
            row["ok"] = True
        except Exception as exc:  # 逐项 fail-closed，不拖垮整批
            row["error"] = label_or_empty(
                f"{type(exc).__name__}: {exc}", 300)
    final = _judge(envelope, {
        "phase": "final",
        "rows": [{"ok": row["ok"],
                  "error_length": len(row["error"] or "")}
                 for row in staged]})
    results: list[dict[str, Any]] = []
    for row, keep in zip(staged, final["error_keep"], strict=True):
        if row["ok"]:
            results.append(row["result"])
        else:
            results.append({"name": row["name"], "format": None,
                            "width": None, "height": None,
                            "data": None,
                            "error": (row["error"] or "")[:keep]})
    return {"results": results, "ok": final["ok"],
            "failed": final["failed"]}
