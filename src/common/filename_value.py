"""文件名形状判定唯一权威（filename-check 20261226）。

sanitize-check 已覆盖 safe_name/input_sanitizer 清洗面；本模块管其余
文件名面共用判定：单分量名（无分隔符/Windows 非法字符/控制字符/
保留名/尾点尾空格/超 255 字节）、下载名清洗、生成名、下载头编码。
容器/bytes/bool 绝不 str() repr 骑行，文本判定委托 sanitize_value。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS

import re
import secrets
from typing import Any, Iterable, Optional

from src.common.sanitize_value import judged_text, windows_reserved

_ILLEGAL = frozenset('<>:"|?*')
_EXT_RE = re.compile(r"^\.[a-z0-9]{1,10}$")
_PREFIX_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _bad_char(ch: str) -> bool:
    # Lone surrogates (JSON "\ud800") are not encodable UTF-8:
    # reject/strip like control chars instead of crashing encode()
    # (ci-other-cluster-b19).
    return (ch in _ILLEGAL or ord(ch) < 32 or ord(ch) == 127
            or 0xD800 <= ord(ch) <= 0xDFFF)


def single_component_name(value: Any) -> Optional[str]:
    """合法单分量文件名原样返回；坏形状/分隔符/非法字符/保留名/
    尾点尾空格/超长一律 None（调用方按各自错误口径拒绝）。"""
    text = judged_text(value)
    if not text or text in DOT_SEGMENTS:
        return None
    if "/" in text or "\\" in text:
        return None
    if text != text.rstrip(". "):
        return None
    if any(_bad_char(ch) for ch in text):
        return None
    if len(text.encode("utf-8")) > 255:
        return None
    if windows_reserved(text):
        return None
    return text


def cap_filename(name: str, max_bytes: int = 255) -> str:
    """按字节上限截断，短扩展名保留。"""
    if not isinstance(name, str):
        return ""
    name = str.__str__(name).encode("utf-8", "ignore").decode("utf-8")
    if type(max_bytes) is not int:
        max_bytes = 255
    if len(name.encode("utf-8")) <= max_bytes:
        return name
    stem, dot, ext = name.rpartition(".")
    suffix = f".{ext}" if dot and 0 < len(ext) <= 10 else ""
    keep = max_bytes - len(suffix.encode("utf-8"))
    stem = (stem if suffix else name).encode("utf-8")[:keep]
    return stem.decode("utf-8", errors="ignore").rstrip(". ") + suffix


def clean_download_name(value: Any, fallback: str = "download") -> str:
    """浏览器建议下载名清洗：只取 basename、去非法/控制字符、
    剥尾点尾空格、保留名加前缀、字节封顶；坏形状读 fallback。"""
    text = judged_text(value)
    if not text:
        return fallback
    base = text.replace("\\", "/").rsplit("/", 1)[-1].strip()
    base = "".join(ch for ch in base if not _bad_char(ch)).rstrip(". ")
    if not base or base in DOT_SEGMENTS:
        return fallback
    if windows_reserved(base):
        base = "_" + base
    return cap_filename(base) or fallback


def generated_filename(original: Any, prefix: Any,
                       dangerous_extensions: Iterable[str]) -> str:
    """随机生成名：prefix 只留安全字符（穿越/容器读 upload），
    扩展名只认短字母数字后缀，危险后缀改 .txt，畸形后缀丢弃。"""
    text = judged_text(original) or ""
    _, dot, ext = text.rpartition(".")
    ext = f".{ext.lower()}" if dot and ext else ""
    if ext and not _EXT_RE.match(ext):
        ext = ""
    # Bounded scan (ci-check-cluster-a28): an unbounded/infinite
    # dangerous iterable hung, an evil __str__ item crashed, and
    # a bare ".exe" string split per character so the dangerous
    # extension never matched and rode through. Scan at most
    # 1000 exact strings; a bare string is one extension; a
    # scan that raises drops the extension (fail-closed).
    from itertools import islice

    if type(dangerous_extensions) is str:
        dangerous_extensions = [dangerous_extensions]
    try:
        dangerous = {str.__getitem__(item, slice(None)).lower()
                     for item in islice(dangerous_extensions, 1000)
                     if isinstance(item, str)}
    except Exception:
        dangerous = None
    if ext and (dangerous is None or ext in dangerous):
        ext = ".txt"
    clean_prefix = _PREFIX_RE.sub(
        "-", judged_text(prefix) or "").strip("-_")[:32] or "upload"
    return f"{clean_prefix}_{secrets.token_hex(16)}{ext}"


def disposition_attachment(filename: Any) -> str:
    """Content-Disposition 头：引号/CRLF/控制/非 ASCII 百分号编码，
    坏形状读 download，绝不头注入。"""
    text = judged_text(filename) or "download"
    encoded = "".join(
        ch if 32 <= ord(ch) < 127 and ch not in '"%' else
        "".join(f"%{byte:02X}" for byte in ch.encode("utf-8", "replace"))
        for ch in text)
    return f'attachment; filename="{encoded or "download"}"'
