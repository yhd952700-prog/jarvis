"""屏幕隐私区：敏感区域检测与遮蔽的唯一权威（2026-12-19 下一档 B）。

Hughes 令：密码、银行、隐私区自动遮，OCR/截图前遮蔽，不送模型、
不落盘明文。分工（不要自研先、不要补丁叠加）：

* 电话号码判定 —— ``phonenumberslite``（Apache-2.0，Google
  libphonenumber 官方 lite 版）唯一权威，本模块只调
  ``PhoneNumberMatcher`` + ``is_valid_number``，不手写电话正则。
* 密钥/令牌/邮箱 —— 复用 ``src.common.redaction.redact_text``
  既有唯一权威，不重造第二套。
* 银行卡（Luhn）/ IBAN（ISO 13616 mod-97）—— 标准校验和判定；
  Presidio 须 spaCy 模型下载、scrubadub 2023 停更且拖
  sklearn/textblob，均与单机形态冲突（审计见
  JOURNAL-screen-privacy-20261219.md），故校验和判定在本模块。
* 图像区域遮蔽 —— Pillow（已在锁）黑块填充唯一权威；区域来自
  RapidOCR box（OCR 唯一权威），本模块不做第二套 OCR。

fail-closed：phonenumberslite 未装时电话判定报不可用状态，
``mask_sensitive_text`` 仍遮其余类别且 ``phone_available=False``
如实上报，绝不假装全遮。
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from src.common.redaction import redact_text

PHONE_PLACEHOLDER = "<电话>"
CARD_PLACEHOLDER = "<银行卡>"
IBAN_PLACEHOLDER = "<IBAN>"
PASSWORD_PLACEHOLDER = "<密码>"

# 银行卡候选：13-19 位数字，可带空格/连字符分组；Luhn 校验后才遮，
# 订单号/金额等不过校验的数字串不误遮。
_CARD_CANDIDATE = re.compile(r"(?<![\dA-Za-z])(?:\d[ -]?){12,18}\d(?![\dA-Za-z])")
# IBAN 候选：2 字母国家码 + 2 校验位 + 11-30 位字母数字，可空格分组；
# mod-97 == 1 才遮。
_IBAN_CANDIDATE = re.compile(
    r"(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?(?![A-Za-z0-9])"
)
# 密码字段上下文：标签 + 值（OCR 屏幕常见「密码：xxxx」「Password: xxxx」）。
# 值只遮到空白为止；标签保留可读性。
_PASSWORD_FIELD = re.compile(
    r"(?i)((?:密码|口令|password|passwd|pwd|pin|cvv|cvc|验证码|otp)\s*[:：=]\s*)(\S+)"
)


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = ord(ch) - 48
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _iban_ok(candidate: str) -> bool:
    compact = candidate.replace(" ", "")
    if not (15 <= len(compact) <= 34):
        return False
    rearranged = compact[4:] + compact[:4]
    numeric = "".join(
        str(ord(ch) - 55) if ch.isalpha() else ch for ch in rearranged
    )
    return int(numeric) % 97 == 1


@dataclass(frozen=True)
class PrivacyReport:
    """一次遮蔽的计数报告（只计数，绝不回带敏感原文）。"""

    phone: int = 0
    card: int = 0
    iban: int = 0
    password_field: int = 0
    phone_available: bool = True

    @property
    def total(self) -> int:
        return self.phone + self.card + self.iban + self.password_field

    def as_dict(self) -> Dict[str, object]:
        return {
            "phone": self.phone,
            "card": self.card,
            "iban": self.iban,
            "password_field": self.password_field,
            "total": self.total,
            "phone_available": self.phone_available,
        }


def phone_detection_available() -> bool:
    try:
        import phonenumbers  # noqa: F401
    except Exception:
        return False
    return True


def _mask_phones(text: str) -> Tuple[str, int, bool]:
    try:
        import phonenumbers
        from phonenumbers import PhoneNumberMatcher
    except Exception:
        return text, 0, False
    spans: List[Tuple[int, int]] = []
    # 国际格式（带 + 国家码）region=None 即可；本地格式按 HK/CN
    # 两地扫（Hughes 业务面），valid 才遮，订单号不误遮。
    for region in (None, "HK", "CN"):
        for match in PhoneNumberMatcher(text, region):
            if phonenumbers.is_valid_number(match.number):
                spans.append((match.start, match.end))
    if not spans:
        return text, 0, True
    spans.sort()
    merged: List[Tuple[int, int]] = []
    for start, end in spans:
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    out: List[str] = []
    cursor = 0
    for start, end in merged:
        out.append(text[cursor:start])
        out.append(PHONE_PLACEHOLDER)
        cursor = end
    out.append(text[cursor:])
    return "".join(out), len(merged), True


def mask_sensitive_text(text: str) -> Tuple[str, PrivacyReport]:
    """遮蔽一段文本里的屏幕敏感信息，返回（遮后文本, 计数报告）。

    顺序：密码字段 → IBAN → 银行卡 → 电话 → 密钥/邮箱（redaction
    唯一权威）。先遮长结构，避免卡号被电话判定切碎。
    """
    if not text:
        return "", PrivacyReport(phone_available=phone_detection_available())
    out = str(text)
    counts = {"phone": 0, "card": 0, "iban": 0, "password_field": 0}

    def _sub_password(m: "re.Match[str]") -> str:
        counts["password_field"] += 1
        return m.group(1) + PASSWORD_PLACEHOLDER

    out = _PASSWORD_FIELD.sub(_sub_password, out)

    def _sub_iban(m: "re.Match[str]") -> str:
        if _iban_ok(m.group(0)):
            counts["iban"] += 1
            return IBAN_PLACEHOLDER
        return m.group(0)

    out = _IBAN_CANDIDATE.sub(_sub_iban, out)

    def _sub_card(m: "re.Match[str]") -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            counts["card"] += 1
            return CARD_PLACEHOLDER
        return m.group(0)

    out = _CARD_CANDIDATE.sub(_sub_card, out)
    out, phone_count, phone_available = _mask_phones(out)
    counts["phone"] = phone_count
    out = redact_text(out)
    return out, PrivacyReport(
        phone=counts["phone"],
        card=counts["card"],
        iban=counts["iban"],
        password_field=counts["password_field"],
        phone_available=phone_available,
    )


def contains_sensitive(text: str) -> bool:
    """文本是否含屏幕敏感信息（遮蔽计数 > 0 或密钥自检命中）。"""
    if not text:
        return False
    _, report = mask_sensitive_text(text)
    if report.total > 0:
        return True
    return redact_text(text) != text


def mask_image_regions(
    image_bytes: bytes,
    regions: Sequence[Sequence[float]],
    *,
    fill: Tuple[int, int, int] = (0, 0, 0),
) -> bytes:
    """把图像指定区域黑块遮蔽后返回 PNG 字节（Pillow 唯一权威）。

    ``regions`` 每项为 (x0, y0, x1, y1) 像素坐标；越界自动裁剪，
    非法区域跳过。图片打不开抛 ValueError（fail-closed，不回原图）。
    """
    from PIL import Image, ImageDraw

    try:
        with Image.open(io.BytesIO(image_bytes)) as opened:
            image = opened.convert("RGB")
    except Exception as exc:
        raise ValueError("图片打不开，无法遮蔽，已拒绝回原图。") from exc
    draw = ImageDraw.Draw(image)
    width, height = image.size
    for region in regions:
        if len(region) != 4:
            continue
        x0, y0, x1, y1 = (float(v) for v in region)
        box = (
            max(0.0, min(x0, x1)),
            max(0.0, min(y0, y1)),
            min(float(width), max(x0, x1)),
            min(float(height), max(y0, y1)),
        )
        if box[2] > box[0] and box[3] > box[1]:
            draw.rectangle(box, fill=fill)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def screen_privacy_status() -> Dict[str, object]:
    """前端状态面：遮蔽能力如实分档，不假装可用。"""
    phone = phone_detection_available()
    return {
        "available": True,
        "phone_detection": phone,
        "categories": ["password_field", "iban", "card", "phone", "secret", "email"],
        "note": (
            "屏幕隐私区已开启：密码/银行卡/IBAN/电话/密钥/邮箱在 OCR 与读图前自动遮蔽。"
            if phone
            else "屏幕隐私区部分可用：电话判定引擎未装，其余类别照常遮蔽。"
        ),
    }


__all__ = [
    "CARD_PLACEHOLDER",
    "IBAN_PLACEHOLDER",
    "PASSWORD_PLACEHOLDER",
    "PHONE_PLACEHOLDER",
    "PrivacyReport",
    "contains_sensitive",
    "mask_image_regions",
    "mask_sensitive_text",
    "phone_detection_available",
    "screen_privacy_status",
]
