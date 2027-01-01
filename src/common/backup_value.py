"""备份形状判定唯一权威（backup-check-b 20261226）。

sidecar/归档头是不可信输入：``encrypted="false"`` 绝不真值读成
已加密（假加密比明文更危险），容器绝不 str() repr 骑行进
backup_id/checksum/description，裸串 sources/exclude_names 绝不
逐字拆（拆了 ``backups`` 就排除不掉备份目录、备份套备份）。
通用旗标/计数/文本判定委托 upgrade_value/sanitize_value，
尺寸委托 size_value，不另立副本。坏形状读 None 由调用方按
各自口径拒绝（直构 ValueError、sidecar 跳过、读面清洗）。
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import math
import time
import unicodedata
from enum import Enum
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Optional

from src.common.sanitize_value import judged_text
from src.common.upgrade_value import judged_count, judged_flag
from src.common.policy_value import exact_bool_or_none
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import JOINER_NEWLINE_TAB_CHARS
from src.common.policy_value import FLOAT_CLASS_NAMES
from src.common.policy_value import KIND_VALUE_KEYS
from src.common.policy_value import RAISE_VERDICT_KEYS
from src.common.policy_value import EMPTY_OR_WILDCARD_IDS
from src.common.distill_value import pii_shaped as _pii_text
from src.common.distill_value import bare_email_text as _bare_email
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
from src.common.policy_value import BINARY_FLAG_VALUES
from src.common.policy_value import BLACK_LENTICULAR_BRACKET_PAIR
from src.common.policy_value import CORNER_BRACKET_PAIR
from src.common.policy_value import GUILLEMET_PAIR
from src.common.policy_value import PARENTHESIS_PAIR
from src.common.policy_value import SQUARE_BRACKET_PAIR
from src.common.policy_value import WHITE_CORNER_BRACKET_PAIR
judged_backup_space = _failure_space_or_none
judged_backup_method = _failure_method_or_none
backup_error_parts = _fallback_error_parts

__all__ = [
    "clean_backup_metadata", "judged_backup_id", "judged_bool",
    "judged_checksum", "judged_enum", "judged_exclude_names",
    "judged_flag", "judged_optional_id", "judged_optional_path_text", "judged_size",
    "judged_sources", "judged_text_or_empty", "judged_timestamp",
    "judged_count", "judged_backup_path", "judged_backup_sources",
    "judged_backup_manifest", "judged_passphrase",
    "judged_json_object", "judged_kdf_iterations",
    "judged_encryption_format",
]

_TIMESTAMP_CAP = 4102444800.0  # 2100-01-01 UTC
_ENCRYPTION_FORMATS = frozenset({"age", "legacy-lhbak", "plain"})
_SENSITIVE_KEYS = frozenset({
    "token", "approval_id", "password", "passphrase", "secret",
    "api_key", "apikey", "access_token", "refresh_token",
    "private_key", "credential", "credentials", "authorization",
})


def judged_encryption_format(value: Any) -> Optional[str]:
    """Known encryption format only (drill-check-e).

    Metadata already refused unknown formats; the drill record
    read any label (``garbage`` / ``aes-256``) as its format.
    One authority for the format vocabulary.
    """
    if type(value) is not str or len(value) > 64:
        return None
    fmt = unicodedata.normalize("NFKC", value).strip().casefold()
    if fmt in _ENCRYPTION_FORMATS:
        return fmt
    # backup-check-i: wrapped/variant/leet format ([age] /
    # age。 / 4ge) read unknown phantom while stock rows
    # carried it; shadow word delegates retention authority.
    from src.common.catalog_value import squashed_key
    from src.common.retention_value import shadow_word
    word = shadow_word(value)
    for known in _ENCRYPTION_FORMATS:
        if word and word == squashed_key(known):
            return known
    return None


def _exact_text(value: Any, limit: int = 4096) -> Optional[str]:
    if type(value) is not str or len(value) > limit:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def _shadow_text(text: str) -> bool:
    # backup-check-h: invisible filler glyphs (Hangul/Braille
    # blank, object replacement) rode labels/paths/metadata
    # as a second visual identity; delegate path authority.
    from src.common.path_value import filler_or_noncharacter
    if filler_or_noncharacter(text):
        return True
    if text and unicodedata.category(text[0]).startswith("M"):
        return True
    for ch in text:
        if ch in JOINER_NEWLINE_TAB_CHARS:
            continue
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES:
            return True
        if 0xFDD0 <= ord(ch) <= 0xFDEF or (ord(ch) & 0xFFFE) == 0xFFFE:
            return True
    return False


def _secret_text(text: str) -> bool:
    from src.common.audit_value import _split_secret
    from src.common.distill_value import secret_shaped
    from src.common.session_value import secret_shaped_text
    # backup-check-h: quoted-printable secret (=73k-...) rode
    # text/metadata/json/path while plain secret refused;
    # QP/entity/percent judgement delegates distill authority.
    if secret_shaped(text) or secret_shaped_text(text) \
            or _split_secret(text):
        return True
    compact = "".join(
        ch for ch in text
        if ch not in "./|:_@#+=~ \t"
        and not unicodedata.category(ch).startswith("M"))
    return secret_shaped_text(compact)


def _clean_text(value: Any, limit: int = 4096) -> Optional[str]:
    text = _exact_text(value, limit)
    if text is None or _shadow_text(text):
        return None
    # backup-check-k: bare email text read secret-shaped and
    # refused while id/principal faces keep it; labelled
    # bank/pin/PII text (bank_account-<digits> / pin code /
    # magic_link-<value>) rode beside mascot/grant faces
    # that refused it; labelled judgement delegates mascot.
    if _bare_email(text):
        return text
    from src.common.mascot_value import _labelled_bad_text
    if _secret_text(text) or _pii_text(text) \
            or _labelled_bad_text(text):
        return None
    return text


def judged_backup_id(value: Any) -> Optional[str]:
    # backup-check-f: namespace/reserved/Windows/ADS/encoded/
    # shadow spellings were a second backup identity beside
    # the bare id; component judgement delegates path_value,
    # reserved/namespace delegates principal_names.
    from src.common.path_value import component_or_none
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity)
    text = _exact_text(value, 1024)
    if text is None:
        return None
    # backup-check-h: NBSP-wrapped spelling stripped to the
    # bare id, ideographic-dot/unicode-hyphen and QP identity
    # (alice=26bob) posed as a second backup beside it.
    if any(unicodedata.category(ch) == "Zs" and ch != " "
           for ch in text) or any(
               ch in text for ch in
               "\u3002\uff61\u2010\u2011\u2012\u2013\u2014"
               "\u2015\u2212\u00b7\u30fb"):
        return None
    import re as _re
    if _re.search(r"=[0-9A-Fa-f]{2}", text):
        return None
    text = text.strip(" \t")
    if not text or "%" in text and any(
            c in "0123456789abcdefABCDEF"
            for c in text.split("%", 1)[1][:2]):
        return None
    if _shadow_text(text):
        return None
    # drill-check-d: edge/wrapped/entity/device/injection
    # spellings (``(b1)`` / ``.b1`` / ``&#98;1`` / ``conin$``
    # / ``b1;rm``) posed as a second backup identity beside
    # the bare id and a drill on it read passed; identity
    # shape/edge delegates principal_names.
    if identity_shape_refused(text) \
            or identity_edge_refused(text) \
            or any(ch in text for ch in ";|<>?#,"):
        return None
    # backup-check-i: variant-dot (alice•bob) and overlay
    # (a̶lice) spellings posed as a second backup beside the
    # bare id; variant delegates catalog, overlay principal.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused
    if _encoded_variant_refused(text) or overlay_mark_refused(text):
        return None
    # backup-check-j: bare email identity read secret-shaped
    # and refused, while principal/restore faces keep it;
    # labelled/namespace forms already refused above.
    if _bare_email(text):
        return text
    # backup-check-k: non-ASCII namespace (human+CJK+alice)
    # and leet reserved (nu11/gl0bal_legacy) spellings posed
    # as a second backup beside the bare id; namespace
    # delegates compliance, leet-reserved mascot.
    # backup-check-l: space namespace/leet identity
    # (lead human+CJK+alice / team nu11) rode beside the
    # bare id while the joined spelling already refused;
    # each whitespace token judges by grant authority
    # (report-check-l pattern, symbol tokens keep).
    from src.common.grant_value import (
        _identity_shape_refused as _grant_shape_refused)
    if any(any(ch.isalnum() for ch in token)
           and _grant_shape_refused(token)
           for token in text.split()):
        return None
    from src.common.compliance_value import _namespace_rest
    from src.common.mascot_value import _leet_reserved
    if _namespace_rest(text) is not None or (
            any(ch.isdigit() for ch in text)
            and _leet_reserved(text)):
        return None
    judged = component_or_none(text)
    if judged is None or reserved_principal_identity(judged):
        return None
    return judged


def judged_optional_id(value: Any) -> Any:
    """None 原样；合法 id 原样；其余 False 哨兵。"""
    if value is None:
        return None
    judged = judged_backup_id(value)
    return judged if judged is not None else False


def judged_timestamp(value: Any) -> Optional[float]:
    # Exact types: evil int/float hooks and giant ints crashed
    # float(); far-future read fresh forever (retention/DR
    # never stale), -0.0 kept non-canonical.  Duration callers
    # share this: 7-day horizon still covers real durations.
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= _TIMESTAMP_CAP:
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0 \
            or out > time.time() + 7 * 86400:
        return None
    return out + 0.0


def judged_size(value: Any) -> Optional[int]:
    """字节/文件计数：非 bool 整数 0..2^63-1（大备份不封 1e9）。"""
    return int_in_range_or_default(value, 0, 2**63 - 1, None)


def judged_checksum(value: Any) -> Optional[str]:
    """空串=未校验；其余只认真 SHA-256 归一小写（委托 hash 权威）。

    备份 checksum 生产者只有 _compute_checksum 的 sha256；
    ``hello``/``abc123``/63 位/带前缀垃圾此前照进记录与读面，
    大写同摘要不归一则校验永远误判不符（checksum-check-c）。
    """
    if value is None or (type(value) is str and value == ""):
        return ""
    from src.common.hash_value import judged_sha256
    return judged_sha256(value)


judged_bool = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


def judged_text_or_empty(value: Any) -> str:
    if value is None:
        return ""
    text = _clean_text(value, 8192)
    return text if text is not None else ""


def judged_optional_path_text(value: Any) -> Any:
    """None 原样；非空文本/Path 转文本；其余 False 哨兵。"""
    if value is None:
        return None
    text = _clean_path_text(value)
    return text if text is not None else False


def judged_enum(value: Any, enum_cls: type) -> Optional[Enum]:
    if isinstance(value, enum_cls):
        return value
    raw = enum_raw_or_none(value)
    text = judged_text(raw)
    if text is None:
        return None
    try:
        return enum_cls(text.strip())
    except ValueError:
        pass
    # backup-check-h: entity/percent enum spelling read
    # unknown (phantom source) while shadow spelling folded
    # to the true word; decode delegates protocol authority.
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text.strip())
    if decoded != text.strip():
        try:
            return enum_cls(decoded)
        except ValueError:
            pass
    # backup-check-i: wrapped/variant/leet enum ([local] /
    # local。 / l0cal) read unknown phantom source; shadow
    # word delegates retention, key squash delegates catalog.
    from src.common.catalog_value import squashed_key
    from src.common.retention_value import shadow_word
    word = shadow_word(text.strip())
    if word:
        matches = [member for member in enum_cls
                   if squashed_key(str(member.value)) == word]
        if len(matches) == 1:
            return matches[0]
    return None


def judged_sources(value: Any, enum_cls: type) -> Optional[list]:
    """裸串不是来源表；须 list/tuple 且全为合法枚举，去重保序。"""
    if type(value) not in (list, tuple) or len(value) > 256:
        return None
    out: list = []
    for item in value:
        judged = judged_enum(item, enum_cls)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return out


def judged_exclude_names(value: Any) -> Optional[frozenset]:
    """单个名字按单名读（绝不逐字拆）；表须全为顶层名。"""
    if type(value) is str:
        items: Any = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        return None
    if len(items) > 256:
        return None
    out = set()
    seen = set()
    for item in items:
        # Same identity judgement as backup_id: CON/agent:/secret
        # exclude names never matched a real directory, and
        # alice/ALICE/fullwidth were three excludes for one dir.
        name = judged_backup_id(item)
        if name is None:
            return None
        folded = name.casefold()
        if folded in seen:
            continue
        seen.add(folded)
        out.add(name)
    return frozenset(out)


def _clean_value(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 2**63 - 1 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is str:
        return _clean_text(value, 4096)
    if type(value) in (list, tuple):
        # backup-check-h: 300 secret/None rows ate the list
        # cap and hid the true row behind them (whole list
        # dropped); bounded scan collects judged rows to cap.
        out = []
        for scanned, item in enumerate(value):
            if scanned >= 100000 or len(out) >= 256:
                break
            cleaned = _clean_value(item, depth + 1)
            if cleaned is not None:
                out.append(cleaned)
        return out
    if type(value) is dict:
        return clean_backup_metadata(value, _depth=depth + 1)
    return None


def clean_backup_metadata(value: Any, _depth: int = 0) -> dict:
    """metadata 清洗：非 dict 读 {}；敏感键递归剥离；非 JSON 值丢弃；
    encryption_format 只认已知格式文本，其余丢弃不骑行。

    backup-check-f: camel/glued/shadow sensitive keys
    (apiKey/accessToken/pwd/fullwidth) and secret/split-secret/
    shadow values rode verbatim; shadow duplicate keys coexisted;
    unbounded keys/values.  Sensitive judgement delegates
    auth_value, first shadow spelling wins, caps fail-closed.
    """
    from src.common.auth_value import _sensitive_key
    from src.common.catalog_value import decoded_squashed_key
    from src.common.event_value import _sensitive_key as _event_key
    if type(value) is not dict:
        return {}
    out: dict = {}
    seen: set = set()
    # backup-check-g: garbage/secret prefix ate the 256 cap
    # and hid true rows behind it; bounded scan collects
    # judged rows to the cap instead.
    for scanned, (key, item) in enumerate(value.items()):
        if scanned >= 100000 or len(out) >= 256:
            break
        if type(key) is not str or len(key) > 256 \
                or _shadow_text(key) or _secret_text(key):
            continue
        canonical = unicodedata.normalize("NFKC", key).strip()
        # backup-check-h/i: small-caps, wrapped ([author]),
        # variant-tail (author。) and QP (=61uthor) shadow
        # keys beside the bare key were a second metadata
        # identity; key identity delegates catalog authority.
        folded = decoded_squashed_key(canonical)
        # backup-check-j: leet shadow key (4uthor beside
        # author) was a second metadata identity; key
        # identity dual candidate delegates retention
        # shadow word (file1 alone keeps).
        from src.common.retention_value import shadow_word
        identities = {folded, shadow_word(canonical)} - {""}
        if not canonical or not folded or identities & seen:
            continue
        # backup-check-j: token_count is a count, not a
        # credential; sensitive judgement dropped it while
        # params/json faces keep it.
        # backup-check-k: bank_account metadata key rode
        # while json/params dropped it; bank/pin/ssh key
        # judgement delegates mascot secret-key authority.
        from src.common.mascot_value import _secret_key
        if canonical.strip().lower() != "token_count" and (
                canonical.strip().lower() in _SENSITIVE_KEYS
                or _sensitive_key(canonical)
                or _event_key(canonical)
                or _secret_key(canonical, item)):
            continue
        seen.update(identities)
        if folded == "encryptionformat":
            text = _clean_text(item, 64)
            fmt = judged_encryption_format(text) \
                if text is not None else None
            if fmt is not None:
                out["encryption_format"] = fmt
            continue
        cleaned = _clean_value(item, _depth)
        if cleaned is not None or item is None:
            out[canonical] = cleaned
    return out


def _clean_path_text(value: Any) -> Optional[str]:
    """真文本路径：容器/bytes/空/控制/代理字符一律 None，不 repr。"""
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    elif isinstance(value, Path):
        return None
    text = _exact_text(value, 4096)
    # ci49: a path naming a topic (test_wrong_password_...0)
    # is a directory, not a labelled credential; actual
    # secret values in the path still refuse. A42: the
    # longer topic spelling test_missing_password_is_reada0
    # still read as password_<digit-word> labelled secret
    # and refused every backup under such a directory;
    # topic segments probe as a neutral word, while
    # contains_secret still scans the original text.
    from src.common.grant_value import _split_secret as _gs
    from src.common.redaction import contains_secret as _cs
    if text is None:
        return None
    from src.common.path_value import topic_probe_path
    probe = topic_probe_path(text)
    # Store-generated backup filenames are canonical
    # (backup_manager: backup_<unix-seconds>_<uuid4hex[:8]>
    # plus .tar.gz/.tar/.enc/.meta.json/.manifest.json): an
    # all-digit hex suffix (~2.3% of creates) makes the
    # timestamp_digits run read secret-shaped, so restore
    # refused its own generated file_path as invalid metadata
    # (CI 53200894096 shard 18, backup_1798838906_15404991).
    # Probe that exact segment as a neutral word, like topic
    # segments above; contains_secret still scans the
    # original text and every other segment judges as before.
    import re as _re
    probe = _re.sub(
        r"(^|[/\\])backup_[0-9]{10}_[0-9a-f]{8}"
        r"(\.(?:tar\.gz|tar|enc|meta\.json|manifest\.json))?"
        r"(?=[/\\]|$)",
        r"\1backup_generated\2", probe)
    if not text.strip() or "\x00" in text \
            or text != text.strip() or _shadow_text(text) \
            or _cs(text) or _gs(probe) or _secret_text(probe) or any(
                unicodedata.category(ch) == "Zs" and ch != " "
                for ch in text):
        return None
    # backup-check-h: entity spelling (alice&ampbob) rode
    # backup/manifest paths as a second identity beside the
    # decoded name; bare & prose (fish & chips) keeps.
    from src.common.protocol_value import decoded_identity_text
    if decoded_identity_text(text) != text:
        return None
    # backup-check-j: wrapped ([a/b]) and overlay
    # (a\u0336/b) path spellings rode as a second path
    # identity beside the bare path; overlay delegates
    # principal authority.
    from src.common.principal_names import overlay_mark_refused
    if overlay_mark_refused(text):
        return None
    _wrap_pairs = (
        SQUARE_BRACKET_PAIR, GUILLEMET_PAIR, PARENTHESIS_PAIR,
        BLACK_LENTICULAR_BRACKET_PAIR, ("\u300a", "\u300b"),
        CORNER_BRACKET_PAIR, WHITE_CORNER_BRACKET_PAIR,
        ("\u3014", "\u3015"), ("\u3008", "\u3009"))
    if len(text) >= 2 and (text[0], text[-1]) in _wrap_pairs:
        return None
    # backup-check-l: fullwidth separator segment
    # (alice\uff1abob.txt / alice\uff0fbob.txt) rode backup/
    # manifest paths as a second identity beside the
    # ASCII spelling; pure CJK names keep.
    if any(ch in text for ch in
           "\uff1a\uff0f\uff3c\uff0d\uff3f\uff0e"):
        return None
    for part in text.replace("\\", "/").split("/"):
        if len(part) >= 2 and (
                (part[0], part[-1]) in _wrap_pairs):
            return None
        # backup-check-k: namespace/leet-reserved/labelled
        # segment (human+CJK+alice.txt / nu11.txt /
        # bank_account-<digits>.txt) and wrapped stem
        # ([alice].txt) rode backup/manifest paths as a
        # second identity; segment judgement delegates
        # archive authority.
        from src.common.archive_value import (
            _namespace_leet_labelled)
        stem = part.rsplit(".", 1)[0] if "." in part else part
        if _namespace_leet_labelled(part, labelled=False) or (
                len(stem) >= 2
                and (stem[0], stem[-1]) in _wrap_pairs):
            return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def judged_backup_path(value: Any) -> Optional[Path]:
    """备份仓/目标/文件路径：只认 str/Path 真文本，其余 None。"""
    text = _clean_path_text(value)
    return Path(text) if text is not None else None


def judged_backup_sources(value: Any) -> Optional[list]:
    """restic 来源：裸串/Path 是一个来源（绝不逐字拆）；表须全为
    真路径且非空，去重保序。"""
    if type(value) is str or isinstance(value, Path):
        items: Any = [value]
    elif type(value) in (list, tuple) and len(value) <= 256:
        items = list(value)
    else:
        return None
    out: list = []
    for item in items:
        path = judged_backup_path(item)
        if path is None:
            return None
        if path not in out:
            out.append(path)
    return out or None


def judged_backup_manifest(value: Any) -> Optional[dict]:
    """恢复对账清单：非空 dict，键为相对路径（绝不绝对/穿越/盘符），
    值为真 sha256 十六进制（归一小写）。空清单对账必假过，拒绝。"""
    if type(value) is not dict or not value or len(value) > 10000:
        return None
    out: dict = {}
    seen: set = set()
    for rel, digest in value.items():
        text = _clean_path_text(rel)
        if text is None:
            return None
        normalized = text.replace("\\", "/")
        parts = normalized.split("/")
        lowered = normalized.lower()
        if (any(ch in normalized for ch in
                "\u3002\uff61\uff0f\uff3c")
                or normalized.startswith("/")
                or any(part in EMPTY_DOT_SEGMENTS for part in parts)
                or any(part != part.strip()
                       or part.endswith(".") for part in parts)
                or ":" in normalized or ";" in normalized
                or any(tok in lowered for tok in (
                    "%2e", "%2f", "%5c"))
                or any(part.split(".", 1)[0].casefold() in (
                    "con", "prn", "aux", "nul", "conin$",
                    "conout$", "clock$")
                    or (len(part.split(".", 1)[0]) == 4
                        and part[:3].casefold() in ("com", "lpt")
                        and part[3].isascii() and part[3].isdigit())
                    for part in parts)):
            return None
        # backup-check-j: homoglyph path (Cyrillic a.txt)
        # beside the bare path was a second manifest
        # identity; dedup fold delegates principal
        # shadow fold (pure cafe/Moscow names keep alone).
        from src.common.principal_names import shadow_fold_text
        folded = shadow_fold_text(unicodedata.normalize(
            "NFKC", normalized).casefold())
        if folded in seen or _shadow_text(normalized):
            return None
        # backup-check-i: variant separator/dot parts
        # (a⧸b.txt / a•b.txt) posed as a second manifest
        # path beside the canonical spelling; variant
        # judgement delegates catalog authority per part.
        from src.common.catalog_value import _encoded_variant_refused
        if any(_encoded_variant_refused(part) for part in parts):
            return None
        seen.add(folded)
        hashed = _exact_text(digest, 128)
        if (hashed is None or len(hashed) != 64
                or any(c not in "0123456789abcdefABCDEF"
                       for c in hashed)):
            return None
        out[normalized] = hashed.lower()
    return out


def judged_passphrase(value: Any) -> Optional[str]:
    """口令只认真 str（容器绝不 repr 成口令）；沿既有 strip 口径。"""
    if type(value) is not str or len(value) > 8192:
        return None
    if _shadow_text(value):
        return None
    text = value.strip()
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text or None


def judged_json_object(value: Any, _depth: int = 0,
                       _content_scan: bool = True) -> Optional[dict]:
    """真 JSON 对象：dict 且键全 str、值递归为 JSON 值（有限数）。

    非 dict payload 恢复时读成 {} 是假成功；object()/NaN 经
    default=str 骑行成 repr 文本是静默损坏，一律拒绝。

    ``_content_scan=False`` 只判结构：口令加密凭据包的解密
    payload 本就合法携带凭据/令牌/口令哈希（AES-GCM 已验
    完整性），secret/PII 内容扫描用在它身上会把真包判成
    无效（ci51 bundle 21 红）。元数据/快照面仍全扫描。
    """
    if type(value) is not dict or _depth > 100 or len(value) > 10000:
        return None
    from src.common.catalog_value import squashed_key
    from src.common.privacy_value import _is_plaintext_field
    from src.common.protocol_value import decoded_identity_text
    from src.common.retention_value import shadow_word
    seen: set = set()
    for key, item in value.items():
        if type(key) is not str or len(key) > 4096 \
                or (_content_scan is not False
                    and (_shadow_text(key) or _secret_text(key))) \
                or not _is_json_value(item, _depth + 1,
                                      _content_scan):
            return None
        if _content_scan is False:
            continue
        # backup-check-j: synonym/leet sensitive keys
        # (magic_link/session_token/passw0rd) rode the
        # JSON payload while metadata dropped them;
        # judgement delegates privacy plaintext field.
        if _is_plaintext_field(key):
            return None
        # backup-check-h/j: entity/leet key beside bare
        # key was a second payload for the same field.
        identities = {
            squashed_key(decoded_identity_text(key)),
            shadow_word(key)} - {""}
        if identities & seen:
            return None
        seen.update(identities)
    return value


def _is_json_value(value: Any, depth: int,
                   content_scan: bool = True) -> bool:
    if depth > 100:
        return False
    if value is None or type(value) in (bool, str):
        if type(value) is str:
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                return False
            # backup-check-k: labelled bank/pin value rode
            # the JSON payload; bare email was refused.
            from src.common.mascot_value import (
                _labelled_bad_text)
            if content_scan is not False and (_shadow_text(value) or (
                    not _bare_email(value) and (
                        _secret_text(value)
                        or _pii_text(value)
                        or _labelled_bad_text(value)))):
                return False
        return True
    if type(value) is int:
        return abs(value) <= 2**63 - 1
    if type(value) is float:
        return math.isfinite(value) and not (
            value == 0.0 and math.copysign(1.0, value) < 0)
    if type(value) in (list, tuple):
        return len(value) <= 10000 and all(
            _is_json_value(item, depth + 1, content_scan)
            for item in value)
    if type(value) is dict:
        return judged_json_object(
            value, depth, content_scan) is not None
    return False


def judged_kdf_iterations(value: Any) -> Optional[int]:
    """KDF 迭代只认真 int（bool/float/字符串不截断冒充），
    100k..1M 有界防篡改降强与 DoS。"""
    return int_in_range_or_default(value, 100_000, 1_000_000, None)


# --- backup-check-c: dual backup adapters ---


def _judged_tree_fact(value: Any, depth: int = 0) -> bool:
    if depth > 200 or type(value) is not list or not value:
        return False
    if value[0] == "s":
        return len(value) == 3 and all(
            type(v) is bool for v in value[1:])
    if value == ["o"]:
        return True
    if value[0] in ("l", "d") and len(value) == 2 \
            and type(value[1]) is list \
            and len(value[1]) <= 100000:
        return all(_judged_tree_fact(c, depth + 1)
                   for c in value[1])
    return False


def _judged_limit_fact(value: Any) -> Optional[dict]:
    """max_age typed fact: exact per-kind producer shape.

    Extra/secret fields beside kind rode verbatim to the TS
    core; legit per-kind fields (hex/bits/digits) keep.
    """
    if type(value) is not dict:
        return None
    kind = value.get("kind")
    keys = set(value)

    def _hex(v: Any) -> bool:
        return type(v) is str and 0 < len(v) <= 4096 and all(
            c in "0123456789abcdef-" for c in v) and not (
            v.startswith("-") and len(v) == 1)

    def _digits(v: Any) -> bool:
        return type(v) is str and 0 < len(v) <= 4096 \
            and v.isascii() and v.isdigit()
    if kind == "bool" and keys == KIND_VALUE_KEYS \
            and type(value["value"]) is bool:
        return dict(value)
    if kind == "int" and keys == {"kind", "hex"} \
            and _hex(value["hex"]):
        return dict(value)
    if kind == "float" and keys == KIND_VALUE_KEYS:
        fact = value["value"]
        if type(fact) is dict and set(fact) == {"cls", "bits"} \
                and fact["cls"] in FLOAT_CLASS_NAMES \
                and _digits(fact["bits"]) \
                and int(fact["bits"]) < 2**64:
            return {"kind": kind, "value": dict(fact)}
        return None
    if kind == "decimal" and keys == {
            "kind", "sign", "digits", "exponent"} \
            and value["sign"] in BINARY_FLAG_VALUES \
            and type(value["sign"]) is int \
            and _digits(value["digits"]) \
            and type(value["exponent"]) is int \
            and abs(value["exponent"]) <= 10**6:
        return dict(value)
    if kind == "decimal_nan" and keys == {"kind"}:
        return dict(value)
    if kind == "decimal_inf" and keys == {"kind", "sign"} \
            and value["sign"] in (-1, 1) \
            and type(value["sign"]) is int:
        return dict(value)
    if kind == "rational" and keys == {
            "kind", "num_hex", "den_hex"} \
            and _hex(value["num_hex"]) and _hex(value["den_hex"]):
        return dict(value)
    if kind == "other" and keys == {"kind", "type_name"} \
            and _clean_text(value["type_name"], 128) is not None \
            and value["type_name"].isidentifier():
        return dict(value)
    return None


def _judged_float_fact(value: Any) -> Optional[dict]:
    if type(value) is not dict or set(value) != {"cls", "bits"}:
        return None
    bits = value.get("bits")
    if value.get("cls") not in FLOAT_CLASS_NAMES \
            or type(bits) is not str or not bits.isascii() \
            or not bits.isdigit() or len(bits) > 20 \
            or int(bits) >= 2 ** 64:
        return None
    return dict(value)


def judged_backup_params(value: Any) -> Optional[dict]:
    """typed facts 保活、secret 键丢弃、垃圾 None。

    通用清洗深度 6 会截断深层 path-rewrite tree 事实
    （深节点读 None 致 TS 拒真请求），tree/is_str/
    probe_hits/max_age 先自判定形状再原样保留。
    """
    from src.common.failure_value import failure_params_or_none
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 10000:
        return None
    from src.common.catalog_value import shadow_known_key
    from src.common.privacy_value import _is_plaintext_field
    from src.common.retention_value import shadow_word
    special = {}
    rest = {}
    for key, item in value.items():
        if type(key) is not str:
            return None
        if shadow_known_key(
                key, ("tree", "is_str", "probe_hits", "max_age", "now", "timestamp")):
            return None
        # backup-check-j: leet special keys (tr33/is_5tr/
        # max_ag3) rode params beside the exact typed
        # facts; shadow word delegates retention.
        if type(key) is str and key not in (
                "tree", "is_str", "probe_hits", "max_age",
                "now", "timestamp") \
                and (shadow_word(key) in (
                    "tree", "isstr", "probehits", "maxage",
                    "now", "timestamp")
                    or shadow_word(key.replace("1", "i")) in (
                        "tree", "isstr", "probehits",
                        "maxage", "now", "timestamp")):
            return None
        if key in ("tree", "is_str", "probe_hits", "max_age", "now", "timestamp"):
            special[key] = item
        elif type(key) is str and _is_plaintext_field(key):
            # backup-check-j: synonym sensitive keys rode
            # params while metadata dropped them.
            continue
        else:
            rest[key] = item
    cleaned = failure_params_or_none(rest)
    if cleaned is None:
        return None
    if "tree" in special:
        tree = special["tree"]
        if tree is not None and not _judged_tree_fact(tree):
            return None
        cleaned["tree"] = tree
    if "is_str" in special:
        rows = special["is_str"]
        if type(rows) is not list or len(rows) > 1000000 \
                or not all(type(r) is bool for r in rows):
            return None
        cleaned["is_str"] = list(rows)
    if "probe_hits" in special:
        rows = special["probe_hits"]
        if type(rows) is not list or len(rows) > 1000000 \
                or not all(
                    type(r) is list and len(r) == 3
                    and all(type(v) is bool for v in r)
                    for r in rows):
            return None
        cleaned["probe_hits"] = [list(r) for r in rows]
    for fact_key in ("now", "timestamp"):
        if fact_key in special:
            fact = special[fact_key]
            if fact is None:
                cleaned[fact_key] = None
            else:
                judged_fact = _judged_float_fact(fact)
                if judged_fact is None:
                    return None
                cleaned[fact_key] = judged_fact
    if "max_age" in special:
        limit = special["max_age"]
        judged_limit = _judged_limit_fact(limit)
        if judged_limit is None:
            return None
        cleaned["max_age"] = judged_limit
    return cleaned


def backup_retention_verdict_or_none(
        value: Any, count: Any) -> Optional[list]:
    """只认 TS 核真发形状：界内真 int、升序去重、计数一致。

    负 index 回绕删错备份、bool 删 index1、重复/越界部分
    删除后崩，一律 None 由调用方 fail-closed 一份不删。
    """
    # backup-check-h: evil dict/list subclass hooks crashed
    # verdict judgement; exact containers only.
    if type(value) is not dict \
            or set(value) != {"remove_indices", "remove_count"} \
            or type(count) is not int or count < 0:
        return None
    indices = value["remove_indices"]
    if type(indices) is not list \
            or value["remove_count"] != len(indices) \
            or type(value["remove_count"]) is not int:
        return None
    if any(type(i) is not int
           or not 0 <= i < count for i in indices):
        return None
    if indices != sorted(set(indices)):
        return None
    return list(indices)


_DR_FINDINGS = {
    ("no_local_backup", "high",
     "从未完成自动备份，先跑一次本地备份"),
    ("stale_backup", "high", None),
    ("unencrypted_backup", "high",
     "最近备份未加密，不可作灾备副本"),
    ("restore_drill_unverified", "medium",
     "恢复演练未验证（run_temp_restore_drill）"),
    ("offsite_not_configured", "medium",
     "异地副本未配置：涉及花费/数据出境，"
     "须 Hughes 批准目标后再接 restic 异地仓"),
}
_DR_TRIGGER = (
    "Hughes 批准异地目标（花费+数据出境）后，"
    "restic 异地仓 + age 加密 + 恢复演练为验收门")
_DR_RAISE_SOURCES = frozenset({
    "now_probe", "latest_probe", "timestamp_probe",
    "encrypted_probe", "offsite_p1", "offsite_p2",
    "offsite_p3", "offsite_p4"})


def dr_verdict_or_none(value: Any, phase: Any) -> Optional[dict]:
    """只认 TS 核每 phase 真发形状；垃圾 None fail-closed。

    ``local_ready="false"``/``ready="false"`` 真值读成灾备
    就绪是假就绪，容器 finding/offsite 骑行，一律拒绝。
    """
    if type(value) is not dict or type(phase) is not str:
        return None
    action = value.get("action")
    if action == "raise" and set(value) == RAISE_VERDICT_KEYS \
            and value.get("source") in _DR_RAISE_SOURCES:
        return dict(value)
    if phase == "gate" and value in (
            {"action": "proceed"}, {"action": "refuse_status"}):
        return dict(value)
    if phase in ("now", "timestamp", "encrypted") \
            and value == {"action": "proceed"}:
        return dict(value)
    if phase == "latest" and value in (
            {"action": "probe_timestamp"},
            {"action": "no_backup"}):
        return dict(value)
    if phase == "age":
        if value == {"action": "raise_decimal_nan"}:
            return dict(value)
        if set(value) == {"action", "message"} \
                and action == "raise_type" \
                and type(value["message"]) is str \
                and value["message"].startswith(
                    "'>' not supported between instances of "
                    "'float' and '") \
                and value["message"].endswith("'") \
                and len(value["message"]) <= 200:
            return dict(value)
        if set(value) == {"action", "stale", "age_bits"} \
                and action == "age" \
                and type(value["stale"]) is bool \
                and type(value["age_bits"]) is str \
                and value["age_bits"].isascii() and value["age_bits"].isdigit() and not (len(value["age_bits"]) > 1 and value["age_bits"].startswith("0")) \
                and len(value["age_bits"]) <= 20 \
                and int(value["age_bits"]) < 2**64:
            return dict(value)
        return None
    if phase == "local" and set(value) == {"action", "local_ready"} \
            and action == "local" \
            and type(value["local_ready"]) is bool:
        return dict(value)
    if phase == "final" and set(value) == {
            "action", "local_ready", "ready", "findings",
            "offsite"} and action == "verdict" \
            and type(value["local_ready"]) is bool \
            and type(value["ready"]) is bool \
            and (not value["ready"] or value["local_ready"]) \
            and type(value["findings"]) is list \
            and len(value["findings"]) <= 5 \
            and all(
                type(f) is dict
                and set(f) == {"kind", "severity", "detail"}
                and (f["kind"], f["severity"], f["detail"])
                in _DR_FINDINGS
                for f in value["findings"]) \
            and len({f["kind"] for f in value["findings"]}) \
            == len(value["findings"]):
        offsite = value["offsite"]
        if type(offsite) is dict and set(offsite) == {
                "configured", "uploaded", "action", "trigger"} \
                and type(offsite["configured"]) is bool \
                and offsite["uploaded"] is False \
                and offsite["action"] in (
                    "none", "hughes_approval_required") \
                and offsite["trigger"] == _DR_TRIGGER:
            return value
    return None


def path_rewrite_verdict_or_none(
        value: Any, phase: Any) -> Optional[dict]:
    """只认 TS 核每 phase 真发形状；垃圾 None fail-closed。"""
    if type(value) is not dict or type(phase) is not str:
        return None
    if phase == "column_gate" and set(value) == {"proceed"} \
            and type(value["proceed"]) is bool:
        return dict(value)
    if phase == "rows_gate" and set(value) == {"attempt"} \
            and type(value["attempt"]) is list \
            and len(value["attempt"]) <= 1000000 \
            and all(type(a) is bool for a in value["attempt"]):
        return {"attempt": list(value["attempt"])}
    if phase == "rewrite_text":
        if value == {"action": "unchanged", "count": 0}:
            return dict(value)
        if value == {"action": "raise", "source": "parse_type"}:
            return dict(value)
        if set(value) == {"action", "count", "tree"} \
                and value.get("action") == "rewrite" \
                and type(value["count"]) is int \
                and value["count"] > 0:
            return value
    return None


def judged_rewrite_tree(
        parsed: Any, tree: Any, _depth: int = 0) -> Optional[int]:
    if _depth > 200:
        return None
    """verdict tree 须镜像解析树且 count 等于真叶数。

    形状不镜像时 _apply_tree zip 崩或改错字符串；
    返回真叶数，垃圾 None。
    """
    if type(parsed) is str:
        return int(tree) if type(tree) is bool else None
    if type(parsed) is list:
        if type(tree) is not list or len(tree) != len(parsed):
            return None
        total = 0
        for item, child in zip(parsed, tree, strict=True):
            judged = judged_rewrite_tree(item, child, _depth + 1)
            if judged is None:
                return None
            total += judged
        return total
    if type(parsed) is dict:
        if type(tree) is not list or len(tree) != len(parsed):
            return None
        total = 0
        for item, child in zip(
                parsed.values(), tree, strict=True):
            judged = judged_rewrite_tree(item, child, _depth + 1)
            if judged is None:
                return None
            total += judged
        return total
    return 0 if tree is False else None


CLOUD_SYNC_MODES = frozenset({"copy", "sync", "bisync", "move"})


def judged_cloud_file_sync(
        *, space_id, mode, source_registered, dest_registered,
        dry_run_done, deletes_files, delete_approved,
        checksum_verified, encrypted_before_upload,
        credentials_owner_approved):
    """Rclone patrol audit: cloud file sync admission.

    Sync is not backup: sync makes destination identical
    (deletes there), bisync deletes both ways, move deletes
    source. Destructive modes need dry run first; any
    deletion needs owner approval. Registered remotes only,
    checksum verified, encrypted before upload, credentials
    owner-approved. Garbage None, never runs.
    """
    if type(space_id) is not str or type(mode) is not str:
        return None
    for flag in (source_registered, dest_registered,
                 dry_run_done, deletes_files, delete_approved,
                 checksum_verified, encrypted_before_upload,
                 credentials_owner_approved):
        if type(flag) is not bool:
            return None
    if space_id.strip() in EMPTY_OR_WILDCARD_IDS:
        return "refuse_unnamed_space"
    if mode not in CLOUD_SYNC_MODES:
        return "refuse_unknown_mode"
    if not source_registered or not dest_registered:
        return "refuse_unregistered_remote"
    if mode in ("sync", "bisync", "move") and not dry_run_done:
        return "refuse_no_dry_run"
    if (deletes_files or mode == "move") and not delete_approved:
        return "refuse_delete_unapproved"
    if not checksum_verified:
        return "refuse_no_checksum"
    if not encrypted_before_upload:
        return "refuse_unencrypted_upload"
    if not credentials_owner_approved:
        return "refuse_credentials_unapproved"
    return "run"


def cloud_file_sync_may_run(**kwargs) -> bool:
    return judged_cloud_file_sync(**kwargs) == "run"


# --- restic audit 20261229: backup snapshot admission ---
# restic (BSD-2-Clause) makes encrypted deduplicated
# snapshots to local/remote repositories with check,
# forget/prune retention and append-only REST. Jarvis sole
# authority here, stricter: named Space, registered source
# and repository, encryption on with owner-held key
# (plaintext refused), retention bounded, prune and remote
# backends need owner approval, restore drill proven and
# integrity check planned (an undrilled backup is a hope),
# append-only against ransomware deletion. Garbage reads
# None, never runs.
BACKUP_RETENTION_MAX_DAYS = 3650
BACKUP_BACKENDS = frozenset({
    "local", "sftp", "s3", "b2", "azure", "gcs", "rest",
    "rclone"})
BACKUP_REMOTE_BACKENDS = BACKUP_BACKENDS - {"local"}


def judged_backup_snapshot(space: Any, source_id: Any,
                           repository_id: Any, backend: Any,
                           encryption_on: Any,
                           owner_holds_key: Any,
                           retention_days: Any,
                           prune_planned: Any,
                           prune_approved: Any,
                           remote_approved: Any,
                           restore_drill_proven: Any,
                           check_planned: Any,
                           append_only: Any) -> Optional[str]:
    for text in (space, source_id, repository_id):
        if type(text) is not str or not text:
            return None
    if type(backend) is not str or backend not in BACKUP_BACKENDS:
        return None
    for flag in (encryption_on, owner_holds_key, prune_planned,
                 prune_approved, remote_approved,
                 restore_drill_proven, check_planned,
                 append_only):
        if type(flag) is not bool:
            return None
    if type(retention_days) is not int:
        return None
    if space == "*":
        return "refuse_wildcard_space"
    if not encryption_on:
        return "refuse_plaintext_repository"
    if not owner_holds_key:
        return "refuse_key_not_owner_held"
    if backend in BACKUP_REMOTE_BACKENDS and not remote_approved:
        return "refuse_remote_not_approved"
    if prune_planned and not prune_approved:
        return "refuse_prune_not_approved"
    if not 1 <= retention_days <= BACKUP_RETENTION_MAX_DAYS:
        return "refuse_retention_unbounded"
    if not restore_drill_proven:
        return "refuse_restore_undrilled"
    if not check_planned:
        return "refuse_check_not_planned"
    if not append_only:
        return "refuse_not_append_only"
    return "backup_snapshot"


def backup_may_run(**kwargs: Any) -> bool:
    return judged_backup_snapshot(**kwargs) == "backup_snapshot"
