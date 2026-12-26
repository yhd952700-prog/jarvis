"""扫描面形状判定唯一权威（scan-check 2026-12-26）。

leak_scan 规则本体、upload_scan TS 判定、intel 编排判定不重做；
本模块只判形状：不可扫描内容 fail-closed、占位符不得夹带真秘密、
命中/剔除清单清洗防注入、上传字节/成员名事实、intel 输入与载荷形状。
"""
from __future__ import annotations
import re
from pathlib import Path

_CTRL = re.compile(r"[\x00-\x1f\x7f]+")
_PLACEHOLDER = re.compile(
    r"(?i)^(?:your|example|placeholder|redacted|masked|insert|enter|"
    r"replace|todo|xxx+|api[-_ ]?key|access[-_ ]?token|secret|token|key)"
    r"(?:[-_ ][a-z0-9]+)*$")


def single_line(value, limit=512):
    if not isinstance(value, str):
        return ""
    return _CTRL.sub(" ", value).strip()[:limit]


def count_or_zero(value, cap=10**9):
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(max(value, 0), cap)


def text_for_scan(value):
    """str 原样；bytes 类按 latin-1 解（ASCII 秘密不丢）；其余 None=不可扫描。"""
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode("latin-1")
    return None


def benign_value(value, benign_words):
    """状态词/纯占位符才良性；***真秘密、<真秘密> 不是占位符。"""
    if not isinstance(value, str):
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
    if not isinstance(hits, dict):
        return {}
    out = {}
    for label, count in list(hits.items())[:1000]:
        name = single_line(label, 128)
        n = count_or_zero(count)
        if name and n:
            out[name] = out.get(name, 0) + n
    return out


def omitted_clean(omitted):
    if isinstance(omitted, (str, bytes, dict)) or omitted is None:
        return []
    try:
        items = list(omitted)
    except TypeError:
        return []
    out = []
    for item in items[:10000]:
        if not isinstance(item, dict):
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
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    raise ValueError("scan_bytes requires bytes")


def bad_member_name(name):
    if not isinstance(name, str) or not name or _CTRL.search(name):
        return True
    norm = name.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return True
    return ".." in norm.split("/")


def repo_urls_clean(repo_urls, cap=1000):
    """裸串是一个 URL；去重保序；非字符串项保留为无效记录名（有界单行）。"""
    if isinstance(repo_urls, (str, bytes)):
        items = [repo_urls]
    elif repo_urls is None:
        items = []
    else:
        try:
            items = list(repo_urls)
        except TypeError:
            items = [repo_urls]
    out, seen = [], set()
    for item in items[:cap]:
        text = item.decode("utf-8", "replace") if isinstance(item, bytes) else item
        key = text.strip() if isinstance(text, str) else repr(type(text))
        if isinstance(text, str):
            if not text.strip() or key in seen:
                continue
            seen.add(key)
            out.append(text.strip())
        else:
            out.append(single_line(str(text), 200) or "invalid")
    return out


def payload_text(value, limit=2000):
    text = single_line(value, limit) if isinstance(value, str) else ""
    return text or None


def payload_stars(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return min(value, 10**9)


def payload_topics(value):
    if not isinstance(value, list):
        return []
    return [t for t in (single_line(x, 100) for x in value[:50]) if t]


def path_or_none(value):
    if value is None:
        return None
    if isinstance(value, (str, Path)) and str(value).strip():
        return Path(value)
    raise ValueError("path must be str or Path")


__all__ = ["bad_member_name", "benign_value", "count_or_zero",
           "hits_clean", "member_basename", "omitted_clean",
           "path_or_none", "payload_stars", "payload_text",
           "payload_topics", "repo_urls_clean", "single_line",
           "text_for_scan", "upload_bytes"]
