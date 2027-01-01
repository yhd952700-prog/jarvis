"""记忆形状判定唯一权威（memory-check b 20261226）。

情景/元记忆：容器 goal/claim 绝不崩/repr、裸串 lessons/tags/sources
绝不逐字拆、banana outcome/confidence 绝不照存、"false" 旗标绝不
真值读、NaN importance/confidence 绝不破坏排序、垃圾 id/limit 读面
绝不崩、context/data 敏感键绝不骑行。通用旗标委托 upgrade_value。

memory-check-d 20261227 残留：evil 子类钩子造形、secret/bidi 文本
骑行、巨 int float 转换裸崩、垃圾 cap/default 扩宽或崩、context
广度/DAG 无界、驼峰敏感键漏判。现 exact 类型、原始长度先判、
secret 形委托 session_value、context 节点/字符双预算。

memory-check-g 20261228 影子/隐形/一致性残留（f 两次拦停未做）：
身份第二拼写各成一桶、PUA/未分配/行首标记文本、拆分 secret、
全角/同形敏感键、大小写影子重复、-0.0。现身份委托 grant 权威
+casefold、影子字形/拆分 secret 委托 grant、敏感键/重复折叠
委托 principal 影子折叠，不另立副本。

recall-check 20261228 召回残留：影子拼写 key/tag/query/subject
召回不到、垃圾 limit/query/owner 崩或 str() 成身份、篡改行
created/expires 崩召回或未来戳造假胜出、tier/owner 过滤被
上游行绕过、include_invalidated="false" 真值读。召回判定
（fold/limit/query/owners/moment）归本权威，影子折叠委托
principal，不另立副本。

memory-check-h 20261228 残留：编码敏感/重复 context 键照骑、
垃圾/敏感前缀藏真键、空白字形文本、影子枚举写面崩、零向量
假 embedding、jwt/signature/dsn 等敏感同义词照骑。现编码键
身份委托 protocol 权威、context 有界扫描收集有效键、空白
字形拒绝、枚举影子折叠同判（歧义拒绝）、零向量读无。

memory-check-i 20261228 残留：同义词/leet 敏感键照骑 context、
覆盖线第二身份、包裹影子键第二身份、包裹/leet 枚举读未知、
全角数字读默认、列表垃圾前缀藏真行、变体标点标签分裂。
现敏感键委托 privacy 明文字段、覆盖线委托 principal、影子
键剥包裹同判、枚举委托 retention 影子词、全角数字 NFKC、
列表宽扫收集判定行、召回折叠变体标点归一。

recall-check-c 20261228 残留：包裹/编码拼写召回不到裸名、
垃圾/重复前缀超万行藏真行。现折叠解码委托 protocol、剥
包裹与尾变体点、owners/tags/str_list 宽扫收集判定行。
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
import math
import re
import time
import unicodedata
from itertools import islice
from typing import Any, Optional
from src.common.upgrade_value import judged_flag
from src.common.policy_value import is_variation_selector
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
judged_memory_space = _failure_space_or_none
judged_memory_method = _failure_method_or_none
judged_memory_params = _failure_params_judged
memory_error_parts = _fallback_error_parts

__all__ = [
    "clean_context",
    "judged_access_count",
    "judged_bytes",
    "judged_embedding",
    "judged_metadata",
    "judged_char_limit",
    "judged_count",
    "judged_duration_ms",
    "judged_enum",
    "judged_flag",
    "judged_id",
    "judged_identity",
    "judged_interval",
    "judged_limit",
    "judged_score",
    "judged_str_list",
    "judged_text",
    "judged_text_or_none",
    "judged_timestamp",
    "judged_memory_method",
    "judged_memory_params",
    "judged_memory_space",
    "memory_error_parts",
    "recall_fold",
    "judged_recall_limit",
    "judged_recall_query",
    "judged_recall_owners",
    "judged_recall_moment",
    "judged_recall_enum",
    "judged_recall_tags",
]
# Normalised (lowercase, separators/camel humps removed) sensitive keys.
_SENSITIVE = {
    "token", "approvalid", "password", "passwd", "secret", "apikey",
    "authorization", "credential", "credentials", "privatekey",
    "accesstoken", "refreshtoken", "authtoken", "sessiontoken",
    "clientsecret", "accesskey", "secretkey", "auth", "bearer",
    "cookie", "session", "otp",
    # credential-check-f: password/key synonyms rode into imported
    # records (pwd is already a password synonym in browser_tools).
    "pwd", "passphrase", "passcode", "totp", "cvv", "mnemonic",
    "seedphrase", "recoverycode", "mfacode", "encryptionkey",
    "signingkey",
    # redteam-check-n: glued auth/session key spellings rode
    # audit/import records beside the segmented forms.
    "authkey", "sessionkey",
    # memory-check-h: jwt/signature/csrf/dsn and credential-
    # bearing connection spellings rode context/metadata.
    "jwt", "signature", "csrf", "dsn", "databaseurl",
    "connectionstring",
}
_SENSITIVE_SUFFIXES = (
    "apikey", "accesstoken", "refreshtoken", "authtoken",
    "sessiontoken", "clientsecret", "secretkey", "privatekey",
    "password", "passwd", "authorization", "credential",
    "credentials", "passphrase", "passcode", "pwd",
    "databaseurl", "connectionstring",
)
_SENSITIVE_SEGMENTS = {
    "token", "password", "passwd", "secret", "auth", "bearer",
    "cookie", "session", "otp", "credential", "credentials",
    "pwd", "passphrase", "passcode", "totp", "cvv", "mnemonic",
    "jwt", "signature", "csrf", "dsn",
}
_RAW_SLACK = 1024
_CONTEXT_NODES = 10000
_CONTEXT_CHARS = 1000000
_TIMESTAMP_MAX = 253402300799.0  # 9999-12-31


def _secret(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # Split secret (``s.k-<token>``) is the same secret; judgement
    # delegates to the grant authority (memory-check-g 20261228:
    # it rode body text/context/str_list past the exact scan).
    # Windowed so a 100k body never builds unbounded candidates;
    # overlap exceeds any secret token length.
    from src.common.grant_value import _split_secret
    if len(text) <= 20000:
        return _split_secret(text)
    return any(_split_secret(text[i:i + 20000])
               for i in range(0, len(text), 19000))


def _shadow_fold(text: str) -> str:
    from src.common.principal_names import shadow_fold_text
    return shadow_fold_text(text)


_is_variation_selector = is_variation_selector  # sole authority (ci-other-cluster-a18)


def _unsafe(text: str, *, multiline: bool = True,
            identity: bool = False) -> bool:
    # PUA/unassigned shadow glyphs and a leading combining mark
    # are second visual spellings (grant authority judgement);
    # they rode memory text/identity/context (memory-check-g).
    from src.common.grant_value import _leading_mark, _shadow_glyph
    if _shadow_glyph(text) or _leading_mark(text.strip()):
        return True
    # Combining overlay/strikethrough marks split one visual
    # name into a second identity (memory-check-i: a+U+0336lice
    # rode identity/text/context key beside alice and won the
    # dedup); judgement delegates to the principal authority.
    # Combining accents (cafe+U+0301) keep.
    from src.common.principal_names import overlay_mark_refused
    if overlay_mark_refused(text):
        return True
    # Blank glyphs (Hangul/Khmer fillers, Braille blank) render
    # as nothing: a second invisible spelling in body text
    # (memory-check-h; identity already refused them).
    if any(ch in "\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0"
           for ch in text):
        return True
    prev = ""
    for ch in text:
        if multiline is True and ch in "\n\t\r":
            prev = ch
            continue
        if ch in JOINER_CHARS:  # ZWNJ/ZWJ: names, emoji
            if identity:
                return True
            prev = ch
            continue
        if ch == "\u034f":  # combining grapheme joiner: invisible
            return True
        if _is_variation_selector(ch):
            # Legitimate only as emoji presentation selector in body
            # text; in identity/labels it splits shadow spellings.
            if identity or not prev or ord(prev) < 0x2000:
                return True
            prev = ch
            continue
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
        prev = ch
    return False


def _judged_cap(cap: Any, maximum: int, default: Optional[int] = None):
    if type(cap) is not int or type(maximum) is not int \
            or not 1 <= cap <= maximum:
        return default
    return cap


def _exact_text(value: Any, cap: int,
                identity: bool = False) -> Optional[str]:
    """Exact bounded non-secret text, stripped; raw length first."""
    if type(value) is not str or len(value) > cap + _RAW_SLACK:
        return None
    text = value.strip()
    if not text or len(text) > cap \
            or _unsafe(text, identity=identity) or _secret(text):
        return None
    return text


def judged_text(value: Any, what: str, cap: int = 10000) -> str:
    judged_cap = _judged_cap(cap, 1000000)
    text = _exact_text(value, judged_cap) if judged_cap else None
    if text is None:
        raise ValueError(f"invalid memory {what}")
    return text


def judged_text_or_none(value: Any, cap: int = 100000) -> Optional[str]:
    judged_cap = _judged_cap(cap, 1000000)
    return _exact_text(value, judged_cap) if judged_cap else None


def _judged_identity(value: Any) -> Optional[str]:
    """One memory identity: grant authority folds/refuses second
    spellings (fullwidth/human:/namespace/ADS/encoded/Windows/
    traversal/reserved), casefold makes case one bucket, edge or
    double dots are label shadows (memory-check-g 20261228:
    every spelling was its own memory bucket beside the bare
    name, so recall/delete for alice never saw ＡＬＩＣＥ)."""
    text = _exact_text(value, 256, identity=True)
    if text is None or any(ch.isspace() or ord(ch) < 32
                           for ch in text):
        return None
    from src.common.grant_value import grant_id_or_none
    judged = grant_id_or_none(text)
    if judged is None or judged.startswith(".") \
            or judged.endswith(".") or ".." in judged \
            or any(ch.isspace() for ch in judged):
        return None
    return judged.casefold()


def judged_identity(value: Any) -> Optional[str]:
    """Space/employee/project identity: one canonical spelling."""
    return _judged_identity(value)


def _judged_default_int(value: Any, fallback: int, lo: int, hi: int) -> int:
    if type(value) is not int or type(lo) is not int \
            or type(hi) is not int or not lo <= value <= hi:
        return fallback
    return value


def judged_char_limit(value: Any, default: int) -> int:
    fallback = _judged_default_int(default, 10000, 1, 1000000)
    if type(value) is not int or not 1 <= value <= 1000000:
        return fallback
    return value


def _exact_number(value: Any) -> Optional[float]:
    """Exact int/float to finite float; giant ints never crash."""
    if type(value) is int:
        if value.bit_length() > 63:
            return None
        return float(value)
    if type(value) is float and math.isfinite(value):
        return value
    return None


def judged_bytes(value: Any, default: int) -> int:
    fallback = _judged_default_int(default, 0, 0, 1 << 62)
    if type(value) is int and value.bit_length() > 63:
        return (1 << 62) if value > 0 else fallback
    number = _exact_number(value)
    if number is None or number <= 0:
        return fallback
    return min(int(number), 1 << 62)


def judged_interval(value: Any, default: float) -> float:
    fallback_number = _exact_number(default)
    fallback = fallback_number if fallback_number is not None \
        and 0 < fallback_number <= 86400 else 60.0
    number = _exact_number(value)
    return number if number is not None and 0 < number <= 86400 else fallback


def judged_id(value: Any) -> Optional[str]:
    return _judged_identity(value)


def judged_str_list(value: Any, cap: int = 200) -> list:
    judged_cap = _judged_cap(cap, 10000, default=200)
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) in (set, frozenset):
        # Bounded scan: never sort an unbounded set.
        value = sorted(
            (v for v in islice(value, 10000) if type(v) is str),
            key=lambda v: v)
    if type(value) not in (list, tuple):
        return []
    out = []
    seen = set()
    total = 0
    # Garbage/duplicate prefix rows never eat the cap and hide
    # real rows behind them (recall-check-b: 500 empty lessons
    # hid the real one); scan bounded, collect cap valid rows.
    for item in islice(value, 100000):
        if len(out) >= judged_cap:
            break
        text = judged_text_or_none(item, cap=10000)
        # Shadow duplicates (GPU/gpu/ＧＰＵ, café/cafe+mark,
        # alice.bob/alice•bob) are one tag; first spelling
        # wins (memory-check-g/i).
        folded = recall_fold(text) if text else ""
        if text and folded not in seen \
                and total + len(text) <= 200000:
            seen.add(folded)
            total += len(text)
            out.append(text)
    return out


def judged_limit(value: Any, default: int = 10, cap: int = 10000) -> int:
    judged_cap = _judged_cap(cap, 1000000)
    if judged_cap is None:
        return _judged_default_int(default, 10, 0, 1000000)
    fallback = _judged_default_int(default, 10, 0, judged_cap)
    if type(value) is not int:
        return fallback
    # Negative page size reads none, like explicit 0
    # (memory/recall faces; ci45).
    return min(judged_cap, max(0, value))


def judged_count(value: Any, default: int, lo: int = 1,
                 hi: int = 100000) -> int:
    judged_lo = _judged_default_int(lo, 1, 0, 1000000)
    judged_hi = _judged_default_int(hi, 100000, judged_lo, 10000000)
    fallback = _judged_default_int(default, judged_lo, judged_lo, judged_hi)
    if type(value) is not int:
        return fallback
    return min(judged_hi, max(judged_lo, value))


def _score_number(value: Any) -> Optional[float]:
    if type(value) is str:
        if len(value) > 64 or "_" in value:
            return None
        # Fullwidth digits/dot are the same number (memory-
        # check-i: ０.９ read the default, ９ duration read 0);
        # NFKC folds them, garbage still refuses.
        folded = unicodedata.normalize("NFKC", value).strip()
        if not folded.isascii():
            return None
        try:
            number = float(folded)
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return _exact_number(value)


def judged_score(value: Any, default: float = 0.5) -> float:
    fallback_number = _exact_number(default)
    fallback = min(1.0, max(0.0, fallback_number)) \
        if fallback_number is not None else 0.5
    number = _score_number(value)
    if number is None:
        return fallback
    return min(1.0, max(0.0, number))


def judged_enum(value: Any, enum_cls: Any, what: str) -> Any:
    from enum import Enum, EnumType
    if not (type(enum_cls) is EnumType and issubclass(enum_cls, Enum)):
        return None
    if type(value) is enum_cls:
        return value
    if type(value) is str and len(value) <= 256:
        # Shadow/case/fullwidth spellings are the same member
        # (memory-check-h: SUCCESS/ｓｕｃｃｅｓｓ crashed the
        # write/read face while recall already folded them);
        # a fold matching two members is ambiguous, never a
        # silent first-wins pick.
        folded = recall_fold(value)
        # Wrapped/leet spellings ([success]/success。/succ355)
        # are the same member (memory-check-i: stock terminal
        # rows read unknown); shadow word delegates to the
        # retention authority.
        from src.common.retention_value import shadow_word
        shadow = shadow_word(value)
        matches = [member for member in enum_cls
                   if folded and (folded in (
                       recall_fold(member.value)
                       if type(member.value) is str else "",
                       recall_fold(member.name))
                       or shadow and shadow in (
                           shadow_word(member.value)
                           if type(member.value) is str else "",
                           shadow_word(member.name)))]
        if len(matches) == 1:
            return matches[0]
    raise ValueError(f"invalid memory {what}")


def judged_timestamp(value: Any, default: float = 0.0) -> float:
    fallback_number = _exact_number(default)
    # A negative exact default is the caller's garbage sentinel
    # (Episode end_time=-1 -> None); honour it instead of
    # clamping to 0, which fabricated an epoch end time.
    fallback = fallback_number if fallback_number is not None \
        and fallback_number <= _TIMESTAMP_MAX else 0.0
    number = _exact_number(value)
    # Memory timestamps are past facts; far-future stamps are forged
    # (300s clock-skew tolerance, same as other authorities).
    return number + 0.0 if number is not None \
        and 0 <= number <= min(_TIMESTAMP_MAX, time.time() + 300) \
        else fallback


def judged_duration_ms(value: Any) -> float:
    if type(value) is int and value.bit_length() > 63:
        return 86400000.0 if value > 0 else 0.0
    number = _score_number(value)
    if number is None:
        return 0.0
    return min(86400000.0, max(0.0, number))


def _sensitive_key(key: Any) -> bool:
    if type(key) is not str or len(key) > 512:
        return True
    # Synonym/leet sensitive keys (magic_link/invite_code/
    # p@ssword/t0ken) rode context/metadata (memory-check-i);
    # plaintext-field judgement delegates to privacy authority.
    from src.common.privacy_value import _is_plaintext_field
    # Generic key/value are ordinary memory context keys
    # (memory-check-g dedup定版), not plaintext secret fields
    # on this face; leet/synonym spellings still drop.
    _plain = "".join(ch for ch in _shadow_fold(key).lower()
                     if ch.isalnum())
    if _plain not in ("key", "value") and _is_plaintext_field(key):
        return True
    # Fullwidth/homoglyph sensitive keys (ｔoken, t+CYRILLIC-o+ken,
    # ＡpiKey) rode context past the ASCII table (memory-check-g);
    # shadow fold delegates to the principal authority.
    folded = _shadow_fold(key)
    # Encoded sensitive keys (%74oken, &#116;oken, \u0074oken)
    # rode context past the plain table (memory-check-h);
    # decoded key identity delegates to the protocol authority.
    from src.common.protocol_value import _decoded_fold_key
    decoded = _decoded_fold_key(key)
    for source in (folded, decoded):
        normalised = "".join(
            ch for ch in source.lower() if ch.isalnum())
        if normalised in _SENSITIVE \
                or normalised.endswith(_SENSITIVE_SUFFIXES):
            return True
    segments = [seg.lower()
                for source in (key, folded, decoded) for seg in
                re.split(r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])",
                         source)
                if seg]
    return any(seg in _SENSITIVE_SEGMENTS for seg in segments)


class _MemoryBudget:
    def __init__(self) -> None:
        self.nodes = _CONTEXT_NODES
        self.chars = _CONTEXT_CHARS

    def take(self, chars: int = 0) -> bool:
        if self.nodes <= 0 or chars > self.chars:
            return False
        self.nodes -= 1
        self.chars -= chars
        return True


def _clean(value: Any, budget: _MemoryBudget, depth: int = 0) -> Any:
    if depth > 6 or not budget.take():
        return None
    if type(value) is dict:
        out = {}
        seen_keys = set()
        # Garbage/sensitive prefix rows never eat the cap and
        # hide real keys behind them (memory-check-h: 1000
        # token_* rows hid the real key); scan bounded,
        # collect cap valid keys, same as judged_str_list.
        for key, item in islice(value.items(), 10000):
            if len(out) >= 1000:
                break
            if type(key) is not str or len(key) > 512 \
                    or _unsafe(key, multiline=False, identity=True) \
                    or _secret(key) or _sensitive_key(key):
                continue
            canonical = key.strip()
            # Shadow/encoded duplicate keys (Key/key/ｋey/%6bey)
            # are one key; first row wins (memory-check-g/h).
            # Wrapped/trailing-variant spellings ([author]/
            # author。) are the same key too (memory-check-i);
            # decoded identity delegates to protocol authority.
            # Distinct separators (my-key/my_key) keep.
            from src.common.protocol_value import _decoded_fold_key
            shadow = canonical.strip("[](){}<>\u00ab\u00bb")
            shadow = shadow.rstrip("\u3002\u2022\u00b7\u30fb")
            folded = _decoded_fold_key(shadow)
            if not canonical or folded in seen_keys:
                continue
            seen_keys.add(folded)
            cleaned = _clean(item, budget, depth + 1)
            if cleaned is not _DROP:
                out[canonical] = cleaned
        return out
    if type(value) in (list, tuple):
        out = []
        # Garbage prefix rows never eat the cap and hide real
        # rows behind them (memory-check-i: 100 unsafe strings
        # hid the real row); scan bounded, collect cap judged
        # rows, legitimate None keeps its place.
        for item in islice(value, 10000):
            if len(out) >= 100:
                break
            cleaned = _clean(item, budget, depth + 1)
            if cleaned is not _DROP:
                out.append(cleaned)
        return out
    if type(value) is str:
        if not budget.take(len(value)) or _unsafe(value) \
                or _secret(value):
            return _DROP
        return value
    if type(value) is int:
        return value if value.bit_length() <= 63 else None
    if type(value) is float:
        # -0.0 is a non-canonical second spelling of zero.
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is bool or value is None:
        return value
    return _DROP


class _MemoryDrop:
    pass


_DROP = _MemoryDrop()


def clean_context(value: Any) -> dict:
    if value is None:
        return {}
    if type(value) is not dict:
        raise ValueError("invalid memory context")
    return _clean(value, _MemoryBudget())


def judged_metadata(value: Any) -> dict:
    """Memory metadata: mapping only, sensitive keys never ride along."""
    return clean_context(value)


def judged_access_count(value: Any) -> int:
    if type(value) is not int or value < 0:
        return 0
    return min(value, 10**9)


def judged_embedding(value: Any) -> Optional[list]:
    """Embedding vector: finite numbers only, bounded; garbage -> None."""
    if value is None or type(value) not in (list, tuple) \
            or not value or len(value) > 8192:
        return None
    out = []
    for item in value:
        number = _exact_number(item)
        if number is None or abs(number) > 1e6:
            return None
        out.append(number + 0.0)  # -0.0 normalised
    # An all-zero vector has no direction: cosine against it is
    # undefined, so it is no embedding, never a fake match
    # (memory-check-h).
    if not any(out):
        return None
    return out


# ── memory-check-b 20261227: dual-engine memory contracts ──
# Residual faces: memory tool/cli/sleep + working-memory
# envelope/build/unwrap/transport echoed container reprs
# (secrets included), crashed on unhashable method / bare
# params / non-mapping response, error or sidecar outcome,
# and echoed transport/sidecar exception raw text.
# Judgement delegates to failure_value; no second copy.


# ── recall-check 20261228: recall entrance judgement ──

_WRAP_PAIRS = {"[": "]", "(": ")", "{": "}", "\u00ab": "\u00bb",
               '"': '"', "'": "'", "\u201c": "\u201d",
               "\u2018": "\u2019", "\u3010": "\u3011"}


def _unwrapped(value: Any) -> Any:
    """Whole-string wrapping brackets/quotes are not identity
    (recall-check-c: [alice]/[gpu] beside the bare spelling
    recalled nothing).  Inner text keeps its spelling."""
    if type(value) is not str:
        return value
    text = value.strip()
    while len(text) >= 2 and _WRAP_PAIRS.get(text[0]) == text[-1]:
        text = text[1:-1].strip()
    return text


def recall_fold(value: Any) -> str:
    """Judgement spelling for recall matching (key/tag/query/
    subject): shadow fold delegates to the principal authority,
    whitespace collapsed.  Garbage folds to "" (matches nothing);
    stored/display text is never rewritten by this fold."""
    if type(value) is not str or len(value) > 100000:
        return ""
    # recall-check-c: encoded/wrapped spellings recall the
    # bare key/tag/query (alice=20bob / alice%20bob /
    # alice&#32;bob / [gpu] recalled nothing); decoding
    # delegates to the protocol authority, QP same contract
    # as catalog decoded_squashed_key.
    decoded = value
    if any(ch in decoded for ch in "&%\\="):
        from src.common.protocol_value import decoded_identity_text
        decoded = decoded_identity_text(decoded)
        if "=" in decoded:
            decoded = re.sub(
                r"=([0-9a-fA-F]{2})",
                lambda m: chr(int(m.group(1), 16)), decoded)
    folded = _shadow_fold(_unwrapped(decoded.strip()))
    # Variant punctuation is the same separator (memory-
    # check-i: alice•bob tag never matched alice.bob recall);
    # fold the catalog variant table to a dot.
    for ch in ("\u3002\uFF61\u2010\u2011\u2012\u2013\u2014"
               "\u2212\u00B7\u30FB\u2022\u2236\uA789\u16EB"
               "\u0701\u2027\u02F8\u02CD\u2982\u02D0\u02D1"
               "\u29C2\u2015\u2E31\u0589\u0964\u2237\u2038"
               "\u2E3A\u2E3B\u2044\u2215\u29F8\u29F5\u2571"
               "\u2572\u2216"):
        folded = folded.replace(ch, ".")
    # Trailing variant dot is edge punctuation, not identity
    # (gpu。/gpu• folded to gpu. and missed bare gpu).
    return " ".join(folded.split()).rstrip(".")


def judged_recall_limit(value: Any, default: int = 5,
                        cap: int = 1000) -> int:
    """Recall page size: exact int clamped [0, cap]; garbage,
    bool and evil subclasses read the default, never crash
    int() and never widen past the cap.  0 means recall none."""
    judged_cap = _judged_cap(cap, 100000, default=1000)
    fallback = _judged_default_int(default, 5, 0, judged_cap)
    if type(value) is not int:
        return fallback
    # recall-check: a negative page size recalls none, like
    # explicit 0; clamping it to 1 leaked one row.
    return min(judged_cap, max(0, value))


def judged_recall_query(value: Any, cap: int = 2000) -> Optional[str]:
    """Recall query text or None: exact bounded non-secret text;
    a container/number query is never str()-ified into a search."""
    return judged_text_or_none(value, cap=cap)


def judged_recall_owners(value: Any) -> list:
    """Recall owner set: a bare string is ONE owner, exact
    containers only (evil iteration hooks never fabricate an
    owner), each judged to one identity, shadow duplicates
    folded, bounded scan."""
    if type(value) is str:
        judged = judged_identity(_unwrapped(value))
        return [judged] if judged else []
    if type(value) not in (list, tuple, set, frozenset):
        return []
    out = []
    seen = set()
    for item in islice(value, 100000):
        judged = judged_identity(_unwrapped(item))
        if judged and judged not in seen:
            seen.add(judged)
            out.append(judged)
            if len(out) >= 1000:
                break
    return out


def judged_recall_moment(value: Any) -> Optional[Any]:
    """Exact datetime as aware UTC, or None for garbage.

    Tampered created/expires stamps crashed recall comparisons
    (str vs datetime, naive vs aware) and a far-future created
    stamp won every recall; callers judge stamps through here
    and treat garbage/future as epoch or fail-closed."""
    from datetime import datetime, timezone
    if type(value) is not datetime:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    try:
        return value.astimezone(timezone.utc)
    except Exception:  # broken tzinfo hooks too (a27)
        return None  # extreme stamp, UTC out of range (a26)


def judged_recall_enum(value: Any, enum_cls: Any) -> Optional[Any]:
    """Recall enum or None: exact member, or exact text whose
    shadow fold matches a member value/name (fullwidth/case/
    combining spellings recall the same tier/scope/type/outcome;
    recall-check-b: ``ｌ7``/``ｌｏｎｇ＿ｔｅｒｍ``/``ｓｕｃｃｅｓｓ``
    recalled nothing).  Evil subclasses and garbage read None,
    never widen."""
    from enum import Enum, EnumType
    if not (type(enum_cls) is EnumType and issubclass(enum_cls, Enum)):
        return None
    if type(value) is enum_cls:
        return value
    if type(value) is not str or len(value) > 256:
        return None
    folded = recall_fold(value)
    if not folded:
        return None
    from src.common.retention_value import shadow_word
    shadow = shadow_word(value)
    for member in enum_cls:
        if folded in (recall_fold(member.value),
                      recall_fold(member.name)) \
                or shadow and shadow in (
                    shadow_word(member.value)
                    if type(member.value) is str else "",
                    shadow_word(member.name)):
            return member
    return None


def judged_recall_tags(value: Any) -> Optional[set]:
    """Folded recall tag filter, or None = invalid filter.

    A bare string is one tag; exact containers only.  Any
    garbage/empty/secret item invalidates the whole filter --
    previously judged_str_list silently dropped it and the
    recall widened to unfiltered (recall-check-b).  An empty
    container is a legitimate no-constraint filter."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple, set, frozenset):
        return None
    folded = set()
    for item in islice(value, 100000):
        text = judged_text_or_none(item, cap=1000)
        if text is None:
            return None
        folded.add(recall_fold(text))
        if len(folded) > 1000:
            return None
    return folded


def judged_observation(text: Any, evidence: Any,
                       confidence: Any) -> Optional[dict]:
    """Evidence-backed belief (Hindsight audit 20261229, MIT design).

    Hindsight consolidates raw memories into observations only as
    evidence-backed beliefs. Jarvis had no such authority: a single
    anecdote could be injected as a standing belief. An observation
    now needs at least two distinct evidence ids, exact text and an
    exact confidence in [0, 1]; garbage reads None, never a belief.
    Memory is still never a command, never policy."""
    clean = judged_text_or_none(text, cap=2000)
    if clean is None or type(evidence) not in (list, tuple):
        return None
    if type(confidence) not in (int, float) \
            or isinstance(confidence, bool):
        return None
    conf = float(confidence)
    if not math.isfinite(conf) or not 0.0 <= conf <= 1.0:
        return None
    ids = []
    for item in islice(evidence, 100):
        ident = judged_id(item)
        if ident is None:
            return None
        if ident not in ids:
            ids.append(ident)
    if len(ids) < 2:
        return None
    return {"text": clean, "evidence": ids, "confidence": conf}


def observation_may_inject(value: Any) -> bool:
    """Re-judge before injection; a stored dict is never trusted."""
    if type(value) is not dict:
        return False
    return judged_observation(value.get("text"),
                              value.get("evidence"),
                              value.get("confidence")) is not None


_PRIVATE_OPEN = "<private>"
_PRIVATE_CLOSE = "</private>"


def strip_private_blocks(value: Any) -> Optional[str]:
    """Text with <private>...</private> blocks removed, or None.

    Learned design (Apache-2.0, thedotmack/claude-mem): private blocks
    in prompt/tool text are removed before storage, search and sync.
    Sole authority here.  Case-insensitive tags, nesting counted, an
    unclosed private tag drops the rest of the text (fail-closed --
    never store what the owner marked private), garbage reads None.
    """
    if type(value) is not str:
        return None
    lowered = value.lower()
    out = []
    pos = 0
    depth = 0
    while pos < len(value):
        if depth == 0:
            nxt = lowered.find(_PRIVATE_OPEN, pos)
            if nxt == -1:
                out.append(value[pos:])
                break
            out.append(value[pos:nxt])
            depth = 1
            pos = nxt + len(_PRIVATE_OPEN)
        else:
            nxt_open = lowered.find(_PRIVATE_OPEN, pos)
            nxt_close = lowered.find(_PRIVATE_CLOSE, pos)
            if nxt_close == -1:
                break
            if nxt_open != -1 and nxt_open < nxt_close:
                depth += 1
                pos = nxt_open + len(_PRIVATE_OPEN)
            else:
                depth -= 1
                pos = nxt_close + len(_PRIVATE_CLOSE)
    return "".join(out)


_MEMORY_OPS = ("remember", "recall", "improve", "forget")
_MEMORY_SCOPES = ("session", "permanent")


def judged_memory_operation(op: Any, scope: Any,
                            session_id: Any = None,
                            target: Any = None) -> Optional[dict]:
    """Memory operation judgement (Cognee audit 20261229).

    Cognee (topoteretes/cognee, Apache-2.0, NOTICE retained in
    docs/COGNEE-AUDIT-20261229.md) exposes exactly four operations
    -- remember/recall/improve/forget -- over session vs permanent
    memory, with forget scoped to an item, a dataset, or all.
    Jarvis had no such authority: a garbage op/scope or an
    ambiguous forget target could widen into deleting everything.
    Exact op and scope only; session requires an exact session id,
    permanent forbids one; forget requires exactly one exact
    target (item xor dataset xor all=True), garbage or ambiguity
    reads None, never "all". Non-forget ops take no target."""
    if type(op) is not str or op not in _MEMORY_OPS:
        return None
    if type(scope) is not str or scope not in _MEMORY_SCOPES:
        return None
    if scope == "session":
        sid = judged_id(session_id)
        if sid is None:
            return None
    else:
        if session_id is not None:
            return None
        sid = None
    if op != "forget":
        if target is not None:
            return None
        return {"op": op, "scope": scope, "session_id": sid,
                "target": None}
    if type(target) is not dict or len(target) != 1:
        return None
    key = next(iter(target))
    if key == "all":
        if target["all"] is not True:
            return None
        judged_target = {"all": True}
    elif key in ("item", "dataset"):
        ident = judged_id(target[key])
        if ident is None:
            return None
        judged_target = {key: ident}
    else:
        return None
    return {"op": op, "scope": scope, "session_id": sid,
            "target": judged_target}


def memory_operation_may_run(value: Any) -> bool:
    """Re-judge before running; a stored dict is never trusted."""
    if type(value) is not dict:
        return False
    return judged_memory_operation(
        value.get("op"), value.get("scope"),
        session_id=value.get("session_id"),
        target=value.get("target")) is not None


# MemPalace audit (2026-12-29, MIT design learned, no code
# copied): verbatim storage is their headline, and their own
# correction note admits the compressed AAAK mode regresses
# (84.2% vs 96.6% raw).  Jarvis had no provenance authority,
# so a summary could be presented as the user's exact words.
_MEMORY_PROVENANCE = frozenset(
    {"verbatim", "raw", "aaak", "compressed", "summary",
     "extract"})
_VERBATIM_PROVENANCE = frozenset({"verbatim", "raw"})


def judged_memory_provenance(value: Any) -> Optional[str]:
    """Exact memory provenance mode or None: only the exact
    lowercase spellings count; case/fullwidth/padded variants
    and evil subclasses read None, never default to verbatim."""
    if type(value) is not str:
        return None
    return value if value in _MEMORY_PROVENANCE else None


def provenance_may_claim_verbatim(value: Any) -> bool:
    """True only for exact verbatim/raw provenance; lossy
    modes and garbage may never be quoted as exact words."""
    return judged_memory_provenance(value) in _VERBATIM_PROVENANCE
