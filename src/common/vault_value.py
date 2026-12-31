"""保管箱判定唯一权威（vault-check-b 20261226）。

SecretManager / VaultClient 配置 / vault_posture 同走本模块：
路径段穿越、形状垃圾、假值旗标（"false" 读真）、计数垃圾、
明文 http 非回环地址（token 明文外送）一律判定拒绝/读假。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS

import base64
import binascii
import math
import re
import unicodedata
from itertools import islice
from typing import Any
from urllib.parse import urlparse
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import LOOPBACK_HOSTS as _LOOPBACK
from src.common.policy_value import JOINER_CODEPOINTS
vault_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

__all__ = [
    "vault_segment", "vault_path", "vault_text", "vault_flag",
    "vault_count", "vault_max_age", "vault_addr", "vault_kv_version",
    "vault_dict", "vault_id", "vault_field_name", "vault_lock_locked",
    "vault_owner_space", "vault_priority", "vault_backend_name",
    "vault_kek_entry", "vault_transit_name",
    "vault_transit_key_type", "vault_transit_text",
    "vault_transit_data", "vault_transit_version", "vault_code",
    "vault_claim_ids", "vault_needles", "vault_finalize_result",
    "vault_fields", "vault_rows", "vault_purpose", "vault_actor",
    "vault_effective_space", "vault_keys", "vault_posture_name",
]

_SEG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")


def _invisible(text: str) -> bool:
    """隐形格式字符造影子身份（CGJ/变体选择符/tag/Zl/Zp/Cf）。

    ZWNJ/ZWJ 是人名合法连接符保留；其余 Cc/Cf/Cs/Zl/Zp 与
    Mn 类 CGJ/变体选择符一律拒绝。
    """
    from .principal_names import _INVISIBLE_FILLERS

    for c in text:
        if c in _INVISIBLE_FILLERS:
            return True
        o = ord(c)
        if o in JOINER_CODEPOINTS:
            continue
        if o == 0x034F or 0xFE00 <= o <= 0xFE0F \
                or 0xE0100 <= o <= 0xE01EF or 0xE0000 <= o <= 0xE007F:
            return True
        if unicodedata.category(c) in UNSAFE_TEXT_CATEGORIES:
            return True
    return False


def _secret(text: str) -> bool:
    from .session_value import secret_shaped_text

    # A bare email is a legitimate identity, not a credential
    # (principal-check-o keep list; knowledge-check-l): the
    # redaction email shape must not refuse the identity face
    # (vault-check-i: alice@example.com read no id/actor/owner,
    # vault-check-h guard red on integration).
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
        return False
    return secret_shaped_text(text)


_WRAPPERS = {"[": "]", "«": "»", "(": ")", "<": ">", "{": "}"}
_TRAILING_VARIANT = "•·。｡・‥…⁄⧵"


def _unwrapped(text: str) -> str:
    """Wrapped/trailing-variant spelling of one word (vault-i):
    ``[name]`` / ``«name»`` / ``name。`` judge as ``name``."""
    out = text.strip()
    while len(out) >= 2 and out[0] in _WRAPPERS \
            and out[-1] == _WRAPPERS[out[0]]:
        out = out[1:-1].strip()
    while out and out[-1] in _TRAILING_VARIANT:
        out = out[:-1].strip()
    return out


_NAMESPACE_SYNONYMS = ("subject:", "login:", "chief:", "guest:",
                       "viewer:", "assistant:")


def _labelled_bad_text(text: str, *, copies: bool = True) -> bool:
    """Labelled PII / synonym-secret / leet-sensitive text (j).

    ``身份证号-<number>`` / ``magic_link-<value>`` /
    ``credit-score-750`` / leet ``passw0rd`` rode id/actor/
    posture and the path segment beside the tag/department/
    profile faces that already refused them.  Separator-folded
    copies and prefix tokens delegate to the redaction/
    privacy/retention authorities (profile-check-h shape);
    bare topic/prose without a value and bare email keep.
    """
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    # Bare uuid/hash identifier shapes are ids, not labelled PII
    # (ci50 profile authority): a uuid4 digit run can Luhn-read
    # as a bank card, randomly refusing approval request ids
    # (vault_bypass duplicate-inflight read request_id None).
    from .profile_value import _bare_identifier_shape
    if _bare_identifier_shape(text):
        return False
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key, pii_violations
    from .retention_value import _joined_secret
    if copies is not False:
        for copy in {text, text.replace("-", " "),
                     text.replace("_", " ")}:
            if pii_violations(copy) or _joined_secret(copy):
                return True
    tokens = [t for t in re.split(r"[-_ ]+", text) if t]
    for token in tokens:
        # Leet-obfuscated field spelling (passw0rd/p@ssword) is a
        # labelled secret; a trailing number is ordinary numbering
        # (key1/secret2 vault path segment), not a value.
        core = token.rstrip("0123456789")
        if _is_plaintext_field(token) and any(
                ch.isdigit() or ch == "@" for ch in core):
            return True
    # Label prefix is at most two tokens (magic_link /
    # credit_score / 身份证号); a longer name merely
    # containing a sensitive word (test_same_passphrase_
    # rotatio0 path segment) is not a labelled value.
    for cut in range(1, min(2, len(tokens) - 1) + 1):
        prefix = "_".join(tokens[:cut])
        rest = "".join(tokens[cut:])
        if (_is_pii_key(prefix)
                or _is_plaintext_field(prefix)) \
                and (any(ch.isdigit() for ch in rest)
                     or len(rest) >= 12):
            return True
    return False


def _identity_refused(text: str) -> bool:
    """Entity/injection/variant/QP second identity (vault-check-h).

    Judgement delegates to the principal identity-shape and
    catalog encoded-variant authorities; injection separators
    and role-namespace synonyms in one token pose beside the
    bare id.  Spaced display phrases (alice smith) keep.
    """
    from .catalog_value import _encoded_variant_refused
    from .path_value import mixed_homoglyph
    from .principal_names import identity_shape_refused, overlay_mark_refused

    if identity_shape_refused(text) or _encoded_variant_refused(text) \
            or overlay_mark_refused(text) or mixed_homoglyph(text):
        return True
    # Wrapped/trailing-variant single token poses beside the bare
    # identity (vault-check-i: [alice] / «alice» / alice• beside
    # alice in claim/owner/actor); spaced display phrases keep.
    if " " not in text and _unwrapped(text) != text:
        return True
    if " " not in text and (
            any(c in text for c in ";|,?#")
            or text.casefold().startswith(_NAMESPACE_SYNONYMS)):
        return True
    # Non-ASCII namespace spellings (human<CJK>alice) and leet
    # reserved placeholders (nu11 / gl0bal_legacy) pose beside
    # the bare identity (vault-check-j); judgement delegates
    # to the grant/principal/retention authorities.  Bare
    # human:alice / bot:unknown namespace ids keep.
    from .grant_value import _nonascii_separator_copies
    from .principal_names import RESERVED_PRINCIPAL_IDENTITIES, \
        RESERVED_PRINCIPAL_NAMESPACES
    from .retention_value import shadow_word
    if any(copy.casefold().startswith(
            RESERVED_PRINCIPAL_NAMESPACES + _NAMESPACE_SYNONYMS)
            for copy in _nonascii_separator_copies(text)):
        return True
    reserved = {shadow_word(word)
                for word in RESERVED_PRINCIPAL_IDENTITIES}
    candidates = {shadow_word(text),
                  shadow_word(text.replace("1", "i"))}
    if candidates & reserved and text != "global_legacy":
        # Exact global_legacy sentinel keeps (vault-check-h);
        # only its leet respelling is a second identity.
        return True
    return _labelled_bad_text(text)


def _decoded_vocab(text: str) -> str:
    """Encoded vocabulary reads the true word (vault-check-h):
    entity/percent/escape via protocol authority, QP =XX too."""
    from .protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text)
    if re.search(r"=[0-9A-Fa-f]{2}", decoded):
        import quopri

        qp = quopri.decodestring(
            decoded.encode("utf-8", "ignore")).decode(
                "utf-8", "ignore")
        if qp:
            decoded = qp
    # Wrapped/trailing-variant vocabulary reads the true word
    # (vault-check-i: [2] kv, [aes256-gcm96] type, [vault_error]
    # code, [name] field all read unknown beside the bare word).
    return _unwrapped(decoded)


def _cap(value: Any, maximum: int) -> int:
    """cap 判定：垃圾/天文 cap 读 0（拒绝），绝不崩/扩宽。"""
    if type(value) is not int or type(maximum) is not int \
            or not 1 <= value <= maximum:
        return 0
    return value


def _stripped(value: Any, limit: int) -> str:
    """原始长度先判再 strip，巨填充不整段扫描。"""
    if type(value) is not str or type(limit) is not int \
            or len(value) > limit + 1024:
        return ""
    return value.strip()


def vault_segment(value: Any) -> str:
    """单路径段：干净文本才收，穿越/斜杠/容器读空。

    Windows 保留名/尾点别名委托 path_value 唯一判定，同一
    段不得多拼写。
    """
    from .path_value import alias_component_or_none

    text = _stripped(value, 128)
    if not text or len(text) > 128 or text in DOT_SEGMENTS \
            or not _SEG.match(text) \
            or alias_component_or_none(text) is None \
            or _labelled_bad_text(text, copies=False):
        # Labelled PII / synonym-secret / leet-sensitive
        # segment (magic_link-<value> / passw0rd) rides the
        # key listing beside the tag face (vault-check-j);
        # copy scans stay off so an ordinary directory name
        # containing a sensitive word keeps.
        return ""
    return text


def vault_path(value: Any) -> str:
    """相对保管箱路径：逐段判定，穿越段读空。"""
    text = _stripped(value, 512).strip("/")
    if not text or len(text) > 512:
        return ""
    parts = text.split("/")
    if any(not vault_segment(p) for p in parts):
        return ""
    return "/".join(parts)


def vault_text(value: Any, *, cap: int = 4096) -> str:
    judged_cap = _cap(cap, 131072)
    if not judged_cap:
        return ""
    text = _stripped(value, judged_cap)
    if not text or len(text) > judged_cap or _invisible(text):
        return ""
    return text


def vault_count(value: Any) -> int:
    if type(value) is not int \
            or value < 0 or value > 10 ** 9:
        return 0
    return value


def vault_max_age(value: Any) -> int:
    """轮换天数垃圾读 0（立即需轮换，fail-closed）。"""
    if type(value) is not int \
            or value < 0 or value > 36500:
        return 0
    return value


def vault_addr(value: Any) -> str:
    """Vault 地址：https，或回环 http；明文外送 token 拒绝。"""
    text = vault_text(value, cap=512)
    if not text or _secret(text) \
            or any(c.isspace() for c in text):
        return ""
    try:
        parsed = urlparse(text)
        port = parsed.port
    except ValueError:
        return ""
    if parsed.username or parsed.password or not parsed.hostname \
            or parsed.query or parsed.fragment or port == 0:
        return ""
    # Variant/fullwidth host and variant-dot or encoded-dot
    # path segments address beside the canonical spelling
    # (vault-check-h); percent-unreserved path spellings
    # normalize to the one path.
    host = parsed.hostname
    # Non-canonical numeric host (0x7f000001 / 2130706433 /
    # 0177.0.0.1 / 127.1) addresses beside the dotted quad,
    # and numeric garbage is no DNS name (vault-check-j);
    # judgement delegates to the discovery authority.
    from .discovery_value import numeric_host_ok
    labels = host.split(".")
    if ":" not in host and (not numeric_host_ok(host) or (
            all(re.fullmatch(r"0[xX][0-9a-fA-F]+|[0-9]+", lab)
                for lab in labels) and not (
                len(labels) == 4 and all(
                    lab == "0" or not lab.startswith("0")
                    for lab in labels)
                and all(lab.isdigit() for lab in labels)))):
        return ""
    if unicodedata.normalize("NFKC", host) != host \
            or any(c in host for c in "。｡") or host.endswith(".") \
            or "//" in parsed.path:
        # Trailing-dot host / double-slash path address beside
        # the canonical spelling (vault-check-i).
        return ""
    path = re.sub(
        r"%([0-9A-Fa-f]{2})",
        lambda m: chr(int(m.group(1), 16))
        if chr(int(m.group(1), 16)) in
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        "0123456789-._~" else m.group(0),
        parsed.path)
    if any(c in path for c in "‥…。｡") or any(
            seg.split(";", 1)[0] in DOT_SEGMENTS
            for seg in path.split("/")):
        return ""
    # Host case is one address, judged lowercase (vault-check-i:
    # VAULT.example.com beside vault.example.com).
    netloc = f"[{host}]" if ":" in host else host
    if port:
        netloc = f"{netloc}:{port}"
    judged = f"{parsed.scheme}://{netloc}{path}"
    if parsed.scheme == "https":
        return judged
    if parsed.scheme == "http" and host in _LOOPBACK:
        return judged
    return ""


def vault_kv_version(value: Any) -> int:
    if type(value) is int and value in (1, 2):
        return value
    if type(value) is str:
        decoded = unicodedata.normalize(
            "NFKC", _decoded_vocab(_stripped(value, 16)))
        if decoded in ("1", "2"):
            return int(decoded)
    return 0


def vault_dict(value: Any) -> dict:
    """dict 有界 plain 深拷贝判定；非 plain/超界读空 dict。

    凭证数据本体合法保留 secret 值，但 evil 对象钩子、共享
    DAG 指数展开、NaN/孤 surrogate、规范化重复键一律拒绝，
    返回与调用方零别名。
    """
    if type(value) is not dict:
        return {}
    budget = [10000, 1000000]  # 节点, 字符

    def plain(item: Any, depth: int) -> Any:
        if depth > 16 or budget[0] <= 0:
            raise ValueError
        budget[0] -= 1
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            if item.bit_length() > 256:
                raise ValueError
            return item
        if type(item) is float:
            if not math.isfinite(item):
                raise ValueError
            return item
        if type(item) is str:
            budget[1] -= len(item)
            if budget[1] < 0 or any(
                    0xD800 <= ord(c) <= 0xDFFF for c in item):
                raise ValueError
            return item
        if type(item) is list:
            if len(item) > 10000:
                raise ValueError
            return [plain(x, depth + 1) for x in item]
        if type(item) is dict:
            if len(item) > 10000:
                raise ValueError
            out = {}
            seen = set()
            seen_shadow = {}
            for key, sub in item.items():
                if type(key) is not str or len(key) > 512 \
                        or _invisible(key) \
                        or _unwrapped(key.strip()) != key.strip():
                    # Wrapped/trailing-variant key is a shadow
                    # field beside the bare key (vault-check-i:
                    # [name] / name。 beside name double-stored).
                    raise ValueError
                norm = _decoded_vocab(key).strip()
                if norm in seen:
                    raise ValueError
                seen.add(norm)
                # Leet shadow key beside the true key is a
                # second field (vault-check-j: 4uthor beside
                # author); case-only Name/name distinct keep.
                from .retention_value import shadow_word
                shadow = shadow_word(key)
                prior = seen_shadow.get(shadow)
                if prior is not None \
                        and prior.casefold() != key.casefold():
                    raise ValueError
                seen_shadow[shadow] = key
                budget[1] -= len(key)
                if budget[1] < 0:
                    raise ValueError
                out[key] = plain(sub, depth + 1)
            return out
        raise ValueError

    try:
        result = plain(value, 0)
    except (ValueError, RecursionError):
        return {}
    return result if type(result) is dict else {}


_ID = re.compile(r"^[^\s\x00-\x1f\x7f]{1,200}$")
_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_BACKEND_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9 .()\-]{0,63}$")


def vault_id(value: Any, *, cap: int = 200) -> str:
    """条目/归属 id：只认无空白控制符的文本，容器 repr 读空。

    隐形字符/secret 形拒绝，NFD/NFC 折叠同一身份。
    """
    judged_cap = _cap(cap, 4096)
    if not judged_cap:
        return ""
    text = unicodedata.normalize("NFC", _stripped(value, judged_cap))
    if len(text) > judged_cap or not _ID.match(text) \
            or _invisible(text) or _secret(text) \
            or _identity_refused(text):
        return ""
    return text


def vault_field_name(value: Any) -> str:
    text = _decoded_vocab(_stripped(value, 64))
    return text if _FIELD.match(text) else ""


def vault_lock_locked(value: Any) -> bool:
    """锁标记：只有缺失/空/"0" 是未锁，其余形状一律锁定。

    损坏/篡改的锁值（"true"/1/容器）绝不读成未锁 fail-open。
    """
    return not (value is None or (type(value) is str and value in ("", "0")))


def vault_owner_space(value: Any) -> Any:
    """归属 Space 判定：""=旧无归属，干净 id=绑定，None=垃圾。

    垃圾归属（False/0/容器/带控制符）绝不冒充旧无归属全局可见。
    """
    if value is None or (type(value) is str and value == ""):
        return ""
    return vault_id(value) or None


def vault_priority(value: Any) -> float:
    """keyring 后端优先级：有限正数才可用，NaN/垃圾读 0。"""
    if type(value) is int:
        if value.bit_length() > 64:
            return 0.0
        value = float(value)
    if type(value) is not float or not math.isfinite(value) \
            or not 0 < value <= 10 ** 6:
        return 0.0
    return value


def vault_backend_name(value: Any, fallback: str = "") -> str:
    """后端名状态面：只认普通词形，密钥形/换行注入读 fallback。"""
    text = _stripped(value, 64)
    if text and _BACKEND_NAME.match(text) and not _secret(text):
        return text
    judged = _stripped(fallback, 64)
    return judged if judged and _BACKEND_NAME.match(judged) \
        and not _secret(judged) else "keyring"


def vault_kek_entry(value: Any) -> Any:
    """OS 钥匙串 KEK 条目：只认规范 base64 的 32 字节，余读 None。

    store 侧只写规范 44 字符形；内部空白/缺 padding/非规范尾/
    巨值条目是损坏或篡改，绝不宽松解码冒充可用（巨值先封顶
    再解码，防损坏条目把读面拖进大内存解码）。外围空白容忍。
    """
    if type(value) is not str or len(value) > 44 + 1024:
        return None
    text = value.strip()
    if len(text) != 44:
        return None
    try:
        from src.common.base64_codec import b64_decode

        kek = b64_decode(text)
    except (binascii.Error, ValueError):
        return None
    if len(kek) != 32 or base64.b64encode(kek).decode("ascii") != text:
        return None
    return kek


_TRANSIT_KEY_TYPES = {"hmac", "rsa-2048", "rsa-3072", "rsa-4096",
                      "ecdsa-p256", "ecdsa-p384", "ecdsa-p521",
                      "aes128-gcm96", "aes256-gcm96", "chacha20-poly1305",
                      "ed25519", "rsa", "aes256"}


def vault_transit_name(value: Any) -> str:
    """Transit 钥名：单路径段口径，穿越/容器读空。"""
    return vault_segment(value)


def vault_transit_key_type(value: Any) -> str:
    text = _decoded_vocab(_stripped(value, 48))
    if text in _TRANSIT_KEY_TYPES:
        return text
    # Leet respelling reads the true type (vault-check-i);
    # judgement delegates to the retention shadow-word authority.
    from .retention_value import shadow_word

    folded = shadow_word(text)
    matches = [known for known in _TRANSIT_KEY_TYPES
               if shadow_word(known) == folded]
    return matches[0] if len(matches) == 1 and folded else ""


def vault_transit_text(value: Any, *, cap: int = 8192) -> str:
    """Transit 入/出文本：只认有界非空文本，容器 repr 读空。"""
    judged_cap = _cap(cap, 4194304)
    if type(value) is not str or not judged_cap \
            or not value or len(value) > judged_cap:
        return ""
    if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        return ""
    return value


def vault_transit_data(result: Any) -> dict:
    """Transit 回包 data 段：plain 有界拷贝，零别名。"""
    if type(result) is not dict:
        return {}
    data = result.get("data")
    return vault_dict(data) if type(data) is dict else {}


def vault_transit_version(value: Any) -> int:
    if type(value) is not int \
            or value < 1 or value > 10 ** 6:
        return 1
    return value


_CODE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def vault_code(value: Any, fallback: str = "vault_unavailable") -> str:
    """错误/结果 code：只认小写蛇形词，容器 repr 读 fallback。"""
    text = _decoded_vocab(_stripped(value, 64))
    if text and _CODE.match(text):
        # Leet spelling of a known outcome reads the true
        # word (vault-check-j: f1nalized beside finalized);
        # arbitrary codes keep their own spelling.
        from .retention_value import shadow_word
        candidates = {shadow_word(text),
                      shadow_word(text.replace("1", "i"))}
        for known in ("finalized", "unavailable"):
            if text != known \
                    and shadow_word(known) in candidates:
                return known
        return text
    judged = _stripped(fallback, 64)
    if fallback == "":
        return ""
    return judged if judged and _CODE.match(judged) \
        else "vault_unavailable"


def vault_claim_ids(value: Any) -> list:
    """claim id 集：裸串是一个 id 绝不逐字拆，垃圾条目丢弃去重封顶。"""
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = islice(value, 100000)
    else:
        return []
    out = []
    for item in items:
        judged = vault_id(item)
        if judged and judged not in out:
            out.append(judged)
            if len(out) >= 64:
                break
    return out


def vault_needles(value: Any) -> list:
    """脱敏针集：裸串是一根针绝不逐字拆，垃圾针丢弃。

    去重、孤 surrogate 丢弃、总长封顶，扫描有界。
    """
    if type(value) is str:
        items = [value]
    elif type(value) in (list, tuple):
        items = islice(value, 100000)
    else:
        return []
    out = []
    total = 0
    for s in items:
        if type(s) is not str or not s or len(s) > 100000 \
                or s in out or total + len(s) > 200000 \
                or any(0xD800 <= ord(c) <= 0xDFFF for c in s):
            continue
        out.append(s)
        total += len(s)
        if len(out) >= 64:
            break
    return out


def vault_finalize_result(value: Any) -> dict:
    """finalize 详细结果判定：ok 只认真 True，outcome/states 清洗。

    ok 假值串/缺失/非 dict 一律 fail-closed unavailable，绝不假
    成功；states 只留 id->code 词形，容器骑行丢弃。
    """
    if type(value) is not dict:
        return {"ok": False, "outcome": "unavailable", "states": {}}
    outcome = vault_code(value.get("outcome"), "unavailable")
    states = {}
    raw_states = value.get("states")
    if type(raw_states) is dict:
        for key, state in islice(raw_states.items(), 100000):
            judged_key = vault_id(key)
            judged_state = vault_code(state, "")
            if judged_key and judged_state \
                    and judged_key not in states:
                states[judged_key] = judged_state
                if len(states) >= 64:
                    break
    if value.get("ok") is True and outcome != "unavailable":
        return {"ok": True, "outcome": outcome, "states": states}
    return {"ok": False,
            "outcome": outcome if outcome != "finalized" else "unavailable",
            "states": states}


def vault_fields(value: Any) -> Any:
    """取用字段集：裸串是一个字段绝不逐字拆，垃圾读 None。

    None/空集读 []（不指定字段）；list/tuple 只收判定字段名
    去重封顶，任一垃圾条目整集读 None（fail-closed）。
    """
    if value is None:
        return []
    if type(value) is str:
        judged = vault_field_name(value)
        return [judged] if judged else None
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out = []
    seen_shadow = {}
    for item in value:
        judged = vault_field_name(item)
        if not judged:
            return None
        # Leet shadow field beside the true field is a second
        # field identity (vault-check-j: n4me beside name).
        from .retention_value import shadow_word
        shadow = shadow_word(judged)
        prior = seen_shadow.get(shadow)
        if prior is not None \
                and prior.casefold() != judged.casefold():
            return None
        seen_shadow[shadow] = judged
        if judged not in out:
            out.append(judged)
    return out


def vault_rows(value: Any) -> list:
    """审批行集：plain dict 行有界拷贝，垃圾行跳过不崩整面。"""
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in islice(value, 100000):
        if type(row) is not dict:
            continue
        judged = vault_dict(row)
        if judged or not row:
            out.append(judged)
            if len(out) >= 256:
                break
    return out


def vault_purpose(value: Any) -> str:
    """用途文本：有界审计文本，secret 形整段读空、隐形剥离。"""
    if type(value) is not str:
        return ""
    text = value[:5000].strip()
    if _secret(text):
        return ""
    text = "".join(c for c in text
                   if not _invisible(c) or c in "\n\t")
    return text.strip()[:500]


def vault_actor(value: Any, fallback: str) -> str:
    """审计操作者：无隐形/secret 有界文本，垃圾读判定 fallback。"""
    text = unicodedata.normalize("NFC", _stripped(value, 200))
    if text and len(text) <= 200 and not _invisible(text) \
            and not _secret(text) and not _identity_refused(text):
        return text
    judged = unicodedata.normalize("NFC", _stripped(fallback, 200))
    if judged and len(judged) <= 200 and not _invisible(judged) \
            and not _secret(judged) and not _identity_refused(judged):
        return judged
    return "bot:unknown"


def vault_effective_space(value: Any) -> Any:
    """调用方自报 Space：""=无 Space，干净 id=绑定，垃圾=None 拒绝。

    容器/控制符绝不 str() 成 repr Space 进审批绑定与审计。
    """
    if type(value) is str and value == "":
        return ""
    return vault_id(value) or None


def vault_keys(value: Any) -> list:
    """KV LIST 键集：plain list 封顶，逐键路径判定（文件夹尾斜杠保留）。

    穿越/容器/超长键丢弃去重，绝不把 ../evil 或 secret 形长键
    原样回吐给调用方当合法键名。
    """
    if type(value) is not list:
        return []
    out = []
    for item in islice(value, 100000):
        if type(item) is not str:
            continue
        folder = item.endswith("/")
        judged = vault_path(item.rstrip("/"))
        if not judged:
            continue
        key = judged + "/" if folder else judged
        if key not in out:
            out.append(key)
            if len(out) >= 1000:
                break
    return out


def vault_posture_name(value: Any) -> str:
    """姿态报表条目名：有界无隐形/secret 文本，注入读空。"""
    text = unicodedata.normalize("NFC", _stripped(value, 200))
    if not text or len(text) > 200 or _invisible(text) \
            or _secret(text) or _identity_refused(text):
        return ""
    return text
