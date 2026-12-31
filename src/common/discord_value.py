"""Discord 面判定唯一权威（discord-check 2026-12-28）。

channel-check 已判定面（embed/interaction 字段、webhook 公网
URL、snowflake 形状）委托 channel_value，secret 文字委托
distill_value.secret_shaped，extra/读面清洗委托 token_value，
不另立副本。本模块判残留新形状：base_url 只认官方 https
（bot token 绝不发任意主机）、正文 secret/超长/@everyone
默认解析、id 第二拼写、垃圾前缀藏真行、空应答假连接、
slash options secret/影子键、interaction raw token 骑行、
webhook 影子名/非 Discord URL、传输 params/body secret 与
无界/重复键/NaN 应答。垃圾写形状抛 ValueError 零调用；
读面垃圾跳过/读空，绝不崩整表、绝不 secret 骑行。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.channel_value import (
    channel_id_or_none, channel_limit, channel_text_or_none,
    clean_embed_dict, credential_or_none, judged_flag,
    webhook_url_or_none,
)
from src.common.distill_value import secret_shaped
from src.common.token_value import judged_token_params

__all__ = [
    "channel_limit", "clean_embed_dict", "judged_flag",
    "discord_base_url_or_raise", "discord_bool_result",
    "discord_body_or_raise", "discord_command_name_or_raise",
    "discord_content_or_raise", "discord_count_value",
    "discord_embed_list_or_raise", "discord_error_envelope",
    "discord_extra_clean", "discord_id_or_raise",
    "discord_id_value", "discord_json_loads",
    "discord_name_value",
    "discord_options_or_raise", "discord_params_or_raise",
    "discord_rows", "discord_text_or_raise",
    "discord_text_value", "discord_token_or_raise",
    "discord_webhook_name_or_raise",
    "discord_webhook_url_or_raise",
]

DISCORD_BASE_URL = "https://discord.com/api/v10"
_HOSTS = frozenset({"discord.com", "canary.discord.com",
                    "ptb.discord.com", "discordapp.com",
                    "canary.discordapp.com", "ptb.discordapp.com"})
_MAX_SCAN = 100_000
_MAX_ROWS = 1000
_SECRET_KEYS = frozenset({
    "accesstoken", "apikey", "authorization", "cookie",
    "csrf", "csrftoken", "password", "secret", "token",
    "webhooksecret",
})
_OPTION_KEYS = frozenset({
    "name", "description", "type", "required", "choices",
    "options", "channel_types", "min_value", "max_value",
    "min_length", "max_length", "autocomplete",
})


def _secret_key(key: Any) -> bool:
    return type(key) is str and re.sub(
        r"[^a-z0-9]", "", key.lower()) in _SECRET_KEYS


def _labelled(text: str) -> bool:
    # discord-check-b: labelled bank/pin/magic/credit/ssh/tax
    # text rode content/description/username/guild/choice/
    # param/body values while mascot/report already refused
    # it; judgement delegates to the mascot labelled
    # authority.  Prose (token count 5 / bank account
    # explained) and a bare email keep.
    from src.common.mascot_value import _labelled_bad_text
    return _labelled_bad_text(text)


def _name_refused(text: str) -> bool:
    # discord-check-b: space-token / synonym-namespace /
    # wrapped / variant-separator / leet-reserved second
    # identity rode the webhook registry name and read
    # username/guild names beside the bare name while
    # member/avatar faces already refused it; judgement
    # delegates to the mascot/principal/catalog authorities.
    from src.common.catalog_value import _leet_reserved_refused
    from src.common.mascot_value import (
        _space_token_identity_refused, _synonym_namespace_refused)
    from src.common.principal_names import identity_edge_refused
    if _space_token_identity_refused(text) \
            or _synonym_namespace_refused(text) \
            or identity_edge_refused(text):
        return True
    return any(
        _leet_reserved_refused(token)
        or re.search(
            r"[^\W\d_][\u2022\u2044\u00b7\u0589\u0964"
            r"\u2237][^\W\d_]", token)
        for token in text.split())


def _key_sensitive(key: Any) -> bool:
    # discord-check-b: bank_account/pin_code/magic_link/
    # credit_score/ssh_key keys rode params/body/extra while
    # report params already dropped them; judgement
    # delegates to the privacy plaintext-field and mascot
    # namespace authorities, shadow spelling included
    # (4uthor is the dropped author key respelled).
    if type(key) is not str:
        return True
    from src.common.mascot_value import _synonym_namespace_refused
    from src.common.privacy_value import _is_plaintext_field
    from src.common.retention_value import shadow_word
    shadow = shadow_word(key)
    return _secret_key(key) or _is_plaintext_field(key) \
        or _synonym_namespace_refused(key) \
        or any(part in shadow for part in (
            "bankaccount", "pincode", "magiclink",
            "creditscore", "sshkey"))


def discord_base_url_or_raise(value: Any) -> str:
    """只认 Discord 官方 https；空串读默认，根/api 归一 v10。"""
    if value is None or (type(value) is str and not value.strip()):
        return DISCORD_BASE_URL
    if type(value) is not str or len(value) > 2048 \
            or any(ch.isspace() for ch in value):
        raise ValueError("invalid discord base_url")
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        raise ValueError("invalid discord base_url") from None
    if parts.scheme != "https" or parts.hostname not in _HOSTS \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or parts.path not in ("", "/", "/api", "/api/",
                                  "/api/v10", "/api/v10/") \
            or parts.query or parts.fragment:
        raise ValueError("invalid discord base_url")
    return f"https://{parts.hostname}/api/v10"


def discord_id_or_raise(value: Any, what: str = "id") -> str:
    """Snowflake 一身份：规范十进制，无前导零/第二拼写。"""
    judged = channel_id_or_none(value)
    if judged is None or (len(judged) > 1
                          and judged.startswith("0")):
        raise ValueError(f"invalid discord {what}")
    return judged


def discord_id_value(value: Any) -> str:
    try:
        return discord_id_or_raise(value)
    except ValueError:
        return ""


def discord_text_value(value: Any, limit: int = 10000) -> str:
    text = channel_text_or_none(value)
    if text is None or secret_shaped(text) or _labelled(text):
        return ""
    return text[:limit]


def discord_name_value(value: Any, limit: int = 128) -> str:
    """Read name: second-identity spellings read blank."""
    text = discord_text_value(value, limit)
    if not text or _name_refused(text):
        return ""
    return text


def discord_text_or_raise(value: Any, what: str,
                          limit: int = 10000) -> str:
    text = channel_text_or_none(value)
    if text is None or len(text) > limit or secret_shaped(text) \
            or _labelled(text):
        raise ValueError(f"invalid discord {what}")
    return text


def discord_content_or_raise(value: Any, *,
                             allow_empty: bool = False) -> str:
    """正文：secret 绝不发 Discord，2000 字上限不静默截断。"""
    if allow_empty and (value is None or (type(value) is str and value == "")):
        return ""
    return discord_text_or_raise(value, "content", 2000)


def discord_embed_list_or_raise(value: Any) -> list:
    """Embeds：垃圾前缀不藏真 embed，空 embed 不占名额。"""
    if value is None:
        return []
    if type(value) not in (list, tuple):
        raise ValueError("invalid discord embeds")
    out = []
    for item in list(value)[:_MAX_SCAN]:
        cleaned = clean_embed_dict(item)
        if len(cleaned) > 1:  # beyond {"type": "rich"}
            out.append(cleaned)
            if len(out) >= 10:
                break
    return out


def discord_count_value(value: Any) -> int:
    if type(value) is int and 0 <= value <= 10 ** 12:
        return value
    if type(value) is str and re.fullmatch(
            r"(0|[1-9][0-9]{0,12})", value):
        return int(value)
    return 0


def discord_rows(result: Any, cap: int = _MAX_ROWS) -> list:
    """应答行表：坏行跳过、垃圾前缀不藏真行，有界扫描。"""
    if type(result) is not list:
        return []
    out = []
    for row in result[:_MAX_SCAN]:
        if type(row) is dict and discord_id_value(row.get("id")):
            out.append(row)
            if len(out) >= cap:
                break
    return out


def _extra_pre_clean(value: Any, depth: int = 0) -> Any:
    # discord-check-b: sensitive/shadow keys and labelled
    # values rode the extra read face (bank_account /
    # credit_score / 4uthor beside the dropped author);
    # first spelling wins, author/token_count keep here and
    # the token cleaner below keeps its own judgement.
    if depth > 8:
        return None
    if type(value) is dict:
        from src.common.retention_value import shadow_word
        out = {}
        seen: set = set()
        for key, item in value.items():
            if type(key) is not str or _key_sensitive(key) \
                    or shadow_word(key) in seen \
                    or shadow_word(key) == "author":
                continue
            cleaned = _extra_pre_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            if type(cleaned) is str and _labelled(cleaned):
                continue
            seen.add(shadow_word(key))
            out[key] = cleaned
        return out
    if type(value) is list:
        return [_extra_pre_clean(item, depth + 1)
                for item in value[:1000]]
    return value


def discord_extra_clean(data: Any) -> dict:
    if type(data) is not dict:
        return {}
    cleaned = judged_token_params(_extra_pre_clean(data))
    return cleaned if type(cleaned) is dict else {}


def discord_command_name_or_raise(value: Any) -> str:
    text = discord_text_or_raise(value, "command name", 32)
    from src.common.catalog_value import _leet_reserved_refused
    if text != text.lower() or any(
            ch.isspace() for ch in text) \
            or not all(ch.isalnum() or ch in "-_" for ch in text) \
            or _leet_reserved_refused(text):
        raise ValueError("invalid discord command name")
    return text


def _option_or_raise(value: Any, depth: int) -> dict:
    if type(value) is not dict or depth > 3 or len(value) > 20:
        raise ValueError("invalid discord options")
    seen = set()
    out: dict = {}
    for key, item in value.items():
        if type(key) is not str or key not in _OPTION_KEYS \
                or _secret_key(key):
            raise ValueError("invalid discord options")
        folded = re.sub(r"[^a-z0-9]", "", key.lower())
        if folded in seen:
            raise ValueError("invalid discord options")
        seen.add(folded)
        if key == "name":
            out[key] = discord_command_name_or_raise(item)
        elif key == "description":
            out[key] = discord_text_or_raise(item, "description", 100)
        elif key in ("required", "autocomplete"):
            if type(item) is not bool:
                raise ValueError("invalid discord options")
            out[key] = item
        elif key == "type":
            if type(item) is not int or not 1 <= item <= 11:
                raise ValueError("invalid discord options")
            out[key] = item
        elif key in ("min_length", "max_length"):
            if type(item) is not int or not 0 <= item <= 6000:
                raise ValueError("invalid discord options")
            out[key] = item
        elif key in ("min_value", "max_value"):
            if type(item) not in (int, float) \
                    or not math.isfinite(float(item)) \
                    or abs(float(item)) > 2 ** 53:
                raise ValueError("invalid discord options")
            out[key] = item
        elif key == "channel_types":
            if type(item) not in (list, tuple) or len(item) > 20 \
                    or any(type(c) is not int or not 0 <= c <= 16
                           for c in item):
                raise ValueError("invalid discord options")
            out[key] = list(item)
        elif key == "choices":
            if type(item) not in (list, tuple) or len(item) > 25:
                raise ValueError("invalid discord options")
            choices = []
            for choice in item:
                if type(choice) is not dict \
                        or set(choice) - {"name", "value"}:
                    raise ValueError("invalid discord options")
                cname = discord_text_or_raise(
                    choice.get("name"), "choice name", 100)
                cval = choice.get("value")
                if type(cval) is str:
                    cval = discord_text_or_raise(
                        cval, "choice value", 100)
                elif type(cval) not in (int, float) \
                        or not math.isfinite(float(cval)):
                    raise ValueError("invalid discord options")
                choices.append({"name": cname, "value": cval})
            out[key] = choices
        elif key == "options":
            out[key] = discord_options_or_raise(item, depth + 1)
    if "name" not in out or "description" not in out \
            or "type" not in out:
        raise ValueError("invalid discord options")
    return out


def discord_options_or_raise(value: Any, depth: int = 0) -> list:
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > 25:
        raise ValueError("invalid discord options")
    return [_option_or_raise(item, depth) for item in value]


def discord_token_or_raise(value: Any, what: str = "token") -> str:
    judged = credential_or_none(value)
    if judged is None or "/" in judged or "?" in judged \
            or "#" in judged:
        raise ValueError(f"invalid discord {what}")
    return judged


def discord_webhook_name_or_raise(value: Any) -> str:
    """Webhook 名一身份：NFKC 折叠，影子拼写同名不双份。"""
    text = discord_text_or_raise(value, "webhook name", 64)
    folded = unicodedata.normalize("NFKC", text).strip().lower()
    if not folded or len(folded) > 64 or _name_refused(text) \
            or _name_refused(folded):
        raise ValueError("invalid discord webhook name")
    return folded


def discord_webhook_url_or_raise(value: Any) -> str:
    """只认 Discord 官方 webhook URL，正文绝不发任意主机。"""
    judged = webhook_url_or_none(value)
    if judged is None:
        raise ValueError("invalid discord webhook url")
    parts = urlsplit(judged)
    match = re.fullmatch(
        r"/api(?:/v[0-9]{1,2})?/webhooks/([0-9]{1,32})/"
        r"([A-Za-z0-9._-]{1,512})", parts.path)
    if parts.hostname not in _HOSTS or match is None \
            or parts.query or parts.fragment \
            or (len(match.group(1)) > 1
                and match.group(1).startswith("0")):
        # Leading-zero webhook id is a second snowflake
        # spelling; the id face already refuses it.
        raise ValueError("invalid discord webhook url")
    return judged


def discord_params_or_raise(value: Any) -> dict:
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 20:
        raise ValueError("invalid discord params")
    out = {}
    seen = set()
    for key, item in value.items():
        if type(key) is not str \
                or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", key) \
                or _key_sensitive(key):
            raise ValueError("invalid discord params")
        from src.common.retention_value import shadow_word
        folded = shadow_word(key)
        if folded in seen:
            raise ValueError("invalid discord params")
        seen.add(folded)
        if type(item) is bool:
            out[key] = "true" if item else "false"
        elif type(item) is int:
            if abs(item) > 10 ** 15:
                raise ValueError("invalid discord params")
            out[key] = item
        elif type(item) is str:
            text = discord_text_or_raise(item, "param", 4096) \
                if item else ""
            out[key] = text
        else:
            raise ValueError("invalid discord params")
    return out


def discord_body_or_raise(value: Any) -> Optional[dict]:
    if value is None:
        return None
    if type(value) is not dict or len(value) > 100:
        raise ValueError("invalid discord body")
    stack = [(value, 0)]
    seen = 0
    while stack:
        item, depth = stack.pop()
        seen += 1
        if depth > 16 or seen > 100_000:
            raise ValueError("invalid discord body")
        if type(item) is dict:
            from src.common.retention_value import shadow_word
            seen_keys: set = set()
            for key, sub in item.items():
                if type(key) is not str or _key_sensitive(key) \
                        or shadow_word(key) in seen_keys:
                    raise ValueError("invalid discord body")
                seen_keys.add(shadow_word(key))
                stack.append((sub, depth + 1))
        elif type(item) in (list, tuple):
            stack.extend((sub, depth + 1) for sub in item)
        elif type(item) is str and (
                secret_shaped(item) or _labelled(item)):
            raise ValueError("invalid discord body")
        elif type(item) is float and not math.isfinite(item):
            raise ValueError("invalid discord body")
        elif type(item) not in (str, int, float, bool, type(None)):
            raise ValueError("invalid discord body")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError("invalid discord body") from None
    if len(encoded) > 1_000_000:
        raise ValueError("invalid discord body")
    return value


def discord_json_loads(text: Any) -> Any:
    """严格 JSON：重复键/NaN/Infinity 拒绝，裸标量保留。"""
    if type(text) is not str:
        raise ValueError("invalid discord json")

    def _pairs(pairs):
        out = {}
        for key, val in pairs:
            if key in out:
                raise ValueError("duplicate discord json key")
            out[key] = val
        return out

    def _const(_name):
        raise ValueError("invalid discord json constant")

    return json.loads(text, object_pairs_hook=_pairs,
                      parse_constant=_const)


def _false_vocab(value: Any) -> bool:
    # discord-check-b: wrapped/leet false (【false】/f4lse/
    # false.) read success; shadow judgement delegates to
    # the retention authority.
    if value is False:
        return True
    if type(value) is not str:
        return False
    from src.common.retention_value import shadow_word
    return shadow_word(value) in ("false", "no") \
        or value.strip() == "0"


def discord_error_envelope(result: Any) -> bool:
    """Discord 错误信封 {code,message} / ok:false 不假成功。

    discord-check-b: ok:"false", string code and shadow
    keys (【code】/【message】) read success beside the
    exact envelope; shadow judgement delegates to the
    retention authority, any error spelling fails closed.
    """
    if type(result) is not dict:
        return False
    from src.common.retention_value import shadow_word
    code = message = None
    for key, value in result.items():
        if type(key) is not str:
            continue
        folded = shadow_word(key)
        if folded in ("ok", "success") and _false_vocab(value):
            return True
        if folded == "code" and code is None:
            code = value
        elif folded == "message" and message is None:
            message = value
    if type(code) is str and re.fullmatch(r"-?[0-9]{1,12}", code):
        code = int(code)
    return type(code) is int and code != 0 \
        and type(message) is str and bool(message.strip())


def discord_bool_result(result: Any) -> bool:
    if _false_vocab(result) or discord_error_envelope(result):
        return False
    return True
