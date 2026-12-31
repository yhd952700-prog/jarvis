"""条码/二维码解码单出口（判定归 TS 唯一权威，170A）。

判定束（输入类型/空门、10MB 大小门、真格式白名单探针门、
40MP 像素门、引擎缺失分档、解码失败包装、结果空文本跳过/
4096 字截断/未知格式回落/32 条上限、状态形状）真移植
``sidecar/src/barcode-judgement.ts``（IPC ``barcode.decode``，
global_legacy 信封），Python 旧判定已删。本模块只做薄适配：
按旧求值序提取 typed facts（类型/长度、probe 有无与比较
结果、引擎/解码 outcome、结果文本/格式真值、版本有无）送
TS 裁定，图片字节与解码文本/格式不进 IPC、本地回填，探针
异常按 TS 选定的来源本地重抛；核心不可用 fail-closed，
绝不本地编造判定或结果。zxing-cpp 解码、Pillow 解析、
image_format 格式探针、importlib 版本探针留 Python 数据面
（成熟库权威不变，zxing-cpp Apache-2.0 单出口，不新增第二
解码权威）。Space/owner 门在网关层，本模块不接触账号。

产品契约不变：无码返回空列表不报错；空/超限/假图/像素
超限一律 :class:`BarcodeDecodeError`（400）；引擎缺失
:class:`BarcodeUnavailableError`（503 + 安装提示）。
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any

from src.common.image_format import probe_image
from src.dual_engine import barcode_judgement as _contract

__all__ = [
    "MAX_IMAGE_BYTES",
    "MAX_IMAGE_PIXELS",
    "BarcodeDecodeError",
    "BarcodeResult",
    "BarcodeUnavailableError",
    "barcode_status",
    "decode_barcodes",
]

# 公开上限名保留给既有调用方/测试；判定上限的唯一权威在
# TS 核心，本模块不以这些值做任何判定（像素比较探针除外，
# 与旧求值序同为 typed fact 探针，裁定在 TS）。
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_RESULTS = 32
MAX_TEXT_CHARS = 4096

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


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


def _err(exc):
    return type(exc).__name__ if exc is not None else None


def _load_engine():
    zxingcpp = None
    import_exc = None
    try:
        import zxingcpp as _zxingcpp

        zxingcpp = _zxingcpp
    except BaseException as exc:  # probe outcome; TS selects re-raise
        import_exc = exc
    verdict = _judge("load_outcome", {
        "import_error": _err(import_exc),
        "is_import_error": isinstance(import_exc, ImportError),
    })
    if verdict["action"] == "raise":
        raise import_exc
    if verdict["action"] == "raise_unavailable":
        raise BarcodeUnavailableError(_INSTALL_HINT) from import_exc
    return zxingcpp


def decode_barcodes(data: bytes) -> list[BarcodeResult]:
    """图片字节 -> 条码/二维码结果列表（无码返回空列表，不报错）。"""
    is_bytes = False
    isinstance_exc = None
    try:
        is_bytes = isinstance(data, (bytes, bytearray))
    except BaseException as exc:  # probe outcome; TS selects re-raise
        isinstance_exc = exc
    nonempty = False
    truthy_exc = None
    if isinstance_exc is None and is_bytes:
        try:
            nonempty = bool(data)
        except BaseException as exc:  # probe outcome; TS selects
            truthy_exc = exc
    length = None
    len_exc = None
    if isinstance_exc is None and is_bytes \
            and truthy_exc is None and nonempty:
        try:
            length = len(data)
        except BaseException as exc:  # probe outcome; TS selects
            len_exc = exc
    verdict = _judge("open_gate", {
        "isinstance_error": _err(isinstance_exc),
        "is_bytes": is_bytes,
        "truthy_error": _err(truthy_exc),
        "nonempty": nonempty,
        "len_error": _err(len_exc),
        "length": length,
    })
    if verdict["action"] == "raise":
        raise {
            "isinstance": isinstance_exc,
            "truthy": truthy_exc,
            "len": len_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_empty":
        raise BarcodeDecodeError("图片是空的。")
    if verdict["action"] == "raise_too_big":
        # Old message re-probed len(data); TS sizes it.
        length2 = None
        len2_exc = None
        try:
            length2 = len(data)
        except BaseException as exc:  # probe outcome; TS selects
            len2_exc = exc
        verdict = _judge("too_big_message", {
            "len_error": _err(len2_exc),
            "length": length2,
        })
        if verdict["action"] == "raise":
            raise len2_exc
        raise BarcodeDecodeError(
            f"图片太大（{verdict['size_mb']}MB），"
            f"单张上限 {verdict['max_mb']}MB。")
    allowed_formats = frozenset(verdict["allowed_formats"])
    raw = None
    bytes_exc = None
    try:
        raw = bytes(data)
    except BaseException as exc:  # probe outcome; TS selects
        bytes_exc = exc
    probe = None
    probe_exc = None
    if bytes_exc is None:
        try:
            probe = probe_image(raw, allowed_formats=allowed_formats,
                                verify=True)
        except BaseException as exc:  # probe outcome; TS selects
            probe_exc = exc
    probe_is_none = probe is None
    width = height = None
    width_exc = height_exc = mul_exc = gt_exc = gt_bool_exc = None
    gt = False
    if bytes_exc is None and probe_exc is None and not probe_is_none:
        try:
            width = probe.width
        except BaseException as exc:  # probe outcome; TS selects
            width_exc = exc
        if width_exc is None:
            try:
                height = probe.height
            except BaseException as exc:  # probe outcome; TS selects
                height_exc = exc
        product = None
        if width_exc is None and height_exc is None:
            try:
                product = width * height
            except BaseException as exc:  # probe outcome; TS selects
                mul_exc = exc
        if mul_exc is None and width_exc is None and height_exc is None:
            try:
                gt_result = product > MAX_IMAGE_PIXELS
            except BaseException as exc:  # probe outcome; TS selects
                gt_exc = exc
            if gt_exc is None:
                try:
                    gt = bool(gt_result)
                except BaseException as exc:  # probe outcome; TS selects
                    gt_bool_exc = exc
    verdict = _judge("probe_gate", {
        "bytes_error": _err(bytes_exc),
        "probe_error": _err(probe_exc),
        "probe_is_none": probe_is_none,
        "width_error": _err(width_exc),
        "height_error": _err(height_exc),
        "mul_error": _err(mul_exc),
        "gt_error": _err(gt_exc),
        "gt_bool_error": _err(gt_bool_exc),
        "gt": gt,
    })
    if verdict["action"] == "raise":
        raise {
            "bytes": bytes_exc,
            "probe": probe_exc,
            "width": width_exc,
            "height": height_exc,
            "mul": mul_exc,
            "gt": gt_exc,
            "gt_bool": gt_bool_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_format":
        raise BarcodeDecodeError(
            "不支持的图片格式或图片已损坏："
            "只接受 PNG / JPEG / WebP / BMP / GIF 真图。")
    if verdict["action"] == "raise_too_many_pixels":
        raise BarcodeDecodeError(
            f"图片像素太多（{probe.width}x{probe.height}），"
            f"上限 {verdict['max_mp']}MP，请缩小后再解码。")
    zxingcpp = _load_engine()
    image_module = None
    pil_import_exc = None
    try:
        from PIL import Image as _Image

        image_module = _Image
    except BaseException as exc:  # probe outcome; TS selects re-raise
        pil_import_exc = exc
    found = None
    decode_exc = None
    if pil_import_exc is None:
        try:
            with image_module.open(io.BytesIO(bytes(data))) as image:
                image.load()
                found = zxingcpp.read_barcodes(image)
        except BarcodeUnavailableError as exc:
            decode_exc = exc
        except Exception as exc:  # probe outcome; TS selects wrapping
            decode_exc = exc
    is_unavailable = isinstance(decode_exc, BarcodeUnavailableError)
    exc_text = None
    exc_str_exc = None
    if decode_exc is not None and not is_unavailable:
        try:
            exc_text = str(decode_exc)
        except BaseException as exc:  # probe outcome; TS selects
            exc_str_exc = exc
    found_truthy = False
    found_bool_exc = None
    if pil_import_exc is None and decode_exc is None:
        try:
            found_truthy = bool(found)
        except BaseException as exc:  # probe outcome; TS selects
            found_bool_exc = exc
    verdict = _judge("decode_outcome", {
        "pil_import_error": _err(pil_import_exc),
        "decode_error": _err(decode_exc),
        "is_unavailable": is_unavailable,
        "exc_str_error": _err(exc_str_exc),
        "found_bool_error": _err(found_bool_exc),
        "found_truthy": found_truthy,
    })
    if verdict["action"] == "raise":
        raise {
            "pil_import": pil_import_exc,
            "exc_str": exc_str_exc,
            "found_bool": found_bool_exc,
        }[verdict["source"]]
    if verdict["action"] == "raise_unavailable_passthrough":
        raise decode_exc
    if verdict["action"] == "raise_decode_failed":
        raise BarcodeDecodeError(
            f"条码解码失败：{exc_text}") from decode_exc
    if verdict["action"] == "empty_results":
        return []
    results: list[BarcodeResult] = []
    iterator = None
    iter_exc = None
    try:
        iterator = iter(found)
    except BaseException as exc:  # probe outcome; TS selects
        iter_exc = exc
    while True:
        item = None
        item_iter_exc = iter_exc
        iter_exc = None
        if item_iter_exc is None:
            try:
                item = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # probe outcome; TS selects
                item_iter_exc = exc
        raw_text = None
        text_attr_exc = text_bool_exc = text_str_exc = None
        text_bool_exc2 = None
        text_truthy = False
        text = None
        text_nonempty = False
        if item_iter_exc is None:
            try:
                raw_text = getattr(item, "text", "")
            except BaseException as exc:  # probe outcome; TS selects
                text_attr_exc = exc
            if text_attr_exc is None:
                try:
                    text_truthy = bool(raw_text)
                except BaseException as exc:  # probe outcome; TS selects
                    text_bool_exc = exc
            if text_attr_exc is None and text_bool_exc is None \
                    and text_truthy:
                try:
                    text = str(raw_text)
                except BaseException as exc:  # probe outcome; TS selects
                    text_str_exc = exc
                if text_str_exc is None:
                    try:
                        text_nonempty = bool(text)
                    except BaseException as exc:  # probe outcome; TS selects
                        text_bool_exc2 = exc
        verdict = _judge("item_gate", {
            "iter_error": _err(item_iter_exc),
            "text_attr_error": _err(text_attr_exc),
            "text_bool_error": _err(text_bool_exc),
            "text_truthy": text_truthy,
            "text_str_error": _err(text_str_exc),
            "text_len_error": _err(text_bool_exc2),
            "text_nonempty": text_nonempty,
        })
        if verdict["action"] == "raise":
            raise {
                "iter": item_iter_exc,
                "text_attr": text_attr_exc,
                "text_bool": text_bool_exc,
                "text_str": text_str_exc,
                "text_len": text_bool_exc2,
            }[verdict["source"]]
        if verdict["action"] == "skip":
            continue
        sliced = None
        slice_exc = None
        try:
            sliced = text[:verdict["keep_chars"]]
        except BaseException as exc:  # probe outcome; TS selects
            slice_exc = exc
        verdict = _judge("slice_outcome", {
            "slice_error": _err(slice_exc),
        })
        if verdict["action"] == "raise":
            raise slice_exc
        raw_format = None
        format_attr_exc = format_bool_exc = format_str_exc = None
        format_truthy = False
        format_text = None
        try:
            raw_format = getattr(item, "format", "")
        except BaseException as exc:  # probe outcome; TS selects
            format_attr_exc = exc
        if format_attr_exc is None:
            try:
                format_truthy = bool(raw_format)
            except BaseException as exc:  # probe outcome; TS selects
                format_bool_exc = exc
        if format_attr_exc is None and format_bool_exc is None \
                and format_truthy:
            try:
                format_text = str(raw_format)
            except BaseException as exc:  # probe outcome; TS selects
                format_str_exc = exc
        verdict = _judge("item_format", {
            "format_attr_error": _err(format_attr_exc),
            "format_bool_error": _err(format_bool_exc),
            "format_truthy": format_truthy,
            "format_str_error": _err(format_str_exc),
            "kept_count": len(results),
        })
        if verdict["action"] == "raise":
            raise {
                "format_attr": format_attr_exc,
                "format_bool": format_bool_exc,
                "format_str": format_str_exc,
            }[verdict["source"]]
        results.append(BarcodeResult(
            text=sliced,
            format=format_text if verdict["format_source"] == "value"
            else "未知格式",
        ))
        if verdict["break_after"]:
            break
    return results


def barcode_status() -> dict[str, Any]:
    """计数-only 状态档：解码引擎是否可用（前端设置 ops 行呈现）。"""
    version = ""
    version_exc = None
    try:
        import importlib.metadata as metadata

        version = metadata.version("zxing-cpp")
    except Exception as exc:  # probe outcome; TS selects shape
        version_exc = exc
        version = ""
    version_truthy = False
    version_bool_exc = None
    if version_exc is None:
        try:
            version_truthy = bool(version)
        except BaseException as exc:  # probe outcome; TS selects
            version_bool_exc = exc
    verdict = _judge("status_shape", {
        "version_error": _err(version_exc),
        "version_truthy": version_truthy,
        "version_bool_error": _err(version_bool_exc),
    })
    if verdict["action"] == "raise":
        raise version_bool_exc
    return {
        "engine": verdict["engine"],
        "enabled": verdict["enabled"],
        "version": version if verdict["version_source"] == "version"
        else None,
        "max_image_mb": verdict["max_image_mb"],
    }
