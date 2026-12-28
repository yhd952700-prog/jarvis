"""凭据判定唯一权威（credential-check 20261226）。

网关凭据库（hash/verify/describe/set/get/remove/export/import）与
连接中心内存保险库同走本模块：容器 repr 成主体、iterations=True
读成 1 次弱哈希、巨值 iterations 登录挂死、导入明文 password/token
骑行落盘、裸串 principals 逐字拆，一律判定拒绝/读空。
敏感键剥离委托 memory_value.clean_context，不另造一套。
"""
from __future__ import annotations

from typing import Any, Optional
import ipaddress as _ipaddress
import json as _json
import math as _math
from urllib.parse import urlsplit as _urlsplit

from src.common.memory_value import clean_context

__all__ = [
    "MAX_ITERATIONS", "principal_or_empty", "secret_or_empty",
    "iterations_or_none", "salt_or_none", "vault_name_or_empty",
    "clean_credential_record",
]

#: PBKDF2 上限：默认 600k，封顶防篡改/导入记录让登录挂死。
MAX_ITERATIONS = 5_000_000
_MAX_PRINCIPAL = 256
_MAX_SECRET = 8192
_MAX_VAULT_NAME = 512


def _single_line(value: Any, cap: int) -> str:
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > cap:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return ""
    return text


def principal_or_empty(value: Any) -> str:
    """主体 id：单行有界文本（strip 后），容器/换行/超长读空。"""
    return _single_line(value, _MAX_PRINCIPAL)


def vault_name_or_empty(value: Any) -> str:
    """保险库条目名：单行有界文本，容器/换行/超长读空。"""
    return _single_line(value, _MAX_VAULT_NAME)


def secret_or_empty(value: Any) -> str:
    """口令明文：只认非空有界字符串（不 strip，空格也是口令）。"""
    if type(value) is not str or not value or len(value) > _MAX_SECRET:
        return ""
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return ""
    return value


def iterations_or_none(value: Any) -> Optional[int]:
    """PBKDF2 轮数：只认真整数 1..MAX（bool/字符串/浮点/巨值读 None）。"""
    if type(value) is not int:
        return None
    return value if 1 <= value <= MAX_ITERATIONS else None


def salt_or_none(value: Any) -> Optional[bytes]:
    """显式盐：只认 8..64 字节 bytes（空/短盐/字符串读 None）。"""
    if type(value) in (bytes, bytearray) and 8 <= len(value) <= 64:
        return bytes(value)
    return None


def clean_credential_record(record: Any) -> Optional[dict]:
    """导入记录清洗：只认 dict，敏感键（password/token 等）递归剥离，
    非 JSON 形状丢弃；algo/ownership 等恢复字段原样保留（迁移不锁死）。"""
    if type(record) is not dict:
        return None
    try:
        return clean_context(record)
    except ValueError:
        return None


# --- credential-check 20261227: desktop auto-login residual shapes ---

__all__ += [
    "session_text_or_empty", "session_flag", "permissions_or_empty",
    "plain_body_or_empty", "json_object_no_dup_or_none",
    "auto_login_payload_or_none", "loopback_base_or_empty",
    "login_timeout_or_none", "data_dir_or_none",
]

_MAX_TOKEN = 8192
_MAX_PERMISSIONS = 256


def session_text_or_empty(value: Any, cap: int = _MAX_PRINCIPAL) -> str:
    """Session 文本字段：只认 exact str 单行有界，容器 repr 不骑行。"""
    return _single_line(value, cap)


def session_flag(value: Any) -> bool:
    """Session 布尔：只认真 True / 真整数 1，``"false"`` 不读真。"""
    return value is True or (type(value) is int and value == 1)


def permissions_or_empty(value: Any) -> list:
    """权限表：只认 exact list，条目单行判定去重封顶。"""
    if type(value) is not list:
        return []
    out: list = []
    seen: set = set()
    for item in value[:_MAX_PERMISSIONS * 4]:
        if type(item) is int and 0 <= item <= 10**18:
            item = str(item)
        text = _single_line(item, _MAX_PRINCIPAL)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= _MAX_PERMISSIONS:
                break
    return out


def plain_body_or_empty(value: Any) -> dict:
    """响应体：只认 exact dict，evil 子类钩子不跑。"""
    return value if type(value) is dict else {}


def json_object_no_dup_or_none(text: Any) -> Optional[dict]:
    """JSON 对象：重复键整份拒绝（后者胜可翻同意/令牌），非对象读 None。"""
    if type(text) is not str:
        return None

    def _no_dup(pairs):
        obj = {}
        for key, val in pairs:
            if key in obj:
                raise ValueError("duplicate key")
            obj[key] = val
        return obj

    def _no_const(name):
        raise ValueError("non-finite constant")

    try:
        parsed = _json.loads(text, object_pairs_hook=_no_dup,
                             parse_constant=_no_const)
    except (ValueError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None


def auto_login_payload_or_none(payload: Any, version: int) -> Optional[dict]:
    """解密凭据载荷：版本只认真整数，主体/口令/SID 全判定，
    只回已知字段（extra 敏感字段不骑行）。"""
    if type(payload) is not dict:
        return None
    if type(payload.get("version")) is not int or payload["version"] != version:
        return None
    principal = principal_or_empty(payload.get("principal"))
    secret = secret_or_empty(payload.get("secret"))
    if not principal or not secret:
        return None
    sid_raw = payload.get("sid", "")
    if sid_raw is None or (type(sid_raw) is str and sid_raw == ""):
        sid = ""
    else:
        sid = _single_line(sid_raw, _MAX_PRINCIPAL)
        if not sid:
            return None
    return {
        "version": version,
        "sid": sid,
        "principal": principal,
        "secret": secret,
        "client": _single_line(payload.get("client"), 64) or "desktop",
        "saved_at": _single_line(payload.get("saved_at"), 64),
    }


def loopback_base_or_empty(value: Any) -> str:
    """回环 base URL：只认 http(s) 回环主机、无 userinfo/query/fragment、
    路径为空或 ``/``、端口合法；垃圾读空（口令不出本机）。"""
    if type(value) is not str or not value or len(value) > 2048:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return ""
    try:
        parts = _urlsplit(value)
        host = (parts.hostname or "").lower()
        _ = parts.port
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https"):
        return ""
    if parts.username or parts.password or parts.query or parts.fragment:
        return ""
    if parts.path not in ("", "/"):
        return ""
    if host == "localhost":
        return value.rstrip("/")
    try:
        if _ipaddress.ip_address(host).is_loopback:
            return value.rstrip("/")
    except ValueError:
        return ""
    return ""


def login_timeout_or_none(value: Any) -> Optional[float]:
    """登录超时：只认有限真数 0< t <=30，inf/NaN/字符串读 None。"""
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not _math.isfinite(number) or not 0 < number <= 30:
        return None
    return number


def data_dir_or_none(value: Any) -> Optional[str]:
    """数据目录：只认非空有界 str / PathLike（__fspath__ 回 str），
    容器读 None 且不回吐。"""
    from pathlib import Path as _Path

    if type(value) is str:
        text = value
    elif isinstance(value, _Path) and type(value).__module__ == "pathlib":
        try:
            text = str(value)
        except Exception:  # noqa: BLE001 - 路径形状垃圾读 None 不回吐
            return None
    else:
        return None
    if not text or len(text) > 4096 or "\x00" in text \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return text


# --- credential-check-c 20261227: provider-key env-read literal shapes ---
# A skill reading a model-provider key must be raised to high even when
# the name is spelled as concatenated / parenthesized / triple-quoted /
# keyword / escaped string literals; a plain-name regex read those as
# the skill's own key (medium) and let the read through.

__all__ += [
    "scan_lines_or_none", "env_read_literal_names",
]

_MAX_SCAN_LINES = 100_000
_MAX_ENV_LITERAL = 4096

import ast as _ast
import re as _re

_ENV_CALL_RE = _re.compile(
    r"(?:\bgetenv|\benviron\s*\.\s*get)\s*\(|\benviron\s*\[")
_ENV_NAME_RE = _re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def scan_lines_or_none(value: Any) -> Optional[list]:
    """扫描行表：只认 exact list/tuple 且每行 exact str，封顶；
    裸串逐字拆/容器行读 None（调用方回落原文扫描，fail-closed）。"""
    if type(value) not in (list, tuple) or len(value) > _MAX_SCAN_LINES:
        return None
    if any(type(line) is not str for line in value):
        return None
    return list(value)


def _skip_ws(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t":
        i += 1
    return i


def _literal_at(text: str, i: int):
    """(value, next_i) for one str literal at i, else (None, i).

    Handles single/double/triple quotes and an r/b/u/f prefix run;
    escapes are decoded by ast.literal_eval on the bounded token only.
    Bytes/f-string literals are not env names and read None.
    """
    start = i
    while i < len(text) and text[i] in "rRbBuUfF":
        i += 1
    prefix = text[start:i].lower()
    if "b" in prefix or "f" in prefix:
        return None, start
    if i >= len(text) or text[i] not in "\"'":
        return None, start
    quote = text[i]
    if text.startswith(quote * 3, i):
        end = text.find(quote * 3, i + 3)
        if end < 0:
            return None, start
        token = text[start:end + 3]
        nxt = end + 3
    else:
        j = i + 1
        while j < len(text):
            if text[j] == "\\" and "r" not in prefix:
                j += 2
                continue
            if text[j] == quote:
                break
            j += 1
        if j >= len(text):
            return None, start
        token = text[start:j + 1]
        nxt = j + 1
    if len(token) > _MAX_ENV_LITERAL:
        return None, start
    try:
        value = _ast.literal_eval(token)
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return None, start
    if type(value) is not str:
        return None, start
    return value, nxt


def _literal_expr_at(text: str, i: int):
    """Concatenated literal name at i: parens, ``+``/implicit joins.

    Returns (name, next_i); name is None when the first argument is
    not a pure string-literal expression (variable, call, f-string).
    """
    i = _skip_ws(text, i)
    depth = 0
    while i < len(text) and text[i] == "(":
        depth += 1
        if depth > 8:
            return None, i
        i = _skip_ws(text, i + 1)
    parts = []
    while True:
        value, nxt = _literal_at(text, i)
        if value is None:
            return None, i
        parts.append(value)
        if sum(len(part) for part in parts) > _MAX_ENV_LITERAL:
            return None, i
        i = _skip_ws(text, nxt)
        if i < len(text) and text[i] == "+":
            i = _skip_ws(text, i + 1)
            continue
        # Implicit concatenation: another literal follows directly.
        if i < len(text) and (text[i] in "\"'"
                              or text[i] in "rRbBuUfF"):
            probe, _ = _literal_at(text, i)
            if probe is not None:
                continue
        break
    return "".join(parts), i


def env_read_literal_names(line: Any) -> list:
    """[(start, name)] for getenv/environ.get/environ[...] first-arg
    literal names on one line; garbage line reads empty.

    Only the first argument counts: a provider name in a default
    argument does not raise the read of the skill's own key.
    """
    if type(line) is not str or len(line) > 100_000:
        return []
    out = []
    for match in _ENV_CALL_RE.finditer(line):
        i = _skip_ws(line, match.end())
        # Keyword form: getenv(key="...") / environ.get(key="...")
        if line.startswith("key", i):
            j = _skip_ws(line, i + 3)
            if j < len(line) and line[j] == "=" and not line.startswith(
                    "==", j):
                i = j + 1
        name, _ = _literal_expr_at(line, i)
        if name is not None and _ENV_NAME_RE.match(name):
            out.append((match.start(), name))
    return out
