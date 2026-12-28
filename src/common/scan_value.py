"""扫描面形状判定唯一权威（scan-check 2026-12-26）。

leak_scan 规则本体、upload_scan TS 判定、intel 编排判定不重做；
本模块只判形状：不可扫描内容 fail-closed、占位符不得夹带真秘密、
命中/剔除清单清洗防注入、上传字节/成员名事实、intel 输入与载荷形状。
"""
from __future__ import annotations
import itertools
import re
import unicodedata
from pathlib import Path, PosixPath, WindowsPath

from src.common.session_value import secret_shaped_text

_CTRL = re.compile(r"[\x00-\x1f\x7f]+")
_PLACEHOLDER = re.compile(
    r"(?i)^(?:your|example|placeholder|redacted|masked|insert|enter|"
    r"replace|todo|xxx+|api[-_ ]?key|access[-_ ]?token|secret|token|key)"
    r"(?:[-_ ][a-z0-9]+)*$")


def _judged_limit(limit, maximum=100000):
    return limit if type(limit) is int and 1 <= limit <= maximum else None


def single_line(value, limit=512):
    """Bounded single-line display text; secret shape reads empty.

    Work is windowed before the regex (a multi-MB string was fully
    scanned to keep 10 chars) and Cf/Cs/Zl/Zp never ride display
    (intel-check-c).
    """
    limit = _judged_limit(limit)
    if limit is None or type(value) is not str:
        return ""
    window = value[:limit + 4096]
    text = _CTRL.sub(" ", window)
    text = "".join(c for c in text
                   if unicodedata.category(c) not in ("Cf", "Cs", "Zl", "Zp"))
    text = text.strip()[:limit]
    return "" if secret_shaped_text(text) else text


def count_or_zero(value, cap=10**9):
    if type(cap) is not int or not 0 <= cap <= 10**12:
        return 0
    if type(value) is not int:
        return 0
    return min(max(value, 0), cap)


def text_for_scan(value):
    """str 原样；bytes 类按 latin-1 解（ASCII 秘密不丢）；其余 None=不可扫描。"""
    if type(value) is str:
        return value
    if type(value) in (bytes, bytearray, memoryview):
        return bytes(value).decode("latin-1")
    return None


def benign_value(value, benign_words):
    """状态词/纯占位符才良性；***真秘密、<真秘密> 不是占位符。"""
    if type(benign_words) not in (set, frozenset, list, tuple) \
            or len(benign_words) > 10000:
        return False
    if type(value) is not str or len(value) > 4096:
        return False
    text = value.strip().strip("\"'").strip()
    low = text.lower()
    if not text or low in benign_words:
        return True
    if set(text) <= set("*<>-_"):
        return True
    if low in ("***redacted***", "[redacted]", "(redacted)"):
        return True
    if text.startswith("<") and text.endswith(">"):
        return bool(_PLACEHOLDER.match(text[1:-1].strip()))
    return False


def hits_clean(hits):
    if type(hits) is not dict:
        return {}
    out = {}
    for label, count in itertools.islice(hits.items(), 1000):
        name = single_line(label, 128)
        n = count_or_zero(count)
        if name and n:
            out[name] = out.get(name, 0) + n
    return out


def omitted_clean(omitted):
    if type(omitted) not in (list, tuple):
        return []
    out = []
    for item in omitted[:10000]:
        if type(item) is not dict:
            continue
        name = single_line(item.get("name")) or "unnamed"
        hits = hits_clean(item.get("hits"))
        total = count_or_zero(item.get("total")) or sum(hits.values())
        out.append({"name": name, "hits": hits, "total": total})
    return out


def member_basename(name):
    text = single_line(name).replace("\\", "/")
    base = text.rsplit("/", 1)[-1].strip()
    return base or "unnamed.log"


def upload_bytes(data):
    if type(data) in (bytes, bytearray, memoryview):
        return bytes(data)
    raise ValueError("scan_bytes requires bytes")


def bad_member_name(name):
    if type(name) is not str or not name or _CTRL.search(name):
        return True
    norm = name.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return True
    return ".." in norm.split("/")


def repo_urls_clean(repo_urls, cap=1000):
    """裸串是一个 URL；去重保序；非字符串项读 invalid（绝不 repr 骑行）。

    Secret-shaped / over-long / unsafe items also read a single
    deduped ``invalid`` -- they previously rode into the store and
    report verbatim, once per duplicate (intel-check-c).
    """
    if type(cap) is not int or not 0 <= cap <= 10000:
        return []
    if type(repo_urls) in (str, bytes):
        items = [repo_urls]
    elif type(repo_urls) in (list, tuple):
        items = repo_urls
    elif repo_urls is None:
        items = []
    else:
        items = [repo_urls]
    out, seen = [], set()
    for item in items[:cap]:
        text = item.decode("utf-8", "replace") if type(item) is bytes else item
        if type(text) is str and len(text) <= 500:
            key = text.strip()
            if key and not secret_shaped_text(key) and not any(
                    unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp")
                    for c in key):
                if key in seen:
                    continue
                seen.add(key)
                out.append(key)
                continue
            if not key:
                continue
        if "invalid" not in seen:
            seen.add("invalid")
            out.append("invalid")
    return out


def payload_text(value, limit=2000):
    text = single_line(value, limit) if type(value) is str else ""
    return text or None


def payload_stars(value):
    if type(value) is not int or value < 0:
        return None
    return min(value, 10**9)


def payload_topics(value):
    if type(value) is not list:
        return []
    out = []
    for topic in value[:50]:
        text = single_line(topic, 100)
        if text and text not in out:
            out.append(text)
    return out


def path_or_none(value):
    if value is None:
        return None
    if type(value) is str and value.strip() and len(value) <= 4096 \
            and not secret_shaped_text(value) and not any(
                unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp")
                for c in value):
        return Path(value)
    if type(value) in (Path, PosixPath, WindowsPath):
        text = str(value)
        if text.strip() and len(text) <= 4096 \
                and not secret_shaped_text(text):
            return Path(value)
    raise ValueError("path must be str or Path")


__all__ = ["bad_member_name", "benign_value", "count_or_zero",
           "hits_clean", "member_basename", "omitted_clean",
           "path_or_none", "payload_stars", "payload_text",
           "payload_topics", "repo_urls_clean", "single_line",
           "text_for_scan", "upload_bytes"]
