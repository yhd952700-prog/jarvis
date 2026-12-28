"""链形状判定唯一权威（chain-check 20261226 + b 20261227）。

哈希链与委派链的声明字段来自盘上/调用方可改坏的输入：
算法名/版本标签容器绝不让判定崩（unhashable）、数据非
bytes 绝不进哈希、期望摘要容器绝不骑行、记录字典含
NaN/Infinity 绝不建出非法 JSON 的链、链本体裸串绝不逐字
拆、委派链裸串是一个 id 不是逐字链、容器 id 绝不 str()
repr 落盘、暂停旗标 ``"false"`` 绝不真值读成已暂停。

续批 b（影子/隐形/一致性残留）：全角/同形/零宽/填充拼写
是规范 id 旁的第二身份，绕委派环/自派/跨 Space 相等判定；
保留拼写与 secret 形照作 id、goal/error 文本照呈现 secret；
摘要尾换行照作 prev_hash 第二拼写；evil str 子类 strip
伪造算法/id、evil dict items 钩子崩记录判定；共享 DAG
无界展开挂死、-0.0 与 0.0 规范形不一致、非字符与影子
重复键照进记录。现 exact 类型、NFKC 一身份、影子折叠
委托 principal_names.shadow_fold_text、secret 判定委托
session_value.secret_shaped_text，不另立副本；通用旗标
判定委托 upgrade_value。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from typing import Any, List, Optional, Tuple

from src.common.upgrade_value import judged_flag

__all__ = [
    "judged_alg", "judged_bytes", "judged_chain_ids", "judged_digest",
    "judged_id", "judged_paused", "judged_record_dict", "judged_text",
    "judged_version", "record_canonical", "canonical_dict_text",
]

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_ID_MAX = 200
_RAW_PAD = 4096
_CHAIN_SCAN = 10000
_RECORD_NODES = 20000
_RECORD_CHARS = 262144
_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")
_RESERVED = frozenset({"global_legacy", "__unassigned__"})
_RESERVED_PREFIXES = ("role:", "principal:", "human:")


def _exact_text(value: Any, raw_cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > raw_cap:
        return None
    return value


def _unsafe(char: str) -> bool:
    code = ord(char)
    if char in _FILLERS or code == 0x034F \
            or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE \
            or 0xE0000 <= code <= 0xE007F \
            or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        return True
    return unicodedata.category(char) in ("Cc", "Cs", "Cf", "Zl", "Zp")


def _secret(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    compact = "".join(ch for ch in text
                      if ch not in " \t\r\n/|:.\u00a0_-")
    return compact != text and secret_shaped_text(compact)


def _reserved(text: str) -> bool:
    from src.common.principal_names import shadow_fold_text
    squashed = "".join(shadow_fold_text(text).split())
    return squashed in _RESERVED or squashed.startswith(
        _RESERVED_PREFIXES)


def _mixed_lookalike(text: str) -> bool:
    scripts = set()
    for char in text:
        if not char.isalpha():
            continue
        name = unicodedata.name(char, "")
        for script in ("LATIN", "CYRILLIC", "GREEK"):
            if name.startswith(script):
                scripts.add(script)
    return "LATIN" in scripts and len(scripts) > 1


def judged_alg(value: Any, known: Any) -> Optional[str]:
    text = _exact_text(value, 128)
    if text is None:
        return None
    text = text.strip()
    return text if text in known else None


def judged_version(value: Any, known: Any) -> Optional[str]:
    return judged_alg(value, known)


def judged_bytes(value: Any) -> Optional[bytes]:
    if type(value) in (bytes, bytearray, memoryview):
        return bytes(value)
    return None


def judged_digest(value: Any) -> Optional[str]:
    text = _exact_text(value, 128)
    if text is None:
        return None
    return text if _DIGEST_RE.fullmatch(text) else None


def _normalize_record(value: Any, depth: int,
                      budget: List[int]) -> Tuple[bool, Any]:
    """有限 JSON 规范副本：exact 类型、节点/字符预算、-0.0 归一。

    共享 DAG 按展开计数，预算内即拒，绝不无界展开挂死；
    影子重复键（折叠同名）与非字符/隐形键整份拒绝。
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        return (False, None)
    if value is None or type(value) is bool:
        return (True, value)
    if type(value) is int:
        return (value.bit_length() <= 64, value)
    if type(value) is float:
        if not math.isfinite(value):
            return (False, None)
        return (True, 0.0 if value == 0 else value)
    if type(value) is str:
        budget[1] -= len(value)
        if budget[1] < 0 or any(_unsafe(ch) for ch in value
                                if ch not in "\n\t\r\u200c\u200d"
                                and not 0xFE00 <= ord(ch) <= 0xFE0F):
            return (False, None)
        return (True, value)
    if type(value) in (list, tuple):
        out = []
        for item in value:
            ok, normalized = _normalize_record(item, depth + 1, budget)
            if not ok:
                return (False, None)
            out.append(normalized)
        return (True, out)
    if type(value) is dict:
        from src.common.principal_names import shadow_fold_text
        out = {}
        seen = set()
        for key, item in value.items():
            if type(key) is not str or len(key) > 512 \
                    or any(_unsafe(ch) for ch in key):
                return (False, None)
            folded = "".join(shadow_fold_text(key).split())
            if folded in seen:
                return (False, None)
            seen.add(folded)
            budget[1] -= len(key)
            if budget[1] < 0:
                return (False, None)
            ok, normalized = _normalize_record(item, depth + 1, budget)
            if not ok:
                return (False, None)
            out[key] = normalized
        return (True, out)
    return (False, None)


def judged_record_dict(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    ok, normalized = _normalize_record(
        value, 0, [_RECORD_NODES, _RECORD_CHARS])
    return normalized if ok else None


def record_canonical(record_dict: dict, prev_hash: str) -> Optional[bytes]:
    judged = judged_record_dict(record_dict)
    if judged is None or judged_digest(prev_hash) is None \
            and prev_hash != "genesis":
        return None
    payload = dict(judged)
    payload["prev_hash"] = prev_hash
    try:
        return json.dumps(payload, sort_keys=True,
                          separators=(",", ":"),
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        return None


def judged_id(value: Any) -> str:
    text = _exact_text(value, _ID_MAX + _RAW_PAD)
    if text is None:
        return ""
    text = unicodedata.normalize("NFKC", text)
    if any(_unsafe(char) for char in text):
        return ""
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in text).split())
    if not text or len(text) > _ID_MAX \
            or not any(unicodedata.category(ch)[0] in "LNS"
                       for ch in text) \
            or _mixed_lookalike(text) or _reserved(text) \
            or _secret(text):
        return ""
    return text


def judged_text(value: Any, cap: int = 500) -> str:
    text = _exact_text(value, cap + _RAW_PAD)
    if text is None:
        # 超长正文只呈现 cap 窗口，窗口外不扫描（有界）。
        if type(value) is str:
            text = value[:cap]
        else:
            return ""
    text = text[:cap]
    if any(_unsafe(char) for char in text
           if char not in "\n\t\r\u200c\u200d"
           and not 0xFE00 <= ord(char) <= 0xFE0F) \
            or _secret(text):
        return ""
    return text


def judged_chain_ids(value: Any) -> Tuple[str, ...]:
    """裸串是一个 id；序列逐项判定去重，容器/空白项丢弃。

    扫描有界：超长链截到扫描上限仍远超委派深度上限，
    深度判定 fail-closed，环判定不因截断放行。
    """
    if value is None:
        return ()
    if type(value) is str:
        one = judged_id(value)
        return (one,) if one else ()
    if type(value) in (list, tuple):
        out: List[str] = []
        seen = set()
        for item in value[:_CHAIN_SCAN]:
            judged = judged_id(item)
            if judged and judged not in seen:
                seen.add(judged)
                out.append(judged)
        return tuple(out)
    return ()


def judged_paused(value: Any) -> bool:
    return judged_flag(value)


def canonical_dict_text(value: Any) -> Optional[str]:
    """审计链 canonical JSON：只认有限 JSON dict（字符串键）。

    NaN/Infinity 会写出非法 JSON、int 键会被 json 强制成字符串
    与真字符串键碰撞、非 dict 不是链记录——全读 None 由调用方
    fail-closed。合法输入字节与旧 dumps 口径逐字一致
    （-0.0 归一 0.0 除外，chain-check-b 一致性修正）。
    """
    judged = judged_record_dict(value)
    if judged is None:
        return None
    try:
        return json.dumps(judged, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return None
