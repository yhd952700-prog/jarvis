"""凭据判定唯一权威（credential-check 20261226）。

网关凭据库（hash/verify/describe/set/get/remove/export/import）与
连接中心内存保险库同走本模块：容器 repr 成主体、iterations=True
读成 1 次弱哈希、巨值 iterations 登录挂死、导入明文 password/token
骑行落盘、裸串 principals 逐字拆，一律判定拒绝/读空。
敏感键剥离委托 memory_value.clean_context，不另造一套。
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES
from src.common.policy_value import EMPTY_OR_ROOT_URL_PATHS

from src.common.principal_names import (RESERVED_SPACE_IDS,
                                        RESERVED_SPACE_PREFIXES)

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import ast as _ast
import ipaddress as _ipaddress
import re as _re
import unicodedata as _unicodedata
from typing import Any, Optional
import json as _json
import math as _math
from urllib.parse import urlsplit as _urlsplit

from src.common.memory_value import clean_context
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
session_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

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


def _invisible(ch: str) -> bool:
    # ZWNJ/ZWJ keep legitimate name/emoji use; other format, line/
    # paragraph separators, CGJ, variation selectors and
    # noncharacters split one visual identity into a shadow spelling
    # (credential-check-d).
    if ch in JOINER_CHARS:
        return False
    return _unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES or ch == "\u034f" or (
        "\ufe00" <= ch <= "\ufe0f") or (
        "\U000e0100" <= ch <= "\U000e01ef") or (
        "\ufdd0" <= ch <= "\ufdef") or ord(ch) & 0xFFFE == 0xFFFE


def _single_line(value: Any, cap: int) -> str:
    # Garbage/astronomical cap refuses instead of crashing the
    # comparison or widening the bound; raw length first so megabyte
    # padding is never stripped/scanned whole (credential-check-d).
    if type(cap) is not int or not 1 <= cap <= 100_000:
        return ""
    if type(value) is not str or len(value) > cap + 1024:
        return ""
    text = value.strip()
    if not text or len(text) > cap:
        return ""
    if any(_invisible(ch) for ch in text):
        return ""
    return text


def _labelled_bad_text(text: str, *, copies: bool = True) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text (j).

    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``credit-score-750`` / leet ``passw0rd`` rode principal/
    vault/permissions beside the tag/department/profile/vault
    faces that already refused them.  Separator-folded copies
    and prefix tokens delegate to the redaction/privacy/
    retention authorities (vault-check-j shape); bare topic/
    prose without a value and bare email keep.
    """
    if _re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key, pii_violations
    from src.common.retention_value import _joined_secret
    if copies is not False:
        for copy in {text, text.replace("-", " "),
                     text.replace("_", " ")}:
            if pii_violations(copy) or _joined_secret(copy):
                return True
    tokens = [t for t in _re.split(r"[-_ ]+", text) if t]
    for token in tokens:
        if _is_plaintext_field(token) and any(
                ch.isdigit() or ch == "@" for ch in token):
            return True
    # Label prefix is at most two tokens (magic_link /
    # credit_score / 身份证号); a longer name merely
    # containing a sensitive word is not a labelled value.
    for cut in range(1, min(2, len(tokens) - 1) + 1):
        prefix = "_".join(tokens[:cut])
        rest = "".join(tokens[cut:])
        if (_is_pii_key(prefix)
                or _is_plaintext_field(prefix)) \
                and (any(ch.isdigit() for ch in rest)
                     or len(rest) >= 12):
            return True
    return False


def _identity_line(value: Any, cap: int) -> str:
    """Identity/label line: NFC + Zs folding (NFD/NBSP spellings are
    the same identity, not a shadow), secret-shaped and purely
    invisible/combining-only names refused."""
    if type(value) is not str or len(value) > cap + 1024:
        return ""
    # NFKC (check-e): fullwidth spelling was a second identity
    # beside the canonical one (principal/vault/permissions).
    folded = "".join(
        " " if _unicodedata.category(ch) == "Zs" else ch
        for ch in _unicodedata.normalize("NFKC", value))
    text = _single_line(folded, cap)
    if not text:
        return ""
    # Multi-space spelling was a second identity beside the
    # single-space one; the principal authority collapses runs
    # (credential-check-f).
    text = " ".join(text.split())
    # Enclosing/combining-overlay marks render as a shadow suffix
    # on the same visual identity; principal authority refuses
    # the same ranges (credential-check-f).
    if any(_unicodedata.category(ch) == "Me"
           or "\u20d0" <= ch <= "\u20f0"
           or "\ufe20" <= ch <= "\ufe2f" for ch in text):
        return ""
    # Pure punctuation is not an identity (check-e).
    if not any(_unicodedata.category(ch)[0] in ("L", "N")
               for ch in text):
        return ""
    # Reserved placeholders / role-principal prefixes and mixed
    # homoglyph spellings posed as credential identities beside
    # the real ones (check-e); judgement delegates to the
    # principal shadow-fold authority, no second table.
    from src.common.principal_names import shadow_fold_text
    squashed = "".join(shadow_fold_text(text).split())
    if squashed in ("null", "none", "undefined", "n/a",
                    *RESERVED_SPACE_IDS) or \
            squashed.startswith(RESERVED_SPACE_PREFIXES):
        return ""
    # Wrapped/variant/namespace/overlay spellings posed as a
    # second credential identity beside the bare one while
    # principal/vault faces already refused them
    # (credential-check-i); judgement delegates to the
    # principal/catalog authorities, no second table.
    # Display phrases with spaces keep their edge typography
    # (my key!); single tokens judge edge/variant spelling.
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused, reserved_principal_identity)
    if reserved_principal_identity(text) \
            or identity_shape_refused(text) \
            or overlay_mark_refused(text):
        return ""
    if " " not in text:
        from src.common.catalog_value import _encoded_variant_refused
        if identity_edge_refused(text) \
                or _encoded_variant_refused(text):
            return ""
    # Non-ASCII namespace spellings (human<CJK>alice) and leet
    # reserved placeholders (nu11 / gl0bal_legacy) pose beside
    # the bare identity (credential-check-j); judgement
    # delegates to the grant/principal/retention authorities.
    from src.common.grant_value import _nonascii_separator_copies
    from src.common.principal_names import (
        RESERVED_PRINCIPAL_IDENTITIES, RESERVED_PRINCIPAL_NAMESPACES)
    from src.common.retention_value import shadow_word
    if any(copy.casefold().startswith(
            RESERVED_PRINCIPAL_NAMESPACES
            + ("subject:", "login:", "chief:", "guest:",
               "viewer:", "assistant:"))
            for copy in _nonascii_separator_copies(text)):
        return ""
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    if {shadow_word(text),
            shadow_word(text.replace("1", "i"))} & reserved:
        return ""
    if _labelled_bad_text(text):
        return ""
    plain = "".join(
        ch for ch in _unicodedata.normalize("NFKD", text).casefold()
        if not _unicodedata.category(ch).startswith("M")
        and not ch.isspace())
    if squashed != plain:
        return ""
    from src.common.session_value import secret_shaped_text
    # A bare email is a legitimate identity, not a credential
    # (principal-check-o keep; vault-check-i): the redaction
    # email shape must not refuse the identity face.
    if not _re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text) and secret_shaped_text(text):
        return ""
    return text


def principal_or_empty(value: Any) -> str:
    """主体 id：单行有界文本（strip 后），容器/换行/超长读空。"""
    return _identity_line(value, _MAX_PRINCIPAL)


def vault_name_or_empty(value: Any) -> str:
    """保险库条目名：单行有界文本，容器/换行/超长读空。"""
    # Store-generated connctr refs are canonical: the identity
    # battery randomly refuses ~1/1000 uuid4-hex account suffixes
    # whose digit subsequence is bank-card-shaped, so connect
    # intermittently died on its own generated ref (CI
    # 53200894096 shard 31; measured counterexample
    # ab15679c50c743d6a476ab550feb04e8). Exact generated shapes
    # only (connect_apps account ref / oauth pkce key), no
    # widening -- secret_value.secret_name twin.
    if type(value) is str and _re.fullmatch(
            r"connctr/[a-z0-9][a-z0-9-]{0,63}/[0-9a-f]{32}"
            r"|connctr/oauth-pkce/[0-9a-f]{16}",
            value):
        return value
    return _identity_line(value, _MAX_VAULT_NAME)


def secret_or_empty(value: Any) -> str:
    """口令明文：只认非空有界字符串（不 strip，空格也是口令）。"""
    if type(value) is not str or not value or len(value) > _MAX_SECRET:
        return ""
    # Control/invisible-only secrets are not a credential anyone can
    # retype; a stored one reads empty fail-closed (check-d).
    if any(_invisible(ch) and ch not in JOINER_CHARS
           for ch in value):
        return ""
    if not any(not ch.isspace()
               and _unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES
               and ch not in JOINER_CHARS for ch in value):
        return ""
    return value


def iterations_or_none(value: Any) -> Optional[int]:
    """PBKDF2 轮数：只认真整数 1..MAX（bool/字符串/浮点/巨值读 None）。"""
    return int_in_range_or_default(value, 1, MAX_ITERATIONS, None)


def salt_or_none(value: Any) -> Optional[bytes]:
    """显式盐：只认 8..64 字节 bytes（空/短盐/字符串读 None）。"""
    if type(value) in (bytes, bytearray) and 8 <= len(value) <= 64:
        return bytes(value)
    return None


def _shadow_key(key: str) -> str:
    # Decoded/wrapped/leet key spellings ([author] / =61uthor /
    # 4uthor beside author) are one key identity
    # (credential-check-i); decoding delegates to the catalog
    # authority, leet folds judgement-only.
    from src.common.catalog_value import decoded_squashed_key
    return decoded_squashed_key(
        key, str.maketrans({"4": "a", "3": "e", "0": "o",
                            "5": "s", "7": "t", "@": "a",
                            "$": "s", "1": "l"}))


def _shadow_keys(key: str) -> set:
    # ``1`` respells both l and i (enab1ed / pr1ncipal beside
    # enabled / principal, credential-check-j); both folds
    # are the same key identity for duplicate judgement.
    return {_shadow_key(key),
            _shadow_key(key.replace("1", "i"))}


def _canonical_keys(value: Any, depth: int, budget: list) -> Any:
    """NFKC keys one identity; shadow duplicate keys raise.

    A fullwidth ``password`` key slipped past clean_context's
    sensitive-key stripping and rode into the imported record
    (check-e); canonicalising keys first makes the sole
    stripping authority see it.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        raise ValueError("unbounded record")
    if type(value) is dict:
        out = {}
        seen = set()
        for key, val in value.items():
            if type(key) is not str:
                raise ValueError("non-string key")
            folded = _shadow_keys(key)
            if folded & seen:
                raise ValueError("shadow duplicate key")
            seen |= folded
            # PII keys (voter_id / credit_score / 身份证号)
            # rode the imported record beside the sensitive
            # keys clean_context already strips
            # (credential-check-j); judgement delegates to
            # the redaction authority, author/note keep.
            from src.common.redaction import _is_pii_key
            if key.casefold() not in ("name", "username") \
                    and _is_pii_key(key):
                continue
            out[_unicodedata.normalize("NFKC", key)] = \
                _canonical_keys(val, depth + 1, budget)
        return out
    if type(value) is list:
        return [_canonical_keys(v, depth + 1, budget) for v in value]
    if type(value) is float and value == 0:
        return 0.0  # -0.0 second zero (credential-check-f)
    return value


def clean_credential_record(record: Any) -> Optional[dict]:
    """导入记录清洗：只认 dict，敏感键（password/token 等）递归剥离，
    非 JSON 形状丢弃；algo/ownership 等恢复字段原样保留（迁移不锁死）。"""
    if type(record) is not dict:
        return None
    try:
        return clean_context(_canonical_keys(record, 0, [10_000]))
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


def permissions_or_empty(value: Any) -> list:
    """权限表：只认 exact list，条目单行判定去重封顶。"""
    if type(value) is not list:
        return []
    out: list = []
    seen: set = set()
    # Garbage-prefix rows ate the scan slice and hid the true
    # permission; case spellings were three grants
    # (credential-check-i). Wide-scan judged rows only.
    for item in value[:100_000]:
        if type(item) is int and 0 <= item <= 10**18:
            item = str(item)
        text = _identity_line(item, _MAX_PRINCIPAL)
        if text and text.casefold() not in seen:
            seen.add(text.casefold())
            out.append(text)
            if len(out) >= _MAX_PERMISSIONS:
                break
    return out


def plain_body_or_empty(value: Any) -> dict:
    """响应体：只认 exact dict 的有界 plain 拷贝，evil 子类钩子不跑，
    判定后回填调用方 dict 不改已接受的 body（credential-check-d）。"""
    if type(value) is not dict:
        return {}
    budget = [10_000]

    def _copy(item: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            return None
        if type(item) is dict:
            out = {}
            seen = set()
            for k, v in item.items():
                if type(k) is not str or len(k) > 1024:
                    continue
                # Invisible/surrogate key is a shadow field spelling
                # (credential-check-f).
                if any(_invisible(ch) for ch in k):
                    continue
                # Shadow duplicate keys rode beside the real key
                # (check-e); whole body reads empty fail-closed.
                folded = _shadow_keys(k)
                if folded & seen:
                    budget[0] = -1
                    return None
                seen |= folded
                out[k] = _copy(v, depth + 1)
            return out
        if type(item) is list:
            return [_copy(v, depth + 1) for v in item[:1000]]
        if type(item) in (str, int, float, bool) or item is None:
            # Giant ints crash repr/JSON downstream (check-f).
            if type(item) is int and not -(2 ** 63) <= item < 2 ** 63:
                return None
            if type(item) is str and any(
                    _unicodedata.category(ch) == "Cs" for ch in item):
                return None
            if type(item) is float and not _math.isfinite(item):
                return None
            if type(item) is float and item == 0:
                return 0.0  # -0.0 second zero (check-e)
            if type(item) is str and len(item) > 65_536:
                return None
            return item
        return None

    copied = _copy(value, 0)
    return copied if type(copied) is dict else {}


def json_object_no_dup_or_none(text: Any) -> Optional[dict]:
    """JSON 对象：重复键整份拒绝（后者胜可翻同意/令牌），非对象读 None。"""
    if type(text) is not str or len(text) > 1_048_576:
        return None

    def _no_dup(pairs):
        obj = {}
        seen = set()
        for key, val in pairs:
            # Shadow duplicate keys (fullwidth twin) rode beside
            # the real key (check-e).
            folded = _shadow_keys(key)
            if key in obj or folded & seen:
                raise ValueError("duplicate key")
            seen |= folded
            obj[key] = val
        return obj

    def _no_const(name):
        raise ValueError("non-finite constant")

    def _finite_float(raw: str) -> float:
        number = float(raw)
        if not _math.isfinite(number):
            raise ValueError("non-finite number")
        return 0.0 if number == 0 else number

    try:
        parsed = _json.loads(text, object_pairs_hook=_no_dup,
                             parse_constant=_no_const,
                             parse_float=_finite_float)
    except (ValueError, RecursionError):
        return None
    if type(parsed) is not dict:
        return None
    # Deep/huge shapes crash downstream walkers; bound depth/nodes
    # iteratively (credential-check-d).
    stack = [(parsed, 0)]
    nodes = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > 10_000 or depth > 32:
            return None
        # Lone surrogates crash encode downstream (check-f).
        if type(item) is str and any(
                _unicodedata.category(ch) == "Cs" for ch in item):
            return None
        if type(item) is dict:
            if any(any(_unicodedata.category(ch) == "Cs" for ch in k)
                   for k in item):
                return None
            stack.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            stack.extend((v, depth + 1) for v in item)
    return parsed


def auto_login_payload_or_none(payload: Any, version: int) -> Optional[dict]:
    """解密凭据载荷：版本只认真整数，主体/口令/SID 全判定，
    只回已知字段（extra 敏感字段不骑行）。"""
    if type(payload) is not dict:
        return None
    # Shadow duplicate field keys were silently ignored beside
    # the real field (check-e); whole payload refuses.
    seen_keys = set()
    for key in payload:
        if type(key) is not str or _shadow_keys(key) & seen_keys:
            return None
        seen_keys |= _shadow_keys(key)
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
    saved_at = _single_line(payload.get("saved_at"), 64)
    if saved_at:
        # A fake/future stamp is not evidence of when this was saved.
        from datetime import datetime, timezone
        try:
            stamp = datetime.strptime(saved_at, "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            saved_at = ""
        else:
            if stamp.timestamp() > datetime.now(
                    timezone.utc).timestamp() + 300:
                saved_at = ""
    return {
        "version": version,
        "sid": sid,
        "principal": principal,
        "secret": secret,
        "client": _identity_line(payload.get("client"), 64) or "desktop",
        "saved_at": saved_at,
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
        if parts.port == 0:
            return ""
    except ValueError:
        return ""
    if parts.scheme not in HTTP_SCHEMES:
        return ""
    if parts.username or parts.password or parts.query or parts.fragment:
        return ""
    if parts.path not in EMPTY_OR_ROOT_URL_PATHS:
        return ""
    # Uppercase scheme/host was a second spelling of the same
    # loopback base (credential-check-i); return canonical.
    scheme = parts.scheme.lower()
    port = f":{parts.port}" if parts.port else ""
    if host == "localhost":
        return f"{scheme}://localhost{port}"
    try:
        addr = _ipaddress.ip_address(host)
    except ValueError:
        return ""
    if not addr.is_loopback:
        return ""
    shown = f"[{host}]" if ":" in host else host
    return f"{scheme}://{shown}{port}"


def login_timeout_or_none(value: Any) -> Optional[float]:
    """登录超时：只认有限真数 0< t <=30，inf/NaN/字符串读 None。"""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 < value <= 30:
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
    if not text or len(text) > 4096 or any(
            _invisible(ch) for ch in text):
        return None
    # Windows device-alias components (CON/con.txt) name a
    # device, not a data directory (check-e); component
    # judgement delegates to the path authority.
    from src.common.path_value import component_or_none
    for part in _re.split(r"[/\\]", text):
        if part in EMPTY_DOT_SEGMENTS or _re.fullmatch(r"[A-Za-z]:", part):
            continue
        if component_or_none(part) is None:
            return None
        # Wrapped/variant/labelled segments ([alice] /
        # alice•bob / 身份证号-<number> / magic_link-<value>)
        # rode the data dir beside the bare segment
        # (credential-check-j); judgement delegates to the
        # principal/catalog/labelled authorities, ordinary
        # password-manager/café segments keep.
        if " " not in part:
            from src.common.catalog_value import \
                _encoded_variant_refused
            from src.common.principal_names import \
                identity_edge_refused
            if identity_edge_refused(part) \
                    or _encoded_variant_refused(part):
                return None
        if _labelled_bad_text(part, copies=False):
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


def _ident_re(word: str) -> str:
    # Python identifiers are NFKC-normalised in source, so the
    # fullwidth spelling is the same name (credential-check-f).
    return "".join(
        "[" + ch + chr(ord(ch) - ord("a") + 0xFF41) + "]"
        if "a" <= ch <= "z" else ch for ch in word)


_ENV_CALL_RE = _re.compile(
    r"(?:\b" + _ident_re("getenv") + r"|\b" + _ident_re("environ")
    + r"\s*\.\s*(?:" + _ident_re("get") + r"|"
    + _ident_re("pop") + r"|" + _ident_re("setdefault")
    + r"|__" + _ident_re("getitem") + r"__"
    + r"))\s*\(|\b"
    + _ident_re("environ") + r"\s*\[")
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
    if "b" in prefix:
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
    if "f" in prefix:
        # Constant f-string (no interpolation) is a literal name;
        # interpolated f-strings are not (credential-check-f).
        if "{" in token or "}" in token:
            return None, start
        token = token[:len(prefix)].replace("f", "").replace(
            "F", "") + token[len(prefix):]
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
        # Keyword form: getenv(key="...") / environ.get(key="...");
        # fullwidth keyword spelling is the same identifier.
        if _unicodedata.normalize("NFKC", line[i:i + 3]) == "key":
            j = _skip_ws(line, i + 3)
            if j < len(line) and line[j] == "=" and not line.startswith(
                    "==", j):
                i = j + 1
        name, _ = _literal_expr_at(line, i)
        if name is not None and _ENV_NAME_RE.match(name):
            out.append((match.start(), name))
    return out
