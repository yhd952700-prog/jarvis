"""扫描面形状判定唯一权威（scan-check 2026-12-26）。

leak_scan 规则本体、upload_scan TS 判定、intel 编排判定不重做；
本模块只判形状：不可扫描内容 fail-closed、占位符不得夹带真秘密、
命中/剔除清单清洗防注入、上传字节/成员名事实、intel 输入与载荷形状。
"""
from __future__ import annotations

from src.common.policy_value import WINDOWS_RESERVED_STEMS_LOWER, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import PATH_SEPARATOR_PREFIXES

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import clamped_int_or_none
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES
import html
import itertools
import re
import unicodedata
from urllib.parse import unquote_to_bytes
from pathlib import Path, PosixPath, WindowsPath

from src.common.session_value import secret_shaped_text

_CTRL = re.compile(r"[\x00-\x1f\x7f]+")
_PLACEHOLDER = re.compile(
    r"(?i)^(?:your|example|placeholder|redacted|masked|insert|enter|"
    r"replace|todo|xxx+|api[-_ ]?key|access[-_ ]?token|secret|token|key)"
    r"(?:[-_ ][a-z0-9]+)*$")


def _judged_limit(limit, maximum=100000):
    if type(maximum) is not int:
        return None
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
                   if unicodedata.category(c) not in FORMAT_SURROGATE_SEPARATOR_CATEGORIES)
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
    if secret_shaped_text(text):
        return False
    low = text.lower()
    from src.common.policy_value import exact_str_member
    if not text or exact_str_member(low, benign_words):
        return True
    if set(text) <= set("*<>-_"):
        return True
    if low in ("***redacted***", "[redacted]", "(redacted)"):
        return True
    if text.startswith("<") and text.endswith(">"):
        inner = text[1:-1].strip()
        if any(len(t) > 16 for t in re.split(r"[^A-Za-z0-9]+", inner)):
            return False
        return bool(_PLACEHOLDER.match(inner))
    return False


def hits_clean(hits):
    if type(hits) is not dict:
        return {}
    out = {}
    for label, count in itertools.islice(hits.items(), 100000):
        name = unicodedata.normalize(
            "NFKC", single_line(label, 128)).casefold()
        n = count_or_zero(count)
        if name and n:
            if name not in out and len(out) >= 1000:
                continue
            out[name] = out.get(name, 0) + n
    return out


def omitted_clean(omitted):
    if type(omitted) not in (list, tuple):
        return []
    out, by_name = [], {}
    for item in itertools.islice(iter(omitted), 100000):
        if type(item) is not dict:
            continue
        name = single_line(item.get("name")) or "unnamed"
        hits = hits_clean(item.get("hits"))
        total = max(count_or_zero(item.get("total")), sum(hits.values()))
        row = by_name.get(name)
        if row is None:
            if len(out) >= 10000:
                continue
            row = {"name": name, "hits": {}, "total": 0}
            by_name[name] = row
            out.append(row)
        for label, n in hits.items():
            row["hits"][label] = row["hits"].get(label, 0) + n
        row["total"] = max(row["total"] + total, sum(row["hits"].values()))
    return out


_VARIANT_DOT = dict.fromkeys(map(ord, "\u2024\u3002\u00b7\u30fb\u2022\u2219\u22c5"), ".")
_VARIANT_SLASH = dict.fromkeys(map(ord, "\u2044\u2215\u29f5\uff3c"), "/")


def _decoded_member_text(name):
    """Entity/percent-decode (bounded, repeated) + NFKC/variant fold.

    Returns None on overlong UTF-8 percent bytes (%c0%ae) -- a classic
    traversal spelling no decoder may read as a plain name.
    """
    text = name
    for _ in range(3):
        decoded = html.unescape(text)
        if "%" in decoded:
            raw = unquote_to_bytes(decoded)
            if any(0xC0 <= b <= 0xC1 for b in raw):
                return None
            decoded = raw.decode("utf-8", "replace")
        if decoded == text:
            break
        text = decoded
    text = unicodedata.normalize("NFKC", text)
    return text.translate(_VARIANT_DOT).translate(_VARIANT_SLASH)


def member_basename(name):
    text = single_line(name).replace("\\", "/")
    decoded = _decoded_member_text(text)
    if decoded is not None:
        text = decoded.replace("\\", "/")
    base = text.rsplit("/", 1)[-1].strip()
    base = base.split(":", 1)[0].strip().rstrip(". ")
    return base or "unnamed.log"


def upload_bytes(data):
    if type(data) in (bytes, bytearray, memoryview):
        return bytes(data)
    raise ValueError("scan_bytes requires bytes")


_DEVICE = WINDOWS_RESERVED_STEMS_LOWER


def bad_member_name(name):
    if type(name) is not str or not name or _CTRL.search(name):
        return True
    if any(unicodedata.category(c) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES
           for c in name):
        return True
    decoded = _decoded_member_text(name)
    if decoded is None:
        return True
    norm = decoded.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return True
    for segment in norm.split("/"):
        if not segment:
            continue
        if ":" in segment:  # NTFS alternate data stream
            return True
        core = segment.split(";", 1)[0]
        if core != segment and core.strip(". ") == "" and "." in core:
            return True
        if segment != segment.rstrip(". "):
            return True
        stem = segment.split(".", 1)[0].strip().casefold()
        if stem in _DEVICE:
            return True
        if segment.strip(". ") == "" and segment.count(".") >= 2:
            return True
        if core == "..":
            return True
    return False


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
    for item in itertools.islice(iter(items), 100000):
        if len(out) >= cap:
            break
        text = item.decode("utf-8", "replace") if type(item) is bytes else item
        if type(text) is str and len(text) <= 500:
            key = text.strip()
            scheme_view = html.unescape(key)
            scheme_view = "".join(
                c for c in scheme_view
                if unicodedata.category(c) not in CONTROL_FORMAT_SURROGATE_CATEGORIES)
            if key and re.match(
                    r"(?i)(?:https?://[^\s/]+(?:/\S*)?"
                    r"|[\w.-]+/[\w.-]+)$", scheme_view) \
                    and not secret_shaped_text(key) and not any(
                    unicodedata.category(c) in UNSAFE_TEXT_CATEGORIES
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
    return clamped_int_or_none(value, 0, 10**9)


def payload_topics(value):
    if type(value) is not list:
        return []
    out = []
    for topic in itertools.islice(iter(value), 100000):
        if len(out) >= 50:
            break
        text = single_line(topic, 100)
        if text and text not in out:
            out.append(text)
    return out


def path_or_none(value):
    if value is None:
        return None
    if type(value) is str and value.strip() and len(value) <= 4096 \
            and not secret_shaped_text(value) and not any(
                unicodedata.category(c) in UNSAFE_TEXT_CATEGORIES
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
           "text_for_scan", "upload_bytes",
           "judged_leak_suppression", "leak_finding_may_suppress"]


_FINGERPRINT = re.compile(
    r"^([0-9a-f]{7,64}):([^:\s][^:]*):([a-z0-9][a-z0-9_-]*):([1-9][0-9]*)$")


def _exact_fingerprint(value):
    """gitleaks-style commit:path:rule:line, exact only, never blanket."""
    if type(value) is not str or len(value) > 1024:
        return None
    match = _FINGERPRINT.match(value)
    if not match:
        return None
    path = match.group(2)
    if path.startswith(PATH_SEPARATOR_PREFIXES) or ".." in path.split("/") \
            or "*" in path:
        return None
    return value


def judged_leak_suppression(fingerprint, baseline, owner_approved, source):
    """Baseline suppression judgement (gitleaks audit 2026-12-29).

    A known leak finding may be suppressed only by its exact
    fingerprint (commit:path:rule:line) present in a baseline the
    owner approved.  Inline ``gitleaks:allow`` comments and blanket
    path/regex allowlists never suppress on their own -- a comment
    anyone can add must not silence a real secret.  A finding absent
    from the baseline is new and always reported.  Garbage reads
    None and never suppresses.
    """
    exact = _exact_fingerprint(fingerprint)
    if exact is None or type(baseline) not in (list, tuple) \
            or len(baseline) > 100000 or type(source) is not str:
        return None
    entries = [_exact_fingerprint(item) for item in baseline]
    if any(item is None for item in entries):
        return None
    if source == "inline_allow":
        return "refuse_inline_allow"
    if source != "baseline":
        return "refuse_blanket_allowlist"
    if owner_approved is not True:
        return "refuse_no_owner_approval"
    return "suppress_baseline" if exact in entries else "report_new"


def leak_finding_may_suppress(fingerprint, baseline, owner_approved, source):
    return judged_leak_suppression(
        fingerprint, baseline, owner_approved, source) == "suppress_baseline"
