"""合规证据形状判定唯一权威（evidence-check c 20261226）。

evidence-check 已判定证据链 source/claim 形状，evidence-check-b
已判定 HD-05 bundle 形状；残留面是合规 registry 证据
（add/review/list/report）与框架 mark-implemented 证据追加，及 GDPR/SOC2/ISO 残留面（compliance-check）：
裸串 control_ids 绝不逐字拆后误升单字控件、"false" 绝不批准
证据、容器绝不以 repr 骑行进证据/活动日志、篡改行绝不崩报告
或虚增分数。通用判定委托 memory_value，不另造第二权威。
"""
from __future__ import annotations

from typing import Any, Optional
import math

from src.common.memory_value import (
    judged_count,
    judged_enum,
    judged_flag,
    judged_id,
    judged_limit,
    judged_str_list,
    judged_text,
    judged_timestamp,
    judged_text_or_none,
)

__all__ = [
    "compliance_approved",
    "compliance_category_key",
    "compliance_erased_count",
    "compliance_risk_level",
    "exact_store_get",
    "exact_store_values",
    "compliance_count",
    "compliance_details",
    "compliance_enum_list",
    "compliance_epoch",
    "compliance_flag",
    "compliance_scale",
    "compliance_str_list",
    "compliance_text_dict",
    "compliance_control_ids",
    "compliance_enum",
    "compliance_id",
    "compliance_limit",
    "compliance_optional_text",
    "compliance_priority",
    "compliance_text",
    "valid_enum_member",
    "compliance_answer",
    "compliance_danger_flag",
    "compliance_exact_count",
    "compliance_exact_enum",
    "compliance_exact_enum_list",
    "compliance_exact_epoch",
    "compliance_exact_id",
    "compliance_exact_optional",
    "compliance_exact_str_list",
    "compliance_exact_text",
    "compliance_exact_text_dict",
    "compliance_exact_text_or_none",
    "compliance_exact_rows",
    "compliance_exact_store_rows",
    "compliance_metadata_or_empty",
    "compliance_exact_enum_or_raise",
    "compliance_exact_enum_list_or_empty",
    "compliance_exact_str_list_or_empty",
    "exact_row_fields",
    "compliance_exact_scope_list",
]

_PRIORITIES = ("critical", "high", "medium", "low")


def compliance_text(value: Any, what: str) -> str:
    """Required evidence/control text: true text only, else ValueError."""
    return judged_text(value, what)


def compliance_optional_text(value: Any, what: str) -> str:
    """Optional text: empty stays empty, garbage is refused."""
    if value is None or value == "":
        return ""
    text = judged_text_or_none(value)
    if text is None:
        raise ValueError(f"invalid compliance {what}")
    return text


def compliance_id(value: Any) -> Optional[str]:
    return judged_id(value)


def compliance_control_ids(value: Any) -> list:
    """Bare string is one control id; garbage entries dropped, deduped."""
    seen: list = []
    for cid in judged_str_list(value, cap=200):
        if cid not in seen:
            seen.append(cid)
    return seen


def compliance_enum(value: Any, enum_cls: Any, what: str) -> Any:
    return judged_enum(value, enum_cls, what)


def valid_enum_member(value: Any, enum_cls: Any) -> bool:
    """Tampered-row check: only a real enum member counts."""
    return type(value) is enum_cls


def compliance_approved(value: Any) -> bool:
    """Only exactly True approves evidence."""
    return judged_flag(value)


def compliance_priority(value: Any) -> str:
    text = judged_text_or_none(value)
    return text if text in _PRIORITIES else "medium"


def compliance_limit(value: Any, default: int = 50) -> int:
    return judged_limit(value, default=default, cap=10000)


def compliance_flag(value: Any) -> bool:
    """Only exactly True is true ("false" never reads true)."""
    return judged_flag(value)


def compliance_count(value: Any, default: int = 0) -> int:
    """True int count clamped [0, 10_000_000]; garbage reads default."""
    return judged_count(value, default, lo=0, hi=10_000_000)


def compliance_scale(value: Any, default: int = 3) -> int:
    """1-5 likelihood/impact scale; garbage reads default."""
    return judged_count(value, default, lo=1, hi=5)


def compliance_epoch(value: Any) -> Optional[float]:
    """Finite non-negative epoch, else None (NaN/container never rides)."""
    number = judged_timestamp(value, default=-1.0)
    return number if number >= 0 else None


def compliance_str_list(value: Any) -> list:
    """Bare string is one entry, never char-split; garbage dropped."""
    return judged_str_list(value, cap=200)


def compliance_enum_list(value: Any, enum_cls: Any) -> list:
    """Bare string/enum is one member; garbage entries dropped, deduped."""
    if value is None:
        return []
    items = [value] if isinstance(value, (str, enum_cls)) else value
    if isinstance(items, (set, frozenset)):
        items = sorted(items, key=lambda v: v.value if isinstance(v, enum_cls) else str(v))
    if not isinstance(items, (list, tuple)):
        return []
    out: list = []
    for item in items[:200]:
        try:
            member = judged_enum(item, enum_cls, "enum")
        except ValueError:
            continue
        if member not in out:
            out.append(member)
    return out


def compliance_text_dict(value: Any) -> dict:
    """Only true-text key/value pairs survive; containers never ride."""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:200]:
        k = judged_text_or_none(key)
        v = judged_text_or_none(item)
        if k and v:
            out[k] = v
    return out


def compliance_details(value: Any) -> dict:
    """Details mapping: None reads {}, exact dict only, bounded
    plain snapshot with secrets stripped (gdpr-check-b).  Evil
    dict/list hooks never run, secret-shaped values never ride,
    node/text/int budgets refuse unbounded payloads."""
    if value is None:
        return {}
    if type(value) is not dict:
        raise ValueError("invalid compliance details")
    budget = [20000]

    def walk(item: Any, depth: int) -> None:
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            raise ValueError("invalid compliance details")
        if type(item) is dict:
            if len(item) > 1000:
                raise ValueError("invalid compliance details")
            for key, sub in dict.items(item):
                if type(key) is not str or len(key) > 256:
                    raise ValueError("invalid compliance details")
                walk(sub, depth + 1)
        elif type(item) in (list, tuple):
            if len(item) > 10000:
                raise ValueError("invalid compliance details")
            for sub in item:
                walk(sub, depth + 1)
        elif type(item) is str:
            if len(item) > 100000:
                raise ValueError("invalid compliance details")
        elif type(item) is int:
            if not -10**18 <= item <= 10**18:
                raise ValueError("invalid compliance details")
        elif type(item) is float:
            if not math.isfinite(item):
                raise ValueError("invalid compliance details")
        elif item is not None and type(item) is not bool:
            raise ValueError("invalid compliance details")

    walk(value, 0)
    from src.common.export_value import clean_export_value

    cleaned = clean_export_value(value)
    if type(cleaned) is not dict:
        raise ValueError("invalid compliance details")
    return cleaned


_RISK_LEVELS = ("low", "medium", "high")


def compliance_risk_level(value: Any) -> Optional[str]:
    """Exact risk text only; an evil-eq str never reads medium/high."""
    return value if type(value) is str and value in _RISK_LEVELS else None


def compliance_category_key(value: Any) -> Optional[str]:
    """Erasure-report category: judged id, secret-shaped never rides."""
    return compliance_exact_text_or_none(value, cap=256)


def compliance_erased_count(value: Any) -> int:
    """Erased item count without running evil __len__ hooks."""
    if type(value) is dict:
        return min(len(value), 10_000_000)
    if type(value) in (list, tuple, set, frozenset, str, bytes):
        return min(len(value), 10_000_000)
    return 1


def exact_store_get(store: Any, key: Any, row_cls: Any,
                    id_attr: str) -> Any:
    """Stored row only from an exact dict holding an exact row whose
    identity matches the key; evil stores/rows fabricate nothing."""
    if type(store) is not dict or type(key) is not str:
        return None
    row = dict.get(store, key)
    if type(row) is not row_cls:
        return None
    row_id = getattr(row, id_attr, None)
    return row if type(row_id) is str and row_id == key else None


def exact_store_values(store: Any, row_cls: Any,
                       cap: int = 10000) -> list:
    """Exact rows from an exact store, bounded; garbage rows skipped.
    Bounded scan: a tampered huge store is never fully materialized."""
    if type(store) is not dict:
        return []
    from itertools import islice

    return [row for row in islice(dict.values(store), cap)
            if type(row) is row_cls]


def compliance_exact_store_rows(store: Any, row_cls: Any,
                                id_attr: str,
                                cap: int = 10000) -> list:
    """Exact rows whose store key matches their identity, bounded;
    key/identity-mismatch rows fabricate nothing (pci-check)."""
    if type(store) is not dict:
        return []
    from itertools import islice

    out = []
    for key, row in islice(dict.items(store), cap):
        if type(key) is not str or type(row) is not row_cls:
            continue
        row_id = getattr(row, id_attr, None)
        if type(row_id) is str and row_id == key:
            out.append(row)
    return out


# --- compliance-check-b: exact shapes for HIPAA/PCI residual surfaces ---
# Evil subclasses never run hooks: type() is checked before any
# strip/eq/len, containers never ride, secret-shaped text refused.

def _surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def _unsafe_text(text: str) -> bool:
    import unicodedata

    for ch in text:
        if ch in "\n\r\t":
            continue
        if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp"):
            return True
    return False


def compliance_exact_text_or_none(value: Any, cap: int = 10000) -> Optional[str]:
    """Exact bounded text or None; secret-shaped text never rides."""
    if type(value) is not str or len(value) > cap or _unsafe_text(value):
        return None
    text = value.strip()
    if not text:
        return None
    from src.common.redaction import contains_secret

    return None if contains_secret(text) else text


def compliance_exact_text(value: Any, what: str, cap: int = 10000) -> str:
    text = compliance_exact_text_or_none(value, cap=cap)
    if text is None:
        raise ValueError(f"invalid compliance {what}")
    return text


def compliance_exact_optional(value: Any, what: str,
                              cap: int = 10000) -> str:
    """None/empty reads empty; garbage is refused, never stored."""
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return compliance_exact_text(value, what, cap=cap)


def compliance_exact_id(value: Any) -> Optional[str]:
    """Exact bounded id text (no whitespace/control), else None."""
    text = compliance_exact_text_or_none(value, cap=256)
    if text is None or any(ch.isspace() or ord(ch) < 32 for ch in text):
        return None
    return text


def compliance_exact_count(value: Any) -> int:
    """Exact int count clamped [0, 10_000_000]; garbage reads 0."""
    if type(value) is not int:
        return 0
    return min(10_000_000, max(0, value))


def compliance_exact_epoch(value: Any) -> Optional[float]:
    """Exact finite non-negative epoch, else None. Huge ints read
    None, never OverflowError (pci-check)."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= 253402300799:
        return None
    number = float(value)
    return number if math.isfinite(number) \
        and 0 <= number <= 253402300799 else None


def compliance_exact_enum(value: Any, enum_cls: Any) -> Any:
    """Exact enum member or exact value text, else None."""
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        try:
            return enum_cls(value.strip())
        except ValueError:
            return None
    return None


def compliance_exact_enum_list(value: Any, enum_cls: Any) -> Optional[list]:
    """Enum list judged; bare member/value is one, garbage container
    reads None (caller refuses / does not overwrite), garbage
    entries dropped, deduped, bounded."""
    if value is None:
        return []
    if type(value) is enum_cls or type(value) is str:
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)[:200]
    else:
        return None
    out: list = []
    for item in items:
        member = compliance_exact_enum(item, enum_cls)
        if member is not None and member not in out:
            out.append(member)
    return out


def compliance_exact_str_list(value: Any) -> Optional[list]:
    """Text list judged; bare exact text is one, garbage container
    reads None, garbage/secret entries dropped, bounded."""
    if value is None:
        return []
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)[:200]
    else:
        return None
    out: list = []
    for item in items:
        text = compliance_exact_text_or_none(item)
        if text and text not in out:
            out.append(text)
    return out


def compliance_exact_text_dict(value: Any) -> Optional[dict]:
    """Exact text mapping or None; secret keys/values never ride."""
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    if len(value) > 200:
        return None
    out: dict = {}
    for key, item in dict.items(value):
        k = compliance_exact_text_or_none(key, cap=256)
        v = compliance_exact_text_or_none(item)
        if k is None or v is None:
            return None
        out[k] = v
    return out


def compliance_danger_flag(value: Any) -> bool:
    """Danger flag: only exact False clears it ("false" never does)."""
    return value is not False


def compliance_answer(value: Any) -> Optional[bool]:
    """Exact bool answer only; "false"/1 reads unanswered."""
    return value if type(value) is bool else None


def compliance_exact_rows(store: Any, row_cls: Any,
                          cap: int = 10000) -> list:
    """Exact rows from an exact list store, bounded to the newest
    cap rows; evil list subclasses/rows fabricate nothing."""
    if type(store) is not list:
        return []
    rows = store[-cap:] if len(store) > cap else list(store)
    return [row for row in rows if type(row) is row_cls]


def compliance_metadata_or_empty(value: Any) -> dict:
    """Sanitized metadata copy; garbage/secret shapes read empty."""
    judged = compliance_exact_text_dict(value)
    return judged if judged is not None else {}


def compliance_exact_enum_or_raise(value: Any, enum_cls: Any,
                                   what: str) -> Any:
    """Exact enum member/value text, else ValueError."""
    member = compliance_exact_enum(value, enum_cls)
    if member is None:
        raise ValueError(f"invalid compliance {what}")
    return member


def compliance_exact_enum_list_or_empty(value: Any,
                                        enum_cls: Any) -> list:
    """Exact enum list; garbage container reads empty, never
    iterates evil containers or fabricates members."""
    judged = compliance_exact_enum_list(value, enum_cls)
    return judged if judged is not None else []


def compliance_exact_str_list_or_empty(value: Any) -> list:
    """Exact text list; garbage container reads empty, secret/
    bidi/evil entries dropped, bare exact text is one entry."""
    judged = compliance_exact_str_list(value)
    return judged if judged is not None else []


def exact_row_fields(row: Any, row_cls: Any) -> dict:
    """Stored fields of an exact row without running hooks;
    tampered/deleted fields read absent, never crash."""
    if type(row) is not row_cls:
        return {}
    try:
        fields = vars(row)
    except TypeError:
        return {}
    return dict(fields) if type(fields) is dict else {}


def compliance_exact_scope_list(value: Any) -> Optional[list]:
    """Erasure scope selector list: exact container/text only.
    Secret-shaped selectors may select a category for deletion
    (never reported by name); garbage/evil containers read None
    so a garbage scope never widens to erase-all."""
    if type(value) is str:
        items = [value] if value.strip() else []
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)[:10000]
    else:
        return None
    out: list = []
    for item in items:
        if type(item) is not str or len(item) > 256 \
                or _unsafe_text(item):
            return None
        text = item.strip()
        if text and text not in out:
            out.append(text)
    return out
