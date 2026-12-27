"""拍照识字（OCR）：RapidOCR 首选，PaddleOCR 只作备选说明。

判定（状态 engine/hint/note 选取、图片空/大小/probe/像素门序、
引擎缺席门、解码失败门、行空跳过、隐私计数累加、
phone_available 短路来源、box 外接矩形索引、置信度错误来源、
结果 engine/needs_review 常量）唯一权威是 TS 核心
``sidecar/src/ocr-judgement.ts``（IPC ``ocr.judgement``，
global_legacy 信封，双引擎第 181 批 A）；本模块旧判定已删，
只做适配：按旧序探针提取 typed facts（门布尔、隐私计数十进制
字符串、box 坐标 repr、探针 outcome），图片字节/识别原文/
遮蔽文本/文件名本地回填不进 IPC，探针异常按 TS 选定来源旧序
本地重抛，核心不可用 fail-closed 绝不编造识别结论。RapidOCR
引擎、probe_image（Pillow 真解析）、屏幕隐私遮蔽数据面留
Python。

RapidOCR / rapidocr-onnxruntime（Apache-2.0，代码与模型同许可，
oss-registry 已登记，pyproject ``ocr`` extra）：PaddleOCR 模型转
ONNX 跑，不用装 PaddlePaddle 大框架，CPU 可跑，中英文默认支持。
模型首次识别自动下载到缓存目录（之后离线），不在代码仓里。
备选 PaddleOCR（Apache-2.0）只写文档不接线（框架体积大）；
AGPL 引擎一律不引。

图片校验唯一权威是 ``src.common.image_format.probe_image``
（Pillow 真解析，fail-closed）：不再按文件后缀嗅探——后缀可伪造，
垃圾字节命名 ``.png`` 旧版直接放行、引擎缺席时还被 503 掩盖。
``filename`` 只作调用契约兼容，不参与判定。

识别结果永远带 ``needs_review=True``：OCR 错字不能悄悄变成"事实"。
"""

from __future__ import annotations

import io
import threading
from dataclasses import dataclass, field
from typing import Any, List, Optional

from src.common.engines import EngineUnavailableError
from src.common.image_format import probe_image
from src.common.ocr_value import (
    MAX_OCR_LINES,
    ocr_box_or_none,
    ocr_box_points_or_none,
    ocr_confidence_or_zero,
    ocr_text_or_none,
)

#: 单张图片上限 20MB；拍照原图一般几 MB，够用。
#: 上限值作为 typed fact 进 TS 判定（monkeypatch 面不变），
#: 比较结论归 TS 核心。
MAX_IMAGE_BYTES = 20 * 1024 * 1024

#: 像素上限：20MB 压缩图可展开成上亿像素（解压炸弹），进引擎前
#: 按 probe 实测尺寸拦。40MP 覆盖手机原图与 4K 截图。
MAX_IMAGE_PIXELS = 40_000_000

#: OCR 接受的真实格式（Pillow 格式名；GIF 不识字，旧口径不变）。
_ALLOWED_FORMATS = frozenset({"PNG", "JPEG", "WEBP", "BMP"})

# ocr-check：与 screen_privacy PrivacyReport 全类别同口径
# （此前只四键，身份证/护照/地址/邮箱已遮但 OCR 计数恒 0）。
_COUNT_KEYS = ("phone", "card", "iban", "password_field",
               "id_card", "passport", "address", "email")


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float
    #: RapidOCR box 外接矩形 (x0, y0, x1, y1) 像素坐标；无 box 时 None。
    #: 屏幕隐私区遮蔽区域以此为唯一区域权威。
    box: Optional[tuple] = None

    def __post_init__(self) -> None:
        # 形状判定归 src.common.ocr_value 唯一权威（ocr-check）：
        # 直构面同口径，NaN 置信度/坏 box 不进 JSON 与遮蔽面。
        if not isinstance(self.text, str):
            raise ValueError("OcrLine.text 须为文本")
        object.__setattr__(
            self, "confidence", ocr_confidence_or_zero(self.confidence))
        object.__setattr__(self, "box", ocr_box_or_none(self.box))


@dataclass(frozen=True)
class OcrResult:
    """一次识别的结果：``text`` 是各行按阅读顺序拼起来的全文。

    全文与各行在返回前已经屏幕隐私区联合遮蔽（密码/银行卡/IBAN/
    电话/身份证/护照/地址/密钥/邮箱，跨行拆分同判，
    ``src.common.screen_privacy`` 唯一权威）；``privacy``
    只带全类别计数不带原文。
    """

    text: str
    lines: List[OcrLine] = field(default_factory=list)
    engine: str = "rapidocr"
    needs_review: bool = True  # 永远 True：识别结果请核对。
    privacy: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise ValueError("OcrResult.text 须为文本")
        # needs_review 是产品不变量，直构面也不许关（ocr-check）。
        object.__setattr__(self, "needs_review", True)
        object.__setattr__(self, "lines", list(self.lines or []))
        object.__setattr__(self, "privacy", dict(self.privacy or {}))


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import ocr_judgement as _core

    return _core.judge(method, params)


def ocr_available() -> bool:
    try:
        import rapidocr_onnxruntime  # noqa: F401
    except Exception:
        return False
    return True


def ocr_status() -> dict:
    errors: dict[str, Any] = {}
    params: dict[str, Any] = {}
    screen_privacy_status = None
    try:
        from src.common.screen_privacy import (
            screen_privacy_status as _status,
        )

        screen_privacy_status = _status
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["privacy_import"] = exc
        params["privacy_import_error"] = True
    available = None
    available_bool = False
    if not errors:
        try:
            available = ocr_available()
            # 旧 dict 构造对 available 做两次真值探针
            # （engine 与 install_hint 两处条件），探针序不变。
            available_bool = bool(available)
            bool(available)
        except BaseException as exc:  # noqa: BLE001
            errors["available"] = exc
            params["available_error"] = True
        params["available"] = available_bool
    privacy = None
    if not errors:
        try:
            privacy = screen_privacy_status()
        except BaseException as exc:  # noqa: BLE001
            errors["privacy"] = exc
            params["privacy_error"] = True
    verdict = _judge("status", params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return {
        "available": available,
        "engine": verdict["engine"],
        "install_hint": verdict["install_hint"],
        "note": verdict["note"],
        "screen_privacy": privacy,
    }


def _check_image(data: bytes, filename: str = "") -> None:
    """进引擎前的 fail-closed 校验：大小 + Pillow 真解析 + 像素门。

    ``filename`` 不参与判定（内容为唯一权威），仅为旧调用契约保留。
    判定归 TS 核心；本函数只按旧序探针并本地回填错误文案。
    """
    del filename
    errors: dict[str, Any] = {}
    params: dict[str, Any] = {}
    data_empty = False
    too_big = False
    try:
        # ocr-check：非字节形状明确拒绝（此前 str/int 崩形不一、
        # 网关 500）；bytearray/memoryview 与 bytes 同口径。
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise ValueError("图片须为字节。")
        data_empty = not data
        if not data_empty:
            too_big = bool(len(data) > MAX_IMAGE_BYTES)
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["data"] = exc
        params["data_error"] = True
    params["data_empty"] = data_empty
    params["too_big"] = too_big

    probe = None
    if not errors and not data_empty and not too_big:
        try:
            probe = probe_image(
                bytes(data), allowed_formats=_ALLOWED_FORMATS,
                verify=True)
        except BaseException as exc:  # noqa: BLE001
            errors["probe"] = exc
            params["probe_error"] = True
        params["probe_none"] = probe is None
        if probe is not None and not errors:
            width = height = None
            try:
                width = probe.width
            except BaseException as exc:  # noqa: BLE001
                errors["width"] = exc
                params["width_error"] = True
            if not errors:
                try:
                    height = probe.height
                except BaseException as exc:  # noqa: BLE001
                    errors["height"] = exc
                    params["height_error"] = True
            product = None
            if not errors:
                try:
                    product = width * height
                except BaseException as exc:  # noqa: BLE001
                    errors["mul"] = exc
                    params["mul_error"] = True
            if not errors:
                try:
                    gt_result = product > MAX_IMAGE_PIXELS
                except BaseException as exc:  # noqa: BLE001
                    errors["gt"] = exc
                    params["gt_error"] = True
            if not errors:
                try:
                    params["too_many_pixels"] = bool(gt_result)
                except BaseException as exc:  # noqa: BLE001
                    errors["gt_bool"] = exc
                    params["gt_bool_error"] = True

    verdict = _judge("check", params)
    action = verdict.get("action")
    if action == "raise":
        raise errors[verdict["source"]]
    if action == "raise_empty":
        raise ValueError("图片是空的。")
    if action == "raise_too_big":
        raise ValueError(
            f"图片太大（{len(data) // (1024 * 1024)}MB），单张上限 20MB。")
    if action == "raise_bad_format":
        raise ValueError(
            "不支持的图片格式或图片已损坏：只接受 PNG / JPEG / WebP / BMP 真图。"
        )
    if action == "raise_too_many_pixels":
        raise ValueError(
            f"图片像素太多（{probe.width}x{probe.height}），"
            f"上限 {MAX_IMAGE_PIXELS // 1_000_000}MP，请缩小后再识别。"
        )


_engine: Optional[object] = None
_engine_lock = threading.Lock()


def _get_engine():
    """RapidOCR 单例：构造即加载三模型，旧版每张图重载一次。

    调用方持 ``_engine_lock`` 串行构造与推理——RapidOCR 包装层
    未声明线程安全，宁可串行也不并发踩共享状态。
    """
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _engine = RapidOCR()
    return _engine


class _DecodeError(Exception):
    """解码探针失败包装：与导入失败区分（旧序导入先于解码）。"""


def _decode_probe(data: bytes):
    """解码探针（数据面）：numpy/PIL 导入失败原样抛，解码失败包装。"""
    import numpy as np  # noqa: F401 - 旧序：numpy 导入先于解码
    from PIL import Image, ImageOps

    try:
        with Image.open(io.BytesIO(data)) as opened:
            # 手机拍照常带 EXIF 方向标记、像素本身是横的：不摆正
            # 识别率直接崩。exif_transpose 是 Pillow 官方口径。
            transposed = ImageOps.exif_transpose(opened)
            # ocr-check：透明底黑字 convert("RGB") 直丢 alpha 后
            # 透明区 RGB 多为 0，整图变黑字全丢；先合成白底
            # （文档底色口径，与屏幕遮蔽合成黑底方向相反、目的不同）。
            rgba = transposed.convert("RGBA")
            image = Image.new("RGB", rgba.size, (255, 255, 255))
            image.paste(rgba, mask=rgba.split()[3])
            return image
    except Exception as exc:
        raise _DecodeError(str(exc)) from exc


def _engine_probe(image):
    """引擎探针（数据面）：持锁串行推理，返回原始 result。"""
    import numpy as np

    with _engine_lock:
        result, _elapse = _get_engine()(np.asarray(image))
    return result


def _float_repr(value: float) -> str:
    if value != value:
        return "nan"
    if value == float("inf"):
        return "Infinity"
    if value == float("-inf"):
        return "-Infinity"
    return repr(value)


def ocr_image_bytes(data: bytes, filename: str = "image.png") -> OcrResult:
    """图片字节 -> 识别文字。引擎缺失时抛 :class:`EngineUnavailableError`。"""
    _check_image(data, filename)

    errors: dict[str, Any] = {}
    available_bool = False
    try:
        available_bool = bool(ocr_available())
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["available"] = exc
    verdict = _judge("recognize", {
        "phase": "available",
        "available_error": "available" in errors,
        "available": available_bool,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_unavailable":
        raise EngineUnavailableError(
            "拍照识字还没装好，无法识别图片里的文字。",
            verdict["install_hint"],
        )

    data = bytes(data)
    image = None
    decode_exc = None
    try:
        image = _decode_probe(data)
    except _DecodeError as wrapped:
        decode_exc = wrapped.__cause__ or wrapped
    except ImportError:
        raise
    except Exception as exc:  # noqa: BLE001 - 注入探针的解码失败
        decode_exc = exc
    verdict = _judge("recognize", {
        "phase": "decode",
        "decode_error": decode_exc is not None,
    })
    if verdict.get("action") == "raise_bad_image":
        raise ValueError("图片打不开，可能是损坏的文件。") from decode_exc

    result = None
    try:
        result = _engine_probe(image)
    except BaseException as exc:  # noqa: BLE001
        errors["engine"] = exc
    PrivacyReport = None
    mask_sensitive_lines = None
    if "engine" not in errors:
        try:
            from src.common.screen_privacy import (
                PrivacyReport as _Report,
            )
            from src.common.screen_privacy import (
                mask_sensitive_lines as _mask_lines,
            )

            PrivacyReport = _Report
            mask_sensitive_lines = _mask_lines
        except BaseException as exc:  # noqa: BLE001
            errors["privacy_import"] = exc
    result_truthy = False
    result_garbage = False
    if not errors:
        try:
            result_truthy = bool(result)
            # ocr-check：结果本体形状垃圾（str/dict/不可迭代）
            # 明确拒绝，不崩解包/TypeError 进网关 500。
            if result_truthy and (
                    isinstance(result, (str, bytes, dict))
                    or not hasattr(result, "__iter__")):
                result_garbage = True
        except BaseException as exc:  # noqa: BLE001
            errors["result"] = exc
    verdict = _judge("recognize", {
        "phase": "engine",
        "engine_error": "engine" in errors,
        "privacy_import_error": "privacy_import" in errors,
        "result_error": "result" in errors,
        "result_truthy": result_truthy,
        "result_garbage": result_garbage,
    })
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_bad_result":
        raise ValueError("识别引擎返回形状异常，无法识别。")

    lines: list[OcrLine] = []
    totals: dict[str, Any] = dict.fromkeys(_COUNT_KEYS, 0)
    phone_available: Any = True
    collected: list[tuple] = []
    if verdict.get("action") == "iterate":
        try:
            iterator = iter(result)
        except BaseException as exc:  # noqa: BLE001
            verdict = _judge("line", {
                "phase": "text", "unpack_error": True})
            raise exc
        while True:
            try:
                item = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                _judge("line", {"phase": "text", "unpack_error": True})
                raise exc
            if len(collected) >= MAX_OCR_LINES:
                raise ValueError("识别引擎返回行数异常，无法识别。")
            # ocr-check：坏行（形状垃圾/非文本）跳过，好行保留，
            # 不整单崩；判定归 TS，形状探针归 ocr_value。
            item_garbage = not (
                isinstance(item, (tuple, list)) and len(item) >= 3)
            box = text = score = None
            stripped = None
            text_garbage = False
            if not item_garbage:
                box, text, score = item[0], item[1], item[2]
                judged_text = ocr_text_or_none(text)
                if judged_text is None:
                    text_garbage = True
                else:
                    stripped = judged_text.strip()
            verdict = _judge("line", {
                "phase": "text",
                "item_garbage": item_garbage,
                "text_garbage": text_garbage,
                "text_empty": not stripped if stripped else False,
            })
            if verdict.get("action") == "skip":
                continue
            collected.append((box, stripped, score))

    # ocr-check：全部行联合遮蔽，跨行拆分敏感串同判（逐行遮蔽
    # 此前全漏）；计数为联合报告，归首行进 TS 累加，其余行零
    # 报告，终态 totals 与联合计数一致。
    masked_texts, joint_report = mask_sensitive_lines(
        [text for _box, text, _score in collected])
    if not collected:
        phone_available = joint_report.phone_available
    for index, (box, _stripped, score) in enumerate(collected):
        masked = masked_texts[index]
        report = joint_report if index == 0 else PrivacyReport(
            phone_available=True)
        line_errors: dict[str, Any] = {}
        totals_local = dict(totals)
        report_counts: dict[str, str] = {}
        totals_is_local = any(
            type(totals[key]) is not int for key in _COUNT_KEYS)
        for key in _COUNT_KEYS:
            try:
                count = getattr(report, key)
                if totals_is_local or type(count) is not int:
                    if not totals_is_local:
                        for prev, prev_count in report_counts.items():
                            totals_local[prev] += int(prev_count)
                    totals_is_local = True
                    totals_local[key] += count
                else:
                    report_counts[key] = str(count)
            except BaseException as exc:  # noqa: BLE001
                line_errors["totals"] = exc
                break

        phone_current_truthy = False
        report_phone = None
        report_phone_present = False
        if not line_errors:
            try:
                phone_current_truthy = bool(phone_available)
                if phone_current_truthy:
                    report_phone = getattr(report, "phone_available")
                    report_phone_present = True
            except BaseException as exc:  # noqa: BLE001
                line_errors["phone"] = exc

        points = ocr_box_points_or_none(box)
        box_error = points is None
        xs, ys = points if points is not None else ([], [])
        # 置信度形状判定归 ocr_value：垃圾读 0，不崩整单。
        confidence = ocr_confidence_or_zero(score)

        verdict = _judge("line", {
            "phase": "finish",
            "totals_error": "totals" in line_errors,
            "phone_error": "phone" in line_errors,
            "masked_empty": not masked,
            "totals": {
                key: str(totals[key])
                if type(totals[key]) is int else "0"
                for key in _COUNT_KEYS
            },
            "report": report_counts,
            "totals_local": totals_is_local,
            "phone_current_truthy": phone_current_truthy,
            "report_phone_present": report_phone_present,
            "box_error": box_error,
            "xs": [_float_repr(value) for value in xs],
            "ys": [_float_repr(value) for value in ys],
        })
        if verdict.get("action") == "raise":
            raise line_errors[verdict["source"]]
        if verdict.get("totals") is None:
            totals = totals_local
        else:
            totals = {
                key: int(verdict["totals"].get(key, "0"))
                for key in _COUNT_KEYS
            }
        if verdict.get("phone_source") == "report":
            phone_available = report_phone
        if verdict.get("action") == "skip":
            continue
        indices = verdict.get("rect_indices")
        rect = (
            (xs[indices[0]], ys[indices[1]],
             xs[indices[2]], ys[indices[3]])
            if indices is not None else None
        )
        lines.append(OcrLine(
            text=masked,
            confidence=confidence,
            box=rect,
        ))

    verdict = _judge("final", {
        "totals": {
            key: str(totals[key]) if type(totals[key]) is int else "0"
            for key in _COUNT_KEYS
        },
    })
    privacy = PrivacyReport(
        **{key: totals[key] for key in _COUNT_KEYS},
        phone_available=phone_available,
    ).as_dict()
    return OcrResult(
        text="\n".join(line.text for line in lines),
        lines=lines,
        engine=verdict["engine"],
        needs_review=verdict["needs_review"],
        privacy=privacy,
    )
