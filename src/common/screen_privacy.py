"""屏幕隐私区：敏感区域检测与遮蔽的唯一权威（2026-12-19 下一档 B）。

Hughes 令：密码、银行、隐私区自动遮，OCR/截图前遮蔽，不送模型、
不落盘明文。分工（不要自研先、不要补丁叠加）：

* 电话号码判定 —— ``phonenumberslite``（Apache-2.0，Google
  libphonenumber 官方 lite 版）唯一权威，本模块只调
  ``PhoneNumberMatcher`` + ``is_valid_number``，不手写电话正则。
* 密钥/令牌/邮箱/身份证/护照/地址/国内电话 —— 复用
  ``src.common.redaction.redact_pii_with_report`` 既有唯一权威
  （含 redact_text 密钥层），不重造第二套。screen-check
  2026-12-26 前只接了 redact_text，身份证/护照/地址与
  phonenumbers 缺席时的国内电话全漏，现合流。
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

import difflib
import io
import math
import re
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from src.common.redaction import find_valid_ibans, redact_pii_with_report

PHONE_PLACEHOLDER = "<电话>"
CARD_PLACEHOLDER = "<银行卡>"
IBAN_PLACEHOLDER = "<IBAN>"
PASSWORD_PLACEHOLDER = "<密码>"

# 银行卡候选：13-19 位数字，可带空格/连字符分组；Luhn 校验后才遮，
# 订单号/金额等不过校验的数字串不误遮。
_CARD_CANDIDATE = re.compile(
    r"(?<![\dA-Za-z])(?:\d[ \t.\-]?){12,18}\d(?![\dA-Za-z])"
    r"|(?<![\dA-Za-z])(?:\d[ \t.\-]?\n?[ \t]?){12,18}\d(?![\dA-Za-z])"
)
# IBAN 判定唯一权威在 src.common.redaction.find_valid_ibans
# （mod-97 + 大小写/分隔/全角同判），本模块不写第二份。
# 密码字段上下文：标签 + 值（OCR 屏幕常见「密码：xxxx」「Password: xxxx」）。
# 值只遮到空白为止；标签保留可读性。
_PASSWORD_FIELD = re.compile(
    r"(?i)((?:【\s*(?:密\s*码|口\s*令)\s*】|密\s*码|口\s*令|验证码"
    r"|(?<![A-Za-z])(?:password|passwd|pwd|pin|cvv|cvc|otp)(?![A-Za-z]))"
    r"\s*[:：=＝]\s*)"
    # 已遮占位符不重复计数/变形（幂等，ocr-check）
    r"(?!(?:\*\*\*REDACTED\*\*\*|<密码>)(?![A-Za-z0-9]))"
    r"(\d[\d ]{2,}\d|\S+)"
)
# 无分隔标注值只认含数字的凭据形（hunter2 / 123456），
# 「密码错误」「Password required」等普通文案不误遮；
# 纯字母无分隔密码登记为不判（docs/SCREEN-CHECK-20261226.md）。
_PASSWORD_BARE = re.compile(
    r"(?i)((?:【\s*(?:密\s*码|口\s*令)\s*】|密\s*码|口\s*令|验证码"
    r"|(?<![A-Za-z])(?:password|passwd|pwd|pin|cvv|cvc|otp)(?![A-Za-z]))"
    r"(?:\s*(?:是|为)\s*|\s+|(?<=】)|(?<=[一-鿿])))"
    r"((?=[A-Za-z0-9._\-!@#$%*]*\d)[A-Za-z0-9][A-Za-z0-9._\-!@#$%*]{3,})"
)
# 标注银行账号/电话：标签使值 span 确定，不靠 Luhn/电话引擎
# （与标注 IBAN 同口径）；无标注裸串仍走校验和/引擎判定。
_LABELLED_ACCOUNT = re.compile(
    r"((?:银行卡号|银行账号|银行帐号|卡号|账号|帐号)\s*[:：=＝]?\s*)"
    r"(\d[\d \t.\-]{10,}\d)"
)
_LABELLED_PHONE = re.compile(
    r"(?i)((?:电话|手机|联系电话|phone|tel|mobile)(?:\s*[:：=＝]\s*|\s+))"
    r"(\+?\d[\d \t.\-]{6,}\d)"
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


@dataclass(frozen=True)
class PrivacyReport:
    """一次遮蔽的计数报告（只计数，绝不回带敏感原文）。"""

    phone: int = 0
    card: int = 0
    iban: int = 0
    password_field: int = 0
    id_card: int = 0
    passport: int = 0
    address: int = 0
    email: int = 0
    phone_available: bool = True

    def __post_init__(self) -> None:
        for name in ("phone", "card", "iban", "password_field",
                     "id_card", "passport", "address", "email"):
            value = getattr(self, name)
            if type(value) is not int or not 0 <= value <= 100_000_000:
                raise ValueError(f"PrivacyReport.{name} 须为非负整数")
        if type(self.phone_available) is not bool:
            raise ValueError("PrivacyReport.phone_available 须为真 bool")

    def _validate(self) -> None:
        # Frozen is not tamper-proof (object.__setattr__): re-judge.
        self.__post_init__()

    @property
    def total(self) -> int:
        self._validate()
        return (self.phone + self.card + self.iban
                + self.password_field + self.id_card + self.passport
                + self.address + self.email)

    def as_dict(self) -> Dict[str, object]:
        self._validate()
        return {
            "phone": self.phone,
            "card": self.card,
            "iban": self.iban,
            "password_field": self.password_field,
            "id_card": self.id_card,
            "passport": self.passport,
            "address": self.address,
            "email": self.email,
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

    顺序：密码字段 → 标注账号/电话 → IBAN → 银行卡 → 电话引擎 →
    PII/密钥/邮箱（redaction 唯一权威合流）。先遮长结构，
    避免卡号被电话判定切碎。
    """
    # Cap is a work bound, not just memory: the PII authority runs
    # many regex passes, 1M chars took ~24s. Over-cap reads blank
    # (fail-closed), never unmasked; lines are blocked under it.
    if type(text) is not str or not text or len(text) > 65_536:
        # 非 exact 文本/超界读空，绝不 str() 化或无界扫描带原文出去。
        return "", PrivacyReport(phone_available=phone_detection_available())
    out = text
    counts = {"phone": 0, "card": 0, "iban": 0, "password_field": 0}

    def _sub_password(m: "re.Match[str]") -> str:
        counts["password_field"] += 1
        return m.group(1) + PASSWORD_PLACEHOLDER

    out = _PASSWORD_FIELD.sub(_sub_password, out)
    out = _PASSWORD_BARE.sub(_sub_password, out)

    def _sub_account(m: "re.Match[str]") -> str:
        counts["card"] += 1
        return m.group(1) + CARD_PLACEHOLDER

    out = _LABELLED_ACCOUNT.sub(_sub_account, out)

    def _sub_phone_label(m: "re.Match[str]") -> str:
        counts["phone"] += 1
        return m.group(1) + PHONE_PLACEHOLDER

    out = _LABELLED_PHONE.sub(_sub_phone_label, out)

    spans = find_valid_ibans(out)
    if spans:
        counts["iban"] = len(spans)
        pieces: List[str] = []
        cursor = 0
        for start, end in spans:
            pieces.append(out[cursor:start])
            pieces.append(IBAN_PLACEHOLDER)
            cursor = end
        pieces.append(out[cursor:])
        out = "".join(pieces)

    def _sub_card(m: "re.Match[str]") -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn_ok(digits):
            counts["card"] += 1
            return CARD_PLACEHOLDER
        return m.group(0)

    out = _CARD_CANDIDATE.sub(_sub_card, out)
    out, phone_count, phone_available = _mask_phones(out)
    counts["phone"] += phone_count
    # PII 合流：身份证/护照/地址/国内电话/点分隔卡号此前全漏
    # （只接了 redact_text 密钥层）；计数并入同一报告。
    out, pii = redact_pii_with_report(out)
    counts["phone"] += pii.get("phone", 0)
    counts["card"] += pii.get("bank_card", 0)
    return out, PrivacyReport(
        phone=counts["phone"],
        card=counts["card"],
        iban=counts["iban"],
        password_field=counts["password_field"],
        id_card=pii.get("id_card", 0),
        passport=pii.get("passport", 0),
        address=pii.get("address", 0),
        email=pii.get("email", 0),
        phone_available=phone_available,
    )


def mask_sensitive_lines(lines) -> Tuple[List[str], PrivacyReport]:
    """逐行遮蔽 OCR 行，敏感串跨行拆分同判（ocr-check）。

    旧口径逐行 ``mask_sensitive_text``：标签一行、值下一行，
    卡号/身份证/IBAN 拆两行，地址折行，邮箱 @ 分行全漏。
    现把全部行拼成一段文本走同一唯一权威遮蔽，再按行对齐
    回填：未受影响行原样回自己位置（box 不串位），跨行敏感
    占位符落首行、续行读空。非文本行读空不 repr；行本体
    形状垃圾（str/bytes/dict/None）读空表。
    """
    if type(lines) not in (list, tuple):
        return [], PrivacyReport(
            phone_available=phone_detection_available())
    raw = [line if type(line) is str else "" for line in lines[:100_000]]
    if not raw:
        return [], PrivacyReport(
            phone_available=phone_detection_available())
    # Chunked joint masking: difflib alignment is quadratic on a
    # whole page of repeated lines (8000 lines took ~16s); blocks of
    # 500 keep cross-line masking inside a block and linear total
    # work. Lines past the cap read blank, never unmasked.
    out = [""] * len(lines)
    totals = {"phone": 0, "card": 0, "iban": 0, "password_field": 0,
              "id_card": 0, "passport": 0, "address": 0, "email": 0}
    phone_available = True
    blocks = []
    start = 0
    while start < len(raw):
        end = start
        chars = 0
        while end < len(raw) and end - start < 500 \
                and chars + len(raw[end]) + 1 <= 60_000:
            chars += len(raw[end]) + 1
            end += 1
        if end == start:  # single over-cap line: blank via mask cap
            end = start + 1
        blocks.append((start, raw[start:end]))
        start = end
    for base, block in blocks:
        joined = "\n".join(block)
        masked, report = mask_sensitive_text(joined)
        phone_available = phone_available and report.phone_available
        for key in totals:
            totals[key] += getattr(report, key)
        if masked == joined:
            out[base:base + len(block)] = block
            continue
        masked_lines = masked.split("\n")
        matcher = difflib.SequenceMatcher(
            None, block, masked_lines, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                out[base + i1:base + i2] = masked_lines[j1:j2]
            elif tag in ("replace", "insert"):
                slots = list(range(base + i1, base + i2))
                for k, mline in enumerate(masked_lines[j1:j2]):
                    if k < len(slots):
                        out[slots[k]] = mline
                    elif slots:
                        out[slots[-1]] = (
                            out[slots[-1]] + " " + mline).strip()
                    elif base + i1 > 0:
                        prev = base + i1 - 1
                        out[prev] = (out[prev] + " " + mline).strip()
                    else:
                        out[0] = mline
            # delete：续行已被占位符吃掉，读空
    return out, PrivacyReport(phone_available=phone_available, **totals)


def contains_sensitive(text: str) -> bool:
    """文本是否含屏幕敏感信息（遮蔽计数 > 0 或密钥自检命中）。"""
    if text is None or (type(text) is str and text == ""):
        return False
    if type(text) is not str:
        # 不可扫描读有（与 contains_secret 同口径），不静默放行。
        return True
    masked, report = mask_sensitive_text(text)
    return report.total > 0 or masked != text


_MAX_IMAGE_BYTES = 20 * 1024 * 1024
_MAX_IMAGE_PIXELS = 40_000_000
_MAX_REGIONS = 10_000


def mask_image_regions(
    image_bytes: bytes,
    regions: Sequence[Sequence[float]],
    *,
    fill: Tuple[int, int, int] = (0, 0, 0),
) -> bytes:
    """把图像指定区域黑块遮蔽后返回 PNG 字节（Pillow 唯一权威）。

    ``regions`` 每项为 (x0, y0, x1, y1) 显示坐标像素（EXIF
    方向先摆正再遮，与 OCR 解码同口径）；越界裁剪、小数坐标
    向外扩整像素。形状垃圾（非字节图、区域非四实数、NaN/Inf、
    bool、填充色越界、超大小/像素门）一律抛 ValueError
    fail-closed，绝不跳过坏区域后回一张仍露敏感区的图
    （screen-check 2026-12-26 前坏区域静默跳过/崩 TypeError）。
    输出 PNG 重编码不带 EXIF/元数据。
    """
    if type(image_bytes) not in (bytes, bytearray, memoryview):
        raise ValueError("图片须为字节，无法遮蔽，已拒绝回原图。")
    data = bytes(image_bytes)
    if not data or len(data) > _MAX_IMAGE_BYTES:
        raise ValueError("图片为空或超过大小上限，无法遮蔽，已拒绝回原图。")
    if (type(fill) not in (tuple, list) or len(fill) != 3
            or any(type(v) is not int or not 0 <= v <= 255 for v in fill)):
        raise ValueError("遮蔽填充色须为 0-255 三整数。")
    if type(regions) not in (list, tuple):
        raise ValueError("遮蔽区域须为坐标序列。")
    region_list = list(regions)
    if len(region_list) > _MAX_REGIONS:
        raise ValueError("遮蔽区域过多，已拒绝。")
    boxes = []
    for region in region_list:
        if type(region) not in (list, tuple):
            raise ValueError("遮蔽区域每项须为四实数坐标。")
        values = list(region)
        if len(values) != 4 or any(
                type(v) not in (int, float) or not math.isfinite(v)
                for v in values):
            raise ValueError("遮蔽区域每项须为四有限实数坐标。")
        boxes.append(tuple(float(v) for v in values))

    from PIL import Image, ImageDraw, ImageOps

    try:
        with Image.open(io.BytesIO(data)) as opened:
            if opened.width * opened.height > _MAX_IMAGE_PIXELS:
                raise ValueError(
                    "图片像素超过上限，无法遮蔽，已拒绝回原图。")
            transposed = ImageOps.exif_transpose(opened)
            rgba = transposed.convert("RGBA")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("图片打不开，无法遮蔽，已拒绝回原图。") from exc
    # 透明像素底下藏的 RGB 也不能骑行：先合成到黑底再遮。
    image = Image.new("RGB", rgba.size, (0, 0, 0))
    image.paste(rgba, mask=rgba.split()[3])
    draw = ImageDraw.Draw(image)
    width, height = image.size
    for x0, y0, x1, y1 in boxes:
        box = (
            max(0, math.floor(min(x0, x1))),
            max(0, math.floor(min(y0, y1))),
            min(width, math.ceil(max(x0, x1))),
            min(height, math.ceil(max(y0, y1))),
        )
        if box[2] > box[0] and box[3] > box[1]:
            # PIL rectangle 含端点：右/下减一才是 [x0,x1) 语义，
            # 向外扩整后边缘像素全遮。
            draw.rectangle(
                (box[0], box[1], box[2] - 1, box[3] - 1),
                fill=tuple(fill))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def screen_privacy_status() -> Dict[str, object]:
    """前端状态面：遮蔽能力如实分档，不假装可用。"""
    phone = phone_detection_available()
    try:
        import PIL  # noqa: F401

        image_masking = True
    except Exception:
        image_masking = False
    return {
        "available": True,
        "phone_detection": phone,
        "image_masking": image_masking,
        "categories": ["password_field", "iban", "card", "phone",
                       "id_card", "passport", "address", "secret",
                       "email"],
        "note": (
            "屏幕隐私区已开启：密码/银行卡/IBAN/电话/身份证/护照/"
            "地址/密钥/邮箱在 OCR 与读图前自动遮蔽。"
            if phone
            else "屏幕隐私区部分可用：电话判定引擎未装，"
                 "标注电话与国内电话照常遮蔽，其余类别照常遮蔽。"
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
    "mask_sensitive_lines",
    "mask_sensitive_text",
    "phone_detection_available",
    "screen_privacy_status",
]
