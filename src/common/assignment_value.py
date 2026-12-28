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

from .org_value import _shadow_text, _split_secret
from .path_value import _windows_alias_stem, mixed_homoglyph
from .principal_names import (
    normalize_principal, reserved_principal_identity, shadow_fold_text)
from .profile_value import judge_single_line

__all__ = [
    "judged_assignment_text", "judged_member_id", "judged_skills",
    "assignment_numeric_fact", "assignment_member_rows",
    "assignment_task_metadata",
]

MAX_ID = 128
MAX_TEXT = 200
MAX_SKILLS = 64
MAX_ROWS = 10000


def judged_assignment_text(value: Any, cap: int = MAX_TEXT) -> str:
    """Bounded judged text; container/secret/shadow reads empty."""
    text = judge_single_line(value, cap)
    if not text:
        return ""
    if _shadow_text(text) or _split_secret(text) or mixed_homoglyph(text):
        return ""
    return text


def judged_member_id(value: Any) -> str:
    """One pool identity; namespace/reserved/alias/secret reads empty."""
    text = judged_assignment_text(value, MAX_ID)
    if not text:
        return ""
    text = normalize_principal(text)
    if not text or reserved_principal_identity(text):
        return ""
    if _windows_alias_stem(text) or text.endswith("."):
        return ""
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return ""
    return text


def judged_skills(value: Any) -> Tuple[str, List[str]]:
    """(kind, judged skills); exact containers sliced before scan."""
    if type(value) in (list, tuple):
        rows = list.__getitem__(value, slice(MAX_SKILLS * 4)) \
            if type(value) is list else \
            tuple.__getitem__(value, slice(MAX_SKILLS * 4))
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
        return {"kind": "float", "text": repr(value)}
    if type(value) is str and len(value) <= MAX_ID:
        return {"kind": "str", "text": value}
    return {"kind": "other", "text": ""}


def assignment_member_rows(value: Any) -> List[Dict[str, Any]]:
    """Exact member dict rows, capped; evil containers read empty."""
    if type(value) not in (list, tuple):
        return []
    rows = list.__getitem__(value, slice(MAX_ROWS)) \
        if type(value) is list else \
        tuple.__getitem__(value, slice(MAX_ROWS))
    return [row if type(row) is dict else {} for row in rows]


def assignment_task_metadata(value: Any) -> Dict[str, Any]:
    """Exact metadata dict only; evil get hooks never run."""
    return value if type(value) is dict else {}
