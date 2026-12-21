"""拍照识字（OCR）：RapidOCR 首选，PaddleOCR 只作备选说明。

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
from typing import List, Optional

from src.common.engines import EngineUnavailableError
from src.common.image_format import probe_image

#: 单张图片上限 20MB；拍照原图一般几 MB，够用。
MAX_IMAGE_BYTES = 20 * 1024 * 1024

#: 像素上限：20MB 压缩图可展开成上亿像素（解压炸弹），进引擎前
#: 按 probe 实测尺寸拦。40MP 覆盖手机原图与 4K 截图。
MAX_IMAGE_PIXELS = 40_000_000

#: OCR 接受的真实格式（Pillow 格式名；GIF 不识字，旧口径不变）。
_ALLOWED_FORMATS = frozenset({"PNG", "JPEG", "WEBP", "BMP"})

_RAPIDOCR_HINT = (
    "拍照识字还没装好：先装 rapidocr-onnxruntime"
    "（pip install rapidocr-onnxruntime），首次识别会自动下载 OCR 模型"
    "（需联网一次，之后离线可用）。"
)


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float
    #: RapidOCR box 外接矩形 (x0, y0, x1, y1) 像素坐标；无 box 时 None。
    #: 屏幕隐私区遮蔽区域以此为唯一区域权威。
    box: Optional[tuple] = None


@dataclass(frozen=True)
class OcrResult:
    """一次识别的结果：``text`` 是各行按阅读顺序拼起来的全文。

    全文与各行在返回前已经屏幕隐私区遮蔽（密码/银行卡/IBAN/电话/
    密钥/邮箱，``src.common.screen_privacy`` 唯一权威）；``privacy``
    只带计数不带原文。
    """

    text: str
    lines: List[OcrLine] = field(default_factory=list)
    engine: str = "rapidocr"
    needs_review: bool = True  # 永远 True：识别结果请核对。
    privacy: dict = field(default_factory=dict)


def ocr_available() -> bool:
    try:
        import rapidocr_onnxruntime  # noqa: F401
    except Exception:
        return False
    return True


def ocr_status() -> dict:
    from src.common.screen_privacy import screen_privacy_status

    available = ocr_available()
    return {
        "available": available,
        "engine": "rapidocr" if available else None,
        "install_hint": "" if available else _RAPIDOCR_HINT,
        "note": "离线本机识别，图片不送上云；识别结果请核对。",
        "screen_privacy": screen_privacy_status(),
    }


def _check_image(data: bytes, filename: str = "") -> None:
    """进引擎前的 fail-closed 校验：大小 + Pillow 真解析 + 像素门。

    ``filename`` 不参与判定（内容为唯一权威），仅为旧调用契约保留。
    """
    del filename
    if not data:
        raise ValueError("图片是空的。")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"图片太大（{len(data) // (1024 * 1024)}MB），单张上限 20MB。")
    probe = probe_image(data, allowed_formats=_ALLOWED_FORMATS, verify=True)
    if probe is None:
        raise ValueError(
            "不支持的图片格式或图片已损坏：只接受 PNG / JPEG / WebP / BMP 真图。"
        )
    if probe.width * probe.height > MAX_IMAGE_PIXELS:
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


def ocr_image_bytes(data: bytes, filename: str = "image.png") -> OcrResult:
    """图片字节 -> 识别文字。引擎缺失时抛 :class:`EngineUnavailableError`。"""
    _check_image(data, filename)
    if not ocr_available():
        raise EngineUnavailableError("拍照识字还没装好，无法识别图片里的文字。", _RAPIDOCR_HINT)
    import numpy as np
    from PIL import Image, ImageOps

    try:
        with Image.open(io.BytesIO(data)) as opened:
            # 手机拍照常带 EXIF 方向标记、像素本身是横的：不摆正
            # 识别率直接崩。exif_transpose 是 Pillow 官方口径。
            image = ImageOps.exif_transpose(opened).convert("RGB")
    except Exception as exc:
        raise ValueError("图片打不开，可能是损坏的文件。") from exc
    with _engine_lock:
        result, _elapse = _get_engine()(np.asarray(image))
    from src.common.screen_privacy import PrivacyReport, mask_sensitive_text

    lines: List[OcrLine] = []
    totals = {"phone": 0, "card": 0, "iban": 0, "password_field": 0}
    phone_available = True
    if result:
        for box, text, score in result:
            text = (text or "").strip()
            if not text:
                continue
            # 屏幕隐私区：识别文字返回前先遮蔽，敏感原文不进结果、
            # 不落日志、不送模型；计数只报数不报原文。
            masked, report = mask_sensitive_text(text)
            for key in totals:
                totals[key] += getattr(report, key)
            phone_available = phone_available and report.phone_available
            rect = None
            try:
                xs = [float(point[0]) for point in box]
                ys = [float(point[1]) for point in box]
                rect = (min(xs), min(ys), max(xs), max(ys))
            except Exception:
                rect = None
            lines.append(
                OcrLine(
                    text=masked,
                    confidence=float(score or 0.0),
                    box=rect,
                )
            )
    privacy = PrivacyReport(
        phone=totals["phone"],
        card=totals["card"],
        iban=totals["iban"],
        password_field=totals["password_field"],
        phone_available=phone_available,
    ).as_dict()
    return OcrResult(
        text="\n".join(line.text for line in lines),
        lines=lines,
        engine="rapidocr",
        privacy=privacy,
    )
