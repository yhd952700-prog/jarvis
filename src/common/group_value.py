"""Group-chat judgement sole authority (group-check 20261227).

Delegates principals to principal_names and labels to chat_value;
exact types only, evil subclass hooks never run, garbage fail-closed.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
import unicodedata
from typing import Any, Dict, List, Optional
from src.common.chat_value import chat_label_or_none
from src.common.principal_names import principal_or_none, principals_or_empty
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
stored_group_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

MAX_GROUP_MEMBERS = 1000
MAX_GROUP_NAME = 64
MAX_BOT_ID = 128
MAX_CHAT_ID = 128


def _exact_text(value: Any, max_chars: int) -> Optional[str]:
    if type(value) is not str:
        return None
    text = str.__str__(value).strip()
    if not text or len(text) > max_chars:
        return None
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           and ch not in JOINER_CHARS for ch in text):
        return None
    if any(ch.isspace() for ch in text):
        return None
    return text


def group_owner_or_none(value: Any) -> Optional[str]:
    return principal_or_none(value) if type(value) is str else None


def group_principals_or_empty(value: Any) -> List[str]:
    return sorted(principals_or_empty(value))


def group_name_or_none(value: Any) -> Optional[str]:
    return chat_label_or_none(value, MAX_GROUP_NAME)


def group_bot_id_or_none(value: Any) -> Optional[str]:
    return _exact_text(value, MAX_BOT_ID)


def group_chat_id_or_none(value: Any) -> Optional[str]:
    return _exact_text(value, MAX_CHAT_ID)


def group_members_or_none(value: Any) -> Optional[List[str]]:
    if type(value) is list:
        items = list.__getitem__(value, slice(MAX_GROUP_MEMBERS + 1))
    elif type(value) is tuple:
        items = tuple.__getitem__(value, slice(MAX_GROUP_MEMBERS + 1))
    else:
        return None
    if len(items) > MAX_GROUP_MEMBERS:
        return None
    out: List[str] = []
    for item in items:
        bot_id = group_bot_id_or_none(item)
        if bot_id is None:
            return None
        if bot_id not in out:
            out.append(bot_id)
    return out


def group_members_or_empty(value: Any) -> List[str]:
    members = group_members_or_none(value)
    return members if members is not None else []


def group_flag_or_none(value: Any) -> Optional[bool]:
    if type(value) is bool:
        return value
    return None




def clean_group_chat_row(row: Dict[str, Any], member_ids: Any) -> Dict[str, Any]:
    if type(row) is not dict:
        row = {}
    def _ts(v: Any) -> str:
        return v if type(v) is str and len(v) <= 64 else ""
    return {
        "id": group_chat_id_or_none(row.get("id")) or "",
        "owner": group_owner_or_none(row.get("owner")) or "",
        "name": group_name_or_none(row.get("name")) or "",
        "archived": stored_group_flag(row.get("archived")),
        "created_at": _ts(row.get("created_at")),
        "updated_at": _ts(row.get("updated_at")),
        "left": stored_group_flag(row.get("left_group", row.get("left"))),
        "member_bot_ids": _clean_members(member_ids),
    }


def _clean_members(value: Any) -> List[str]:
    if type(value) not in (list, tuple):
        return []
    items = (list.__getitem__(value, slice(MAX_GROUP_MEMBERS))
             if type(value) is list else
             tuple.__getitem__(value, slice(MAX_GROUP_MEMBERS)))
    out: List[str] = []
    for item in items:
        bot_id = group_bot_id_or_none(item)
        if bot_id is not None and bot_id not in out:
            out.append(bot_id)
    return out
