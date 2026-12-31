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

续批 e（记录键/容器/cap 残留）：mixin 记录键影子重复/
secret/隐形/巨键照建链验真，篡改属性崩 verify，evil
known 容器伪造算法、垃圾 cap 崩文本判定、memoryview
非字节格式重解释。现记录键判定归本权威、known/cap/
bytes exact 判定。

续批 d（边缘/编码/垃圾前缀/拆分 secret 残留）：边缘标点/
穿越/实体/百分编码/ADS/$设备身份在本权威仍是第二身份
（delegate 层已修、链层未修），标点/实体拆分 secret 照骑
id/文本/记录键值，影子空白填充算法照收，垃圾前缀吃光链
扫描帽藏真 id，记录自带 prev_hash 被静默覆盖/影子 prev_hash
双面，实体重复键并存。现形状委托 principal 权威、secret
委托 discovery/grant 权威，不另立副本。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import JSON_COMPACT_SEPARATORS

import json
import math
import re
import unicodedata
from typing import Any, List, Optional, Tuple

from src.common.upgrade_value import judged_flag
from src.common.policy_value import exact_text_within_cap as _exact_text_within_cap
from src.common.principal_names import RESERVED_IDENTITY_PREFIXES as _RESERVED_PREFIXES
_exact_text = _exact_text_within_cap  # sole authority: policy_value.exact_text_within_cap (ci-other-cluster-a20)

__all__ = [
    "judged_alg", "judged_bytes", "judged_chain_ids", "judged_digest",
    "judged_id", "judged_paused", "judged_record_dict", "judged_text",
    "judged_version", "record_canonical", "canonical_dict_text",
    "judged_record_keys",
]

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_ID_MAX = 200
_RAW_PAD = 4096
_CHAIN_SCAN = 100000
_CHAIN_CAP = 10000
_RECORD_NODES = 20000
_RECORD_CHARS = 262144
_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")
_RESERVED = frozenset({
    "globallegacy", "unassigned", "null", "none", "undefined",
    "nan"})


def _unsafe(char: str) -> bool:
    code = ord(char)
    if char in _FILLERS or code == 0x034F \
            or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE \
            or 0xE0000 <= code <= 0xE007F \
            or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        return True
    return unicodedata.category(char) in UNSAFE_TEXT_CATEGORIES


def _secret(text: str) -> bool:
    # Exact + punctuation/entity/percent split secret judgement
    # delegates to the discovery authority (which delegates the
    # split scan to grant); the local compact table missed
    # ``s,k-…``/``&#115;k-…`` (chain-check-d).
    from src.common.discovery_value import _secret_shaped
    return _secret_shaped(text)


def _reserved(text: str) -> bool:
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(text)
    squashed = "".join(ch for ch in folded if ch.isalnum())
    # Leet/@ spellings delegate to the catalog authority;
    # squashed-exact here let gl0ballegacy / un@ssigned pose
    # beside the bare reserved word (nan stays local).
    from src.common.catalog_value import _leet_reserved_refused
    return squashed in _RESERVED or _leet_reserved_refused(text) \
        or "".join(
        folded.split()).startswith(_RESERVED_PREFIXES)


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
    # Only OWS (space/tab) padding is transport spelling; shadow
    # whitespace (NBSP/U+3000/VT/FF/CR/LF) padding is a second
    # spelling beside the declared algorithm (chain-check-d).
    text = text.strip(" \t")
    # The known set itself is declared input: an evil container
    # __contains__ forged any algorithm, None crashed judgement
    # (chain-check-e).  Exact containers, bounded exact members.
    if type(known) not in (dict, set, frozenset, list, tuple):
        return None
    from itertools import islice
    return text if any(type(item) is str and item == text
                       for item in islice(iter(known), 4096)) else None


def judged_version(value: Any, known: Any) -> Optional[str]:
    return judged_alg(value, known)


def judged_bytes(value: Any) -> Optional[bytes]:
    if type(value) in (bytes, bytearray):
        return bytes(value)
    if type(value) is memoryview:
        # A non-byte format view reinterprets ints as bytes --
        # a second spelling of the hashed data (chain-check-e).
        if value.format not in (None, "B", "b", "c") \
                or not value.c_contiguous:
            return None
        return value.tobytes()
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
                                and not 0xFE00 <= ord(ch) <= 0xFE0F) \
                or _secret(value):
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
                    or any(_unsafe(ch) for ch in key) \
                    or _secret(key):
                return (False, None)
            # Entity/percent decoded spelling is the same key
            # beside the bare key (``a`` + ``&#97;``).
            decoded = _decoded_key(key)
            folded = "".join(shadow_fold_text(decoded).split())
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


def _decoded_key(key: str) -> str:
    decoded = key
    if any(ch in decoded for ch in "%&\\"):
        import html as _html
        from urllib.parse import unquote
        for _ in range(3):
            nxt = _html.unescape(unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt
    return decoded


def judged_record_keys(records: Any) -> bool:
    """Hash-chain record keys are identities: shadow/encoded
    duplicates beside the bare key, secret/invisible/huge keys
    built and verified as a valid chain (chain-check-e)."""
    if type(records) is not dict:
        return False
    from src.common.principal_names import shadow_fold_text
    seen = set()
    for key in records:
        if type(key) is not str or not key or len(key) > 4096 \
                or any(_unsafe(ch) for ch in key) or _secret(key):
            return False
        folded = "".join(
            shadow_fold_text(_decoded_key(key)).split())
        if not folded or folded in seen:
            return False
        seen.add(folded)
    return True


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
    # A record carrying its own prev_hash (exact or shadow
    # spelling) would be silently overwritten / sit beside the
    # real link -- two prev_hash faces in one canonical form.
    from src.common.principal_names import shadow_fold_text
    if any("".join(shadow_fold_text(key).split()) == "prev_hash"
           for key in judged):
        return None
    payload = dict(judged)
    payload["prev_hash"] = prev_hash
    try:
        return json.dumps(payload, sort_keys=True,
                          separators=JSON_COMPACT_SEPARATORS,
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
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
    # Edge/traversal/entity/encoded/ADS/$-device spellings are
    # second identities beside the bare id (``.alice`` child
    # bypasses the alice cycle judgement at this authority;
    # delegate-e fixed its own layer only).  Shape judgement
    # delegates to the principal authority, Windows alias stem
    # to path authority -- no local copy.
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    if identity_shape_refused(text) or identity_edge_refused(text) \
            or _windows_alias_stem(
                text.split(":", 1)[0].split("/")[0]):
        return ""
    return text


def judged_text(value: Any, cap: int = 500) -> str:
    # Garbage cap crashed judgement / negative cap presented
    # almost the whole text (chain-check-e).
    if type(cap) is not int or not 0 <= cap <= 10000000:
        return ""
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

    扫描有界收集判定项至上限：垃圾前缀不得吃光扫描帽藏掉
    链中真 id（环判定漏检，chain-check-d）；收集上限仍远超
    委派深度上限，深度判定 fail-closed。
    """
    if value is None:
        return ()
    if type(value) is str:
        one = judged_id(value)
        return (one,) if one else ()
    if type(value) in (list, tuple):
        from itertools import islice
        out: List[str] = []
        seen = set()
        for item in islice(iter(value), _CHAIN_SCAN):
            judged = judged_id(item)
            if judged and judged not in seen:
                seen.add(judged)
                out.append(judged)
                if len(out) >= _CHAIN_CAP:
                    break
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
                          separators=JSON_COMPACT_SEPARATORS, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return None
