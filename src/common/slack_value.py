"""Slack 面判定唯一权威（slack-check 20261226，续批 b 20261228）。

message/user/channel/history/webhook/interactive 的写面
形状与读面解析同走本模块。通用布尔/计数/游标/邮箱/
深拷贝判定委托 crm_value，身份形状委托 principal_names，
secret 形委托 distill_value.secret_shaped，公网 URL 委托
callback_value，不另立副本；配置形状归 integration_value。

续批 c 残留：标注 bank/pin/magic/credit 文本照发照骑、
同义词/非 ASCII 命名空间与 leet 保留/变体分隔第二身份、
params/blocks/extra 敏感与影子键照骑、webhook 影子段照骑。
续批 b 残留：id/channel 第二拼写（编码/包裹/边缘/全角/
human: 命名空间/注入字符）照作第二身份、ts 影子数字照读、
secret/拆分 secret 正文照发照骑、extra 影子键绕保留字段与
secret 键值照骑、blocks secret 照发、webhook 任意 https
主机照收（正文发任意主机）、response_url 任意主机骑行、
垃圾前缀藏真行、user extra 原样含 token、evil 子类钩子。
垃圾写形状抛 ValueError 零调用；读面垃圾清洗读空/跳过，
绝不崩整表、绝不 secret 骑行。
"""
from __future__ import annotations

from src.common.crm_value import bool_or_default as _bool_or_default

import json
import math
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_cursor_or_none, crm_deep_copy, crm_email_or_raise,
    crm_limit_or_raise, crm_retry_after,
)
from src.common.crm_value import (
    exact_enum_or_raise,
)
from src.common.distill_value import secret_shaped
from src.common.principal_names import (
    identity_edge_refused, identity_shape_refused,
    reserved_principal_identity,
)
from src.common.mascot_value import _labelled_bad_text
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

__all__ = [
    "crm_cursor_or_none", "crm_deep_copy",
    "crm_email_or_raise", "crm_limit_or_raise",
    "crm_retry_after",
    "slk_bool_value", "slk_channel_or_raise",
    "slk_dict_value", "slk_enum_or_raise",
    "slk_extra_or_raise", "slk_id_or_raise",
    "slk_id_value", "slk_items_or_raise",
    "slk_json_loads", "slk_json_or_raise",
    "slk_list_or_raise", "slk_page",
    "slk_response_url_value", "slk_text_or_raise",
    "slk_text_value", "slk_ts_or_raise", "slk_ts_value",
    "slk_url_or_raise", "slk_url_value", "slk_user_row",
]

_RESERVED = {
    "channel", "text", "blocks", "attachments",
    "thread_ts", "user", "approval_id", "ts",
}
_SECRET_KEYS = frozenset({
    "accesstoken", "apikey", "authorization", "cookie",
    "csrf", "csrftoken", "password", "secret", "token",
    "webhooksecret", "signingsecret",
})
_BOOL_EXTRA = frozenset({
    "mrkdwn", "unfurl_links", "unfurl_media", "as_user",
    "link_names", "reply_broadcast",
})
_FILLERS = frozenset(
    "⠀ㅤﾠᅟᅠ￼៴៵")
_MAX_SCAN = 100_000
_MAX_ROWS = 1000
_MAX_TS = 4102444800  # 2100-01-01


def _unsafe(text: str, multiline: bool = False) -> bool:
    allowed = "\n\t\r" if multiline is True else "\t"
    for ch in text:
        if ch in allowed:
            continue
        code = ord(ch)
        if ch in _FILLERS or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0000 <= code <= 0xE01EF \
                or 0x20D0 <= code <= 0x20F0:
            return True
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES:
            return True
    return False


def _shadow_blank(text: str) -> bool:
    return any(
        (unicodedata.category(ch) == "Zs" and ch != " ")
        or ch in "\v\f\u0085" for ch in text)


def _fold_key(key: str) -> str:
    return unicodedata.normalize("NFKC", key).casefold()


def _secret_key(key: Any) -> bool:
    return type(key) is str and re.sub(
        r"[^a-z0-9]", "", _fold_key(key)) in _SECRET_KEYS


_labelled = _labelled_bad_text  # sole authority (ci-other-cluster-a18)


def _identity_extra_refused(body: str) -> bool:
    # slack-check-c: synonym/non-ASCII namespace, leet
    # reserved and variant-separator spellings posed as a
    # second id/channel/webhook-segment identity beside
    # the bare name; judgement delegates to the mascot/
    # compliance/catalog authorities.  read:docs-style
    # non-namespace colons are not in this surface (the
    # colon itself is already refused for ids), ordinary
    # hyphenated channel names keep.
    from src.common.catalog_value import _leet_reserved_refused
    from src.common.compliance_value import _namespace_rest
    from src.common.mascot_value import _synonym_namespace_refused
    return _synonym_namespace_refused(body) \
        or _namespace_rest(body) is not None \
        or _leet_reserved_refused(body) \
        or bool(re.search(
            r"[^\W\d_][\u2022\u2044\u00b7\u0589\u0964"
            r"\u2237][^\W\d_]", body))


def _key_sensitive(key: Any) -> bool:
    # slack-check-c: bank_account/pin_code/magic_link/
    # credit_score/ssh_key keys rode extra/blocks/read
    # rows while report/discord params already dropped
    # them; judgement delegates to the privacy plaintext-
    # field authority (shadow spelling included there).
    if type(key) is not str:
        return True
    from src.common.privacy_value import _is_plaintext_field
    return _secret_key(key) or _is_plaintext_field(key)


def _shadow_key(key: str) -> str:
    from src.common.retention_value import shadow_word
    return shadow_word(key)


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(limit) is not int:
        return None
    if type(value) is not str or len(value) > limit:
        return None
    if _shadow_blank(value) or _unsafe(value, multiline):
        return None
    text = value if multiline is True else value.strip(" \t")
    if not text.strip() or len(text) > limit:
        return None
    return text


def slk_text_or_raise(value: Any, what: str,
                      limit: int = 40000,
                      multiline: bool = True,
                      allow_empty: bool = False) -> str:
    if allow_empty is True and type(value) is str and value == "":
        return ""
    text = _clean(value, limit, multiline)
    if text is None or secret_shaped(text) or _labelled(text):
        raise ValueError(f"invalid slack {what}")
    return text


def slk_text_value(value: Any, limit: int = 40000) -> str:
    if type(limit) is not int:
        return ""
    if type(value) is not str or len(value) > limit * 4:
        return ""
    text = value[:limit]
    if _unsafe(text, multiline=True) or _shadow_blank(text) \
            or secret_shaped(text) or _labelled(text):
        return ""
    return text


def _identity_or_raise(value: Any, what: str,
                       channel: bool = False) -> str:
    if type(value) is not str or len(value) > 256 \
            or value != value.strip(" \t") \
            or _shadow_blank(value) or _unsafe(value):
        raise ValueError(f"invalid slack {what}")
    text = value
    body = text[1:] if channel is True and text.startswith("#") else text
    if not body or any(ch.isspace() or ch in "/\\;|<>?#,"
                       for ch in body) \
            or unicodedata.normalize("NFKC", body) != body \
            or identity_shape_refused(body) \
            or identity_edge_refused(body) \
            or reserved_principal_identity(body) \
            or _identity_extra_refused(body) \
            or secret_shaped(body):
        raise ValueError(f"invalid slack {what}")
    return text


def slk_id_or_raise(value: Any, what: str = "id") -> str:
    """user/team/file id 与 webhook 名：一身份，无第二拼写。"""
    return _identity_or_raise(value, what)


def slk_id_value(value: Any) -> str:
    try:
        return slk_id_or_raise(value)
    except ValueError:
        return ""


def slk_channel_or_raise(value: Any) -> str:
    """channel id 或 #频道名：一身份，无第二拼写。"""
    return _identity_or_raise(value, "channel", channel=True)


def slk_ts_or_raise(value: Any, what: str = "ts") -> str:
    """消息 ts：规范 ASCII 十进制，无影子数字/前导零/远期。"""
    if type(value) is not str or len(value) > 64 \
            or not re.fullmatch(r"(0|[1-9][0-9]*)(\.[0-9]{1,6})?",
                                value):
        raise ValueError(f"invalid slack {what}")
    if int(value.split(".")[0]) > _MAX_TS:
        raise ValueError(f"invalid slack {what}")
    return value


def slk_ts_value(value: Any) -> str:
    try:
        return slk_ts_or_raise(value)
    except ValueError:
        return ""


def slk_enum_or_raise(value: Any, enum_cls, what: str):
    return exact_enum_or_raise(value, enum_cls, "slack", what)


def slk_url_or_raise(value: Any, what: str = "url") -> str:
    """Incoming webhook：只认官方 hooks.slack.com/services。"""
    if type(value) is not str or len(value) > 2048 \
            or any(ch.isspace() for ch in value) \
            or _unsafe(value):
        raise ValueError(f"invalid slack {what}")
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        raise ValueError(f"invalid slack {what}") from None
    if parts.scheme != "https" \
            or parts.hostname != "hooks.slack.com" \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or not parts.path.startswith("/services/") \
            or parts.query or parts.fragment:
        raise ValueError(f"invalid slack {what}")
    for segment in parts.path[len("/services/"):].split("/"):
        if not segment:
            continue
        try:
            _identity_or_raise(segment, what)
        except ValueError:
            raise ValueError(
                f"invalid slack {what}") from None
    return value


def slk_response_url_value(value: Any) -> str:
    try:
        return slk_url_or_raise(value, "response_url")
    except ValueError:
        return ""


def slk_url_value(value: Any) -> str:
    """读面 URL（avatar）：公网 https，内网/metadata 不骑行。"""
    if type(value) is not str:
        return ""
    from src.common.callback_value import webhook_url_or_none
    judged = webhook_url_or_none(value)
    if judged is None or not judged.startswith("https://") \
            or secret_shaped(judged):
        return ""
    return judged


def _judged_json(value: Any, what: str, depth: int = 0) -> Any:
    """写面 JSON：exact 类型、影子重复键、secret 键值拒绝。"""
    if depth > 20:
        raise ValueError(f"invalid slack {what}")
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        if abs(value) > 10 ** 15:
            raise ValueError(f"invalid slack {what}")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"invalid slack {what}")
        return value + 0.0
    if type(value) is str:
        if len(value) > 40000 or _unsafe(value, multiline=True) \
                or secret_shaped(value) or _labelled(value):
            raise ValueError(f"invalid slack {what}")
        return value
    if type(value) in (list, tuple):
        if len(value) > 1000:
            raise ValueError(f"invalid slack {what}")
        return [_judged_json(v, what, depth + 1) for v in value]
    if type(value) is dict:
        if len(value) > 1000:
            raise ValueError(f"invalid slack {what}")
        out, seen = {}, set()
        for key, item in value.items():
            if type(key) is not str or _unsafe(key) \
                    or _key_sensitive(key):
                raise ValueError(f"invalid slack {what}")
            folded = _shadow_key(key)
            if folded in seen:
                raise ValueError(f"invalid slack {what}")
            seen.add(folded)
            out[key] = _judged_json(item, what, depth + 1)
        return out
    raise ValueError(f"invalid slack {what}")


def slk_json_or_raise(value: Any, what: str) -> Any:
    judged = _judged_json(value, what)
    if len(json.dumps(judged, allow_nan=False)) > 1_000_000:
        raise ValueError(f"slack {what} exceeds size limit")
    return judged


def slk_list_or_raise(value: Any, what: str) -> list:
    """blocks/attachments：list of dict 有界，secret 不照发。"""
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100 \
            or not all(type(v) is dict for v in value):
        raise ValueError(f"invalid slack {what}")
    return slk_json_or_raise(list(value), what)


def slk_extra_or_raise(value: Any) -> dict:
    """message extra：影子键不绕保留字段，secret 键值不骑，
    已知布尔键只认真 bool。"""
    if value is None or (type(value) is dict and not value):
        return {}
    if type(value) is not dict or len(value) > 100:
        raise ValueError("invalid slack extra")
    for key, item in value.items():
        if type(key) is not str \
                or not key.replace("_", "").isalnum() \
                or unicodedata.normalize("NFKC", key) != key \
                or _fold_key(key) in _RESERVED \
                or _shadow_key(key) in {
                    "channel", "text", "blocks", "attachments",
                    "threadts", "user", "approvalid", "ts"} \
                or _key_sensitive(key):
            raise ValueError("invalid slack extra")
        if (_fold_key(key) in _BOOL_EXTRA
                or _shadow_key(key) in {
                    "mrkdwn", "unfurllinks", "unfurlmedia",
                    "asuser", "linknames", "replybroadcast"}) \
                and type(item) is not bool:
            raise ValueError("invalid slack extra")
    return slk_json_or_raise(value, "extra")


def slk_items_or_raise(value: Any, what: str) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid slack {what}")
    out, seen = [], set()
    for item in value:
        judged = slk_channel_or_raise(item)
        if _fold_key(judged) not in seen:
            seen.add(_fold_key(judged))
            out.append(judged)
    return out


slk_bool_value = _bool_or_default


def _clean_json(value: Any, depth: int = 0) -> Any:
    """读面清洗：secret 键丢、secret 值读空、影子键首个胜。"""
    if depth > 20:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is str:
        return slk_text_value(value)
    if type(value) in (list, tuple):
        return [_clean_json(v, depth + 1)
                for v in list(value)[:1000]]
    if type(value) is dict:
        out, seen = {}, set()
        for key, item in list(value.items())[:1000]:
            if type(key) is not str or _unsafe(key) \
                    or _key_sensitive(key):
                continue
            folded = _shadow_key(key)
            if folded in seen:
                continue
            seen.add(folded)
            out[key] = _clean_json(item, depth + 1)
        return out
    return None


def slk_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    cleaned = _clean_json(value)
    return cleaned if type(cleaned) is dict else {}


def slk_page(data: Any, key: str) -> tuple:
    """列表页：垃圾前缀不藏真行，id 去重，secret 不骑行。"""
    if type(data) is not dict or type(key) is not str:
        return [], None
    rows = data.get(key)
    out, seen = [], set()
    if type(rows) is list:
        for row in rows[:_MAX_SCAN]:
            if type(row) is not dict:
                continue
            cleaned = slk_dict_value(row)
            if not any(cleaned.get(k) for k in
                       ("id", "text", "ts", "channel", "name")):
                continue
            rid = slk_id_value(cleaned.get("id")) \
                if "id" in cleaned else ""
            if rid:
                if _fold_key(rid) in seen:
                    continue
                seen.add(_fold_key(rid))
            elif "id" in cleaned and cleaned.get("id"):
                continue
            out.append(cleaned)
            if len(out) >= _MAX_ROWS:
                break
    meta = data.get("response_metadata")
    cursor = None
    if type(meta) is dict:
        from src.common.cursor_value import cursor_or_none
        cursor = cursor_or_none(meta.get("next_cursor"), 1024)
    return out, cursor


def slk_user_row(member: Any) -> Optional[dict]:
    if type(member) is not dict:
        return None
    uid = slk_id_value(member.get("id"))
    if not uid:
        return None
    profile = member.get("profile")
    if type(profile) is not dict:
        profile = {}
    try:
        email = crm_email_or_raise(profile.get("email"))
        if secret_shaped(email):
            email = ""
    except ValueError:
        email = ""
    return {
        "id": uid,
        "name": slk_text_value(member.get("name"), 256),
        "real_name": slk_text_value(
            profile.get("real_name"), 256),
        "email": email,
        "is_bot": member.get("is_bot") is True,
        "is_admin": member.get("is_admin") is True,
        "avatar_url": slk_url_value(
            profile.get("image_512")),
        "team_id": slk_id_value(member.get("team_id")),
        "extra": slk_dict_value(member),
    }


def slk_json_loads(body: bytes) -> dict:
    """应答 JSON：有界、重复键/NaN 拒绝、只认 object。"""
    if type(body) is not bytes or len(body) > 16 * 1024 * 1024:
        raise ValueError("invalid slack response")

    def _no_dup(pairs):
        out, seen = {}, set()
        for key, item in pairs:
            # Exact/fullwidth/case duplicates refuse; camelCase and
            # snake_case spellings are distinct real API fields
            # (displayName beside display_name) and must not reject
            # the whole response (other-cluster-b38).
            folded = unicodedata.normalize("NFKC", key).casefold()
            if folded in seen:
                raise ValueError("invalid slack response")
            seen.add(folded)
            out[key] = item
        return out

    def _no_const(_value):
        raise ValueError("invalid slack response")

    from src.common.json_codec import finite_parse_float
    result = json.loads(
        body.decode("utf-8"), object_pairs_hook=_no_dup,
        parse_constant=_no_const, parse_float=finite_parse_float)
    if type(result) is not dict:
        raise ValueError("invalid slack response")
    return result
