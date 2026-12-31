"""GitLab 面判定唯一权威（adapter-check-d 20261228）。

项目/议题/MR/流水线/提交/用户/组的写面形状与读面解析同走
本模块。通用布尔/日期/Retry-After 判定委托 crm_value、secret
形委托 distill_value、路径段转义归 path_quote，不另立副本；
配置形状归 integration_value（自托管实例合法，不锁官方主机）。
垃圾写形状抛 ValueError 零调用拒绝；读面垃圾清洗读空/跳过
坏行，绝不崩整表、绝不 repr 身份骑行、假值字符串绝不读真、
裸字符串 labels/scope 绝不逐字拆、空应答绝不假连接。
"""
from __future__ import annotations

import json
import re
import unicodedata
from enum import Enum
from typing import Any, Optional
from urllib.parse import parse_qsl, quote, urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_date_or_raise, crm_retry_after,
)
from src.common.archive_value import archive_relpath_or_none
from src.common.catalog_value import squashed_key
from src.common.distill_value import secret_shaped
from src.common.principal_names import shadow_fold_text

__all__ = [
    "crm_bool_or_raise", "crm_date_or_raise", "crm_retry_after",
    "gitlab_branch_or_raise", "gitlab_choice_or_raise",
    "gitlab_count_value", "gitlab_dict_value", "gitlab_extra_clean",
    "gitlab_file_path_or_raise", "gitlab_id_list_or_raise",
    "gitlab_id_or_raise", "gitlab_id_value", "gitlab_labels_or_raise",
    "gitlab_labels_value", "gitlab_optional_id_or_raise",
    "gitlab_optional_text_or_raise", "gitlab_path_or_raise",
    "gitlab_rows", "gitlab_scope_or_raise", "gitlab_file_value", "gitlab_search_or_raise",
    "gitlab_sha_or_raise", "gitlab_ssh_url_value",
    "gitlab_strict_json", "gitlab_text_or_raise", "gitlab_text_value",
    "gitlab_url_value", "gitlab_usernames_value",
    "gitlab_variables_or_raise", "gitlab_branch_value",
    "gitlab_rate_header_value", "gitlab_sha_value",
    "gitlab_state_value", "gitlab_token_value",
]

_MAX_ROWS = 1000
_MAX_ITEMS = 200
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")
_ENV_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
_HEX = re.compile(r"^[0-9a-fA-F]{4,64}$")
_SSH_URL = re.compile(
    r"^(?:git|ssh)@[A-Za-z0-9.\-]+(?::\d{1,5})?[:/]"
    r"[A-Za-z0-9_.\-/]+(?:\.git)?$")
_AUTH_KEYS = frozenset({
    "key", "token", "api_key", "apikey", "access_token",
    "accesstoken", "private_token", "privatetoken", "secret",
    "password", "authorization", "webhook_secret", "runners_token",
    "registration_token",
})
_URL_KEYS = frozenset({
    "web_url", "avatar_url", "http_url_to_repo", "url",
})
# gitlab-check: shadow/synonym credential keys (fullwidth token,
# client_secret, refresh/csrf token, cookie, jwt, x-api-key, auth,
# credentials, tokens, password2) rode extra beside the exact
# names; judgement is by squashed spelling (catalog authority).
_AUTH_SQUASHED = frozenset(
    "".join(ch for ch in name if ch.isalnum())
    for name in _AUTH_KEYS) | frozenset({
        "clientsecret", "refreshtoken", "idtoken", "csrftoken",
        "cookie", "jwt", "xapikey", "auth", "credentials",
        "credential", "tokens", "password2", "authentication",
        "sessionid", "sessioncookie",
    })
_URL_SQUASHED = frozenset(
    "".join(ch for ch in name if ch.isalnum()) for name in _URL_KEYS)
_DEVICE_SEGMENTS = frozenset(
    {"con", "prn", "aux", "nul", "conin$", "conout$", "clock$"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)})
_CRED_QUERY = frozenset({
    "privatetoken", "accesstoken", "token", "apikey",
    "clientsecret", "password", "authorization",
})
_JOB_SCOPES = frozenset({
    "created", "pending", "running", "failed", "success",
    "canceled", "skipped", "waiting_for_resource", "manual",
})


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in allowed for ch in text):
        return None
    if secret_shaped(text):
        return None
    return text


def gitlab_text_or_raise(value: Any, what: str, limit: int = 255,
                         multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid gitlab {what}")
    return text


def gitlab_optional_text_or_raise(value: Any, what: str,
                                  limit: int = 100000,
                                  multiline: bool = True) -> str:
    """可选文字：None/空串读空，容器/控制/secret 拒绝不骑行。"""
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return gitlab_text_or_raise(value, what, limit, multiline)


def gitlab_text_value(value: Any, limit: int = 100000) -> str:
    """读面文字：非文字/控制/secret 读空，绝不 repr 骑行。"""
    if type(value) is int:
        return str(value) if abs(value) <= 10 ** 15 else ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in "\n\t\r" for ch in text):
        return ""
    if secret_shaped(text):
        return ""
    return text


def gitlab_choice_or_raise(value: Any, choices: Any, what: str) -> str:
    """枚举/字符串选择：Enum 取 value，裸字符串同判，垃圾拒绝。"""
    if isinstance(value, Enum):
        value = value.value
    if type(value) is not str or value not in choices:
        raise ValueError(f"invalid gitlab {what}")
    return value


def gitlab_id_or_raise(value: Any, what: str = "id") -> int:
    if type(value) is not int or not 1 <= value <= 10 ** 15:
        raise ValueError(f"invalid gitlab {what}")
    return value


def gitlab_optional_id_or_raise(value: Any,
                                what: str = "id") -> Optional[int]:
    if value is None:
        return None
    return gitlab_id_or_raise(value, what)


def gitlab_id_value(value: Any) -> int:
    if type(value) is int:
        return value if 0 <= value <= 10 ** 15 else 0
    # gitlab-check: shadow digits (fullwidth/Arabic), leading
    # zeros and padding read as a real id beside the canonical
    # spelling -- connect accepted a fullwidth-digit identity.
    if type(value) is str and re.fullmatch(
            r"0|[1-9][0-9]{0,15}", value):
        parsed = int(value)
        return parsed if parsed <= 10 ** 15 else 0
    return 0


def gitlab_count_value(value: Any) -> int:
    """读面计数：负数/巨数/垃圾读 0，数字字符串同判。"""
    return gitlab_id_value(value)


def gitlab_path_or_raise(value: Any, what: str = "path") -> str:
    """项目/组标识：正整数 id 或 namespace/project 路径。

    返回 URL 编码形（斜杠编码为 %2F，GitLab API 要求）。
    空/bool/容器/负数/边缘段/secret 此前照作路径发送。
    """
    if type(value) is int:
        return str(gitlab_id_or_raise(value, what))
    text = _clean(value, 512)
    if text is None or "\\" in text or " " in text:
        raise ValueError(f"invalid gitlab {what}")
    if text.isdigit():
        return str(gitlab_id_or_raise(int(text), what))
    segments = text.split("/")
    # gitlab-check: Windows device segments (con/con.txt/com1),
    # double dots, trailing hyphen and .git suffix rode as a
    # second project identity beside the canonical path.
    if not 1 <= len(segments) <= 20 or any(
            not _SEGMENT.match(seg) or seg.endswith((".", "-"))
            or seg.endswith(".git") or ".." in seg
            or seg.split(".", 1)[0].lower() in _DEVICE_SEGMENTS
            for seg in segments):
        raise ValueError(f"invalid gitlab {what}")
    return quote(text, safe="")


def gitlab_branch_or_raise(value: Any, what: str = "branch") -> str:
    text = _clean(value, 255)
    # gitlab-check: empty/dot/dot-start/.lock components, encoded
    # traversal, fullwidth slash and HEAD rode as branch names
    # git itself refuses (check-ref-format component rules).
    if text is None or any(ch in text for ch in " ~^:?*[\\") \
            or ".." in text or text.startswith(("-", ".", "/")) \
            or text.endswith((".", "/", ".lock")) or "@{" in text \
            or text in ("@", "HEAD") or "／" in text \
            or "＼" in text or re.search(
                r"%(?:2e|2f|5c)", text, re.IGNORECASE) \
            or any(not seg or seg.startswith((".", "-"))
                   or seg.endswith((".", ".lock"))
                   for seg in text.split("/")):
        raise ValueError(f"invalid gitlab {what}")
    return text


def gitlab_sha_or_raise(value: Any) -> str:
    """提交标识：hex sha 或分支/标签名同判。"""
    if type(value) is str and _HEX.match(value.strip()):
        return value.strip()
    return gitlab_branch_or_raise(value, "sha")


def gitlab_file_path_or_raise(value: Any) -> str:
    """仓库文件路径：相对路径，穿越/绝对/反斜杠拒绝。"""
    text = _clean(value, 1024)
    # gitlab-check: encoded traversal, ADS colon, device stems,
    # trailing-dot and entity segments were encoded and sent;
    # the archive relpath authority already judges these --
    # require its canonical form to be the exact text.
    if text is None or "\\" in text or text.startswith("/") \
            or archive_relpath_or_none(text) != text:
        raise ValueError("invalid gitlab file_path")
    return quote(text, safe="")


def gitlab_labels_or_raise(value: Any,
                           allow_empty: bool = False) -> Optional[str]:
    """labels：裸字符串是一个标签，绝不逐字拆；逗号拒绝
    （API 以逗号分隔，带逗号标签会被拆成两个）。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not (0 if allow_empty else 1) <= len(value) \
            <= _MAX_ITEMS:
        raise ValueError("invalid gitlab labels")
    out, seen = [], set()
    for item in value:
        text = _clean(item, 255)
        if text is None or "," in text:
            raise ValueError("invalid gitlab labels")
        # gitlab-check: a fullwidth spelling beside the bare
        # label was sent as a second label.
        folded = shadow_fold_text(text)
        if folded not in seen:
            seen.add(folded)
            out.append(text)
    return ",".join(out)


def gitlab_id_list_or_raise(value: Any, what: str = "ids",
                            allow_empty: bool = False) -> Optional[list]:
    if value is None:
        return None
    if type(value) not in (list, tuple) \
            or not (0 if allow_empty else 1) <= len(value) \
            <= _MAX_ITEMS:
        raise ValueError(f"invalid gitlab {what}")
    out = []
    for item in value:
        ident = gitlab_id_or_raise(item, what)
        if ident not in out:
            out.append(ident)
    return out


def gitlab_scope_or_raise(value: Any) -> Optional[list]:
    """流水线 job scope：裸字符串是一个 scope，绝不逐字拆。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= len(_JOB_SCOPES):
        raise ValueError("invalid gitlab scope")
    out = []
    for item in value:
        scope = gitlab_choice_or_raise(item, _JOB_SCOPES, "scope")
        if scope not in out:
            out.append(scope)
    return out


def gitlab_search_or_raise(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and not value.strip()):
        return None
    return gitlab_text_or_raise(value, "search", 255)


def gitlab_variables_or_raise(value: Any) -> Optional[list]:
    """流水线变量：env 形键名，值有界文字（变量值本就是
    送往自有 GitLab 的 CI 输入，只拒容器/控制字符）。"""
    if value is None:
        return None
    if type(value) is not dict or not 1 <= len(value) <= _MAX_ITEMS:
        raise ValueError("invalid gitlab variables")
    out = []
    for key, item in value.items():
        if type(key) is not str or not _ENV_KEY.match(key):
            raise ValueError("invalid gitlab variables")
        if type(item) is not str or len(item) > 10000 or any(
                unicodedata.category(ch)
                in ("Cc", "Cs", "Cf", "Co", "Cn")
                and ch not in "\n\t" for ch in item):
            raise ValueError("invalid gitlab variables")
        out.append({"key": key, "value": item,
                    "variable_type": "env_var"})
    return out


def gitlab_rows(result: Any) -> list:
    """应答行表（裸列表）：坏行跳过不崩整表，有界收集。"""
    if type(result) is not list:
        return []
    out = []
    for row in result[:100_000]:
        if type(row) is dict:
            out.append(row)
            if len(out) >= _MAX_ROWS:
                break
    return out


def gitlab_dict_value(result: Any, key: str) -> dict:
    if type(result) is not dict:
        return {}
    data = result.get(key)
    return data if type(data) is dict else {}


def gitlab_labels_value(value: Any) -> list:
    """读面 labels：列表或逗号字符串同判，垃圾读空。"""
    if type(value) is str:
        value = value.split(",")
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:_MAX_ITEMS]:
        text = gitlab_text_value(item, 255)
        if text and text not in out:
            out.append(text)
    return out


def gitlab_usernames_value(value: Any) -> list:
    """读面 assignees：dict 行取 username，裸字符串同判。"""
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    for item in value[:_MAX_ITEMS]:
        raw = item.get("username") if type(item) is dict else item
        text = gitlab_text_value(raw, 255)
        folded = shadow_fold_text(text) if text else ""
        if text and folded not in seen:
            seen.add(folded)
            out.append(text)
    return out


def gitlab_url_value(value: Any) -> str:
    """读面 URL：http(s) 无 userinfo/secret（自托管内网合法），
    javascript:/data: 等读空。"""
    text = gitlab_text_value(value, 2048)
    if not text or secret_shaped(text) or " " in text:
        return ""
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.hostname \
            or parts.username or parts.password \
            or "%" in parts.hostname:
        return ""
    # gitlab-check: credential query params (private_token=...)
    # and percent-encoded hosts rode read URLs verbatim.
    if any(squashed_key(key) in _CRED_QUERY
           for key, _ in parse_qsl(parts.query,
                                   keep_blank_values=True)):
        return ""
    return text


def gitlab_ssh_url_value(value: Any) -> str:
    text = gitlab_text_value(value, 2048)
    if not text or secret_shaped(text):
        return ""
    match = re.fullmatch(
        r"(?:git|ssh)@([A-Za-z0-9.\-]+)(?::([0-9]{1,5}))?"
        r"[:/]([A-Za-z0-9_.\-/]+(?:\.git)?)", text)
    if not match:
        return ""
    host, port, path = match.groups()
    # gitlab-check: port 99999, edge/empty host labels and
    # traversal path segments rode ssh clone URLs.
    if port is not None and not 1 <= int(port) <= 65535:
        return ""
    if any(not label or label.startswith("-")
           or label.endswith("-") for label in host.split(".")):
        return ""
    if any(seg in ("", ".", "..") for seg in path.split("/")):
        return ""
    return text


def _extra_walk(value: Any, depth: int = 0) -> Any:
    if depth > 16:
        return None
    if type(value) is dict:
        out, seen = {}, set()
        for key, item in list(value.items())[:_MAX_ROWS]:
            if type(key) is not str:
                continue
            squashed = squashed_key(key)
            if squashed in _AUTH_SQUASHED or squashed.endswith(
                    ("token", "secret")):
                continue
            # gitlab-check: a shadow duplicate key beside the
            # bare key rode as a second row.
            folded = unicodedata.normalize("NFKC", key)
            if folded in seen:
                continue
            seen.add(folded)
            if squashed in _URL_SQUASHED:
                out[key] = gitlab_url_value(item)
            elif squashed == "sshurltorepo":
                out[key] = gitlab_ssh_url_value(item)
            else:
                out[key] = _extra_walk(item, depth + 1)
        return out
    if type(value) is list:
        return [_extra_walk(item, depth + 1)
                for item in value[:_MAX_ROWS]]
    if type(value) is str:
        text = gitlab_text_value(value, 100_000)
        if re.match(r"(?i)(javascript|data|file|vbscript):", text):
            return ""
        return text
    if type(value) is bool or value is None:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is float:
        return value + 0.0 if value == value \
            and abs(value) <= 10 ** 15 else 0.0
    return None


def gitlab_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret/凭据键丢弃，嵌套 URL 清洗。"""
    if type(data) is not dict:
        return {}
    cleaned = _extra_walk(data)
    return cleaned if type(cleaned) is dict else {}


def gitlab_strict_json(body: bytes) -> Any:
    """应答 JSON：重复键/NaN/Infinity 拒绝，不静默末行胜。"""
    def _no_dupes(pairs: list) -> dict:
        out, seen = {}, set()
        for key, item in pairs:
            # gitlab-check: a fullwidth duplicate key beside
            # the bare key rode as a second row.
            folded = unicodedata.normalize("NFKC", key)
            if key in out or folded in seen:
                raise ValueError("duplicate json key")
            seen.add(folded)
            out[key] = item
        return out

    def _no_const(name: str) -> Any:
        raise ValueError(f"invalid json constant {name}")

    if type(body) is not bytes:
        raise ValueError("json body must be bytes")
    try:
        return json.loads(body.decode("utf-8"),
                          object_pairs_hook=_no_dupes,
                          parse_constant=_no_const)
    except RecursionError:
        # gitlab-check: deep nesting crashed the transport
        # with RecursionError instead of a judged refusal.
        raise ValueError("json nesting too deep") from None


def gitlab_file_value(data: Any) -> dict:
    """文件应答读面：extra 清洗，base64 content 有界保留。"""
    out = gitlab_extra_clean(data)
    if type(data) is dict:
        content = data.get("content")
        if type(content) is str and len(content) <= 16 * 1024 * 1024 \
                and re.fullmatch(r"[A-Za-z0-9+/=\s]*", content):
            out["content"] = content
        elif "content" in out:
            out["content"] = ""
    return out


def gitlab_state_value(value: Any, choices: Any) -> str:
    """Read-face state: shadow spelling reads the true word,
    garbage reads empty (never a second state beside it)."""
    text = gitlab_text_value(value, 64)
    if not text:
        return ""
    folded = shadow_fold_text(text).strip()
    return folded if folded in choices else ""


def gitlab_sha_value(value: Any) -> str:
    """Read-face sha: hex only, garbage reads empty."""
    text = gitlab_text_value(value, 64)
    return text if text and _HEX.match(text) else ""


def gitlab_branch_value(value: Any) -> str:
    """Read-face branch: judged branch name or empty."""
    try:
        return gitlab_branch_or_raise(value, "branch")
    except ValueError:
        return ""


def gitlab_rate_header_value(raw: Any) -> Optional[int]:
    """RateLimit header: exact ASCII digits, bounded before
    int() -- giant digit strings crashed int conversion and
    shadow digits read as a real limit (gitlab-check)."""
    if type(raw) is str and re.fullmatch(r"0|[1-9][0-9]{0,15}", raw):
        value = int(raw)
        return value if value <= 10 ** 15 else None
    return None


def gitlab_token_value(token: Any) -> str:
    """Token shape re-judged before send: invisible/control/
    bidi tampering reads empty so the caller zero-sends."""
    if type(token) is not str:
        return ""
    text = token.strip()
    if not text or len(text) > 8192 or any(
            ch.isspace() or ord(ch) == 0x7F
            or unicodedata.category(ch)
            in ("Cc", "Cf", "Cs", "Co", "Cn") for ch in text):
        return ""
    return text
