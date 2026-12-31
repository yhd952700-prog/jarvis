"""指派事实编码判定唯一权威（assignment-check 20261228）。

成员选择判定归 TS 核心 assignment.select；Python 适配层只编
类型化事实。此前事实编码裸 str()：容器 id/job/skill 变 repr
身份进池、缺 id 崩整轮、影子/命名空间/保留/secret id 与裸名
并存各带一份负载、evil dict/int/list 钩子崩判定、巨 int 崩
str 转换、skills 无界。判定委托 principal/org/profile/session
权威，不另立副本；无效成员读 hidden（不进池、不编造派活）。
"""
from __future__ import annotations

import unicodedata
from typing import Any, Dict, List, Tuple

from .distill_value import secret_shaped
from .org_value import _shadow_text
from .path_value import _windows_alias_stem, mixed_homoglyph
from .principal_names import (
    identity_edge_refused, identity_shape_refused, normalize_principal,
    reserved_principal_identity, shadow_fold_text)
from .profile_value import judge_single_line

__all__ = [
    "judged_assignment_text", "judged_member_id", "judged_skills",
    "assignment_numeric_fact", "assignment_member_rows",
    "assignment_task_metadata", "assignment_id_list",
]

MAX_ID = 128
MAX_TEXT = 200
MAX_SKILLS = 64
MAX_ROWS = 10000
MAX_SCAN = 100000
MEMBER_KEYS = ("id", "hidden", "job", "skills",
               "reputation_posterior", "current_load", "order_index")
METADATA_KEYS = ("bot_id", "required_skill", "kind")


def judged_assignment_text(value: Any, cap: int = MAX_TEXT) -> str:
    """Bounded judged text; container/secret/shadow reads empty."""
    text = judge_single_line(value, cap)
    if not text:
        return ""
    if _shadow_text(text) or secret_shaped(text) or mixed_homoglyph(text):
        return ""
    return text


def judged_member_id(value: Any) -> str:
    """One pool identity; namespace/reserved/alias/secret reads empty."""
    text = judged_assignment_text(value, MAX_ID)
    if not text:
        return ""
    text = normalize_principal(text)
    from .catalog_value import _leet_reserved_refused
    if not text or reserved_principal_identity(text) \
            or _leet_reserved_refused(text):
        return ""
    if _windows_alias_stem(text) or text.endswith("."):
        return ""
    # assignment-check-b: edge/encoded/injection spellings posed
    # beside the bare pool identity (.alice / (alice) / %61lice /
    # alice;bob / conin$ / alice:ads.txt each carried a second
    # load budget); shape+edge judgement delegates to principal.
    if identity_shape_refused(text) or identity_edge_refused(text):
        return ""
    if any(ch in text for ch in ";|<>?#,"):
        return ""
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return ""
    return text


def judged_skills(value: Any) -> Tuple[str, List[str]]:
    """(kind, judged skills); exact containers sliced before scan."""
    if type(value) in (list, tuple):
        # assignment-check-b: garbage prefix ate the slice cap
        # and hid the real skill; bounded scan collects judged.
        rows = list.__getitem__(value, slice(MAX_SCAN)) \
            if type(value) is list else \
            tuple.__getitem__(value, slice(MAX_SCAN))
        out: List[str] = []
        seen = set()
        for item in rows:
            text = judged_assignment_text(item, MAX_ID)
            if not text:
                continue
            fold = shadow_fold_text(text)
            if fold in seen:
                continue
            seen.add(fold)
            out.append(text)
            if len(out) >= MAX_SKILLS:
                break
        return "list", out
    if value is None:
        return "list", []
    # Old shape: non-list iterable vs non-iterable, judged by
    # exact type only -- evil __iter__ hooks never run.
    if type(value) in (str, bytes, dict, set, frozenset, range):
        return "other_iterable", []
    return "non_iterable", []


def assignment_numeric_fact(value: Any, *, reputation: bool = False,
                            ) -> Dict[str, str]:
    """Typed numeric fact; exact types, bounded, hooks never run.

    Plain garbage str/float keeps its kind so the TS core raises
    the same verdict error as the old Python judgement; evil
    subclasses and giant ints read other (type verdict), never
    crash the adapter before the core can judge.
    """
    if reputation and value is None:
        return {"kind": "none", "text": ""}
    if not reputation and (value is None or value is False
                           or (type(value) is int and value == 0)
                           or (type(value) is float and value == 0.0)
                           or (type(value) is str and value == "")):
        return {"kind": "falsy", "text": ""}
    if type(value) is int:
        if value.bit_length() > 4096:
            return {"kind": "other", "text": ""}
        return {"kind": "int", "text": str(value)}
    if type(value) is float:
        return {"kind": "float", "text": repr(value + 0.0)}
    if type(value) is str and len(value) <= MAX_ID:
        return {"kind": "str", "text": value}
    return {"kind": "other", "text": ""}


def _judged_fields(value: Any, known) -> Any:
    """Known fields by exact or shadow spelling; conflict None.

    assignment-check-b: shadow hidden/id/job/bot_id keys were
    silently ignored beside the exact spelling -- a shadow
    ``hidden`` member entered the pool, shadow id/job/preassigned
    vanished. One field one identity: shadow spelling reads the
    same field, exact+shadow conflict is ambiguous (None).
    Unknown exact keys keep (chooser/name faces); evil/non-str
    keys never run hooks.
    """
    if type(value) is not dict or len(value) > 4096:
        return None
    folds = {shadow_fold_text(k): k for k in known}
    out: Dict[str, Any] = {}
    for key, item in dict.items(value):
        if type(key) is not str:
            continue
        name = key if key in known else folds.get(shadow_fold_text(key))
        if name is None:
            if key not in out:
                out[key] = item
            continue
        if name in out:
            return None
        out[name] = item
    return out


def assignment_member_rows(value: Any) -> List[Dict[str, Any]]:
    """Judged member rows, bounded scan; garbage never hides.

    assignment-check-b: 10000 empty-id rows ate the slice cap
    and hid the real member. Bounded scan collects rows with a
    judged pool identity to the output cap; invalid rows drop
    (never pool, no fabricated assignment -- formerly hidden
    facts, same pool semantics, chooser indices stay aligned
    because facts and candidates read this same list).
    """
    if type(value) not in (list, tuple):
        return []
    rows = list.__getitem__(value, slice(MAX_SCAN)) \
        if type(value) is list else \
        tuple.__getitem__(value, slice(MAX_SCAN))
    out: List[Dict[str, Any]] = []
    for row in rows:
        judged = _judged_fields(row, MEMBER_KEYS)
        if judged is None or not judged_member_id(judged.get("id")):
            continue
        out.append(judged)
        if len(out) >= MAX_ROWS:
            break
    return out


def assignment_task_metadata(value: Any) -> Dict[str, Any]:
    """Judged metadata fields only; shadow/conflict reads empty."""
    judged = _judged_fields(value, METADATA_KEYS)
    if judged is None:
        return {}
    return {k: judged[k] for k in METADATA_KEYS if k in judged}


def assignment_id_list(value: Any) -> List[str]:
    """Judged id list; garbage prefix never hides a tried id."""
    if type(value) not in (list, tuple):
        return []
    rows = list.__getitem__(value, slice(MAX_SCAN)) \
        if type(value) is list else \
        tuple.__getitem__(value, slice(MAX_SCAN))
    out: List[str] = []
    for item in rows:
        text = judged_member_id(item)
        if text:
            out.append(text)
            if len(out) >= MAX_ROWS:
                break
    return out
