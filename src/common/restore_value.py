"""恢复形状判定唯一权威（restore-check 20261226）。

恢复是破坏性动作的入口：时间窗垃圾绝不字符串比大小蒙混
（``since="banana"`` 把全部条目筛没还报成功）、容器
created_at/id/trigger 绝不 str() repr 骑行、``dry_run="false"``
直构赋值绕过 pydantic 时绝不真值读成演练（假演练）或反之、
演练记录 ``ok="false"`` 绝不假报演练通过。通用旗标/计数/文本
判定委托 upgrade_value/backup_value，不另立副本。坏形状读
None/False 由调用方按各自口径拒绝。
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import hashlib
import json
import re
import math
import unicodedata
from itertools import islice
from pathlib import Path as _Path, PosixPath as _PosixPath, WindowsPath as _WindowsPath
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional, Tuple

from src.common.backup_value import (
    judged_backup_id, judged_encryption_format)
from src.common.upgrade_value import judged_flag
from .policy_value import canonical_text
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import TRAILING_DOT_OR_SPACE

__all__ = [
    "clean_archive_data", "clean_drill_record", "clean_trash_record",
    "judged_drill_evidence_ok", "judged_drill_history",
    "judged_drill_status", "judged_drill_cache_hit",
    "parse_drill_evidence",
    "in_window", "parse_archive_json",
    "judged_collection", "judged_entry_path", "judged_entry_size",
    "judged_restore_id", "judged_sources",
    "judged_dry_run", "judged_item_id", "judged_row_text",
    "judged_window", "judged_commit_pairs", "judged_stage_plan",
    "judged_rollback_shapes", "judged_concrete_path",
]

_COLLECTIONS = frozenset({"auto", "pre-restore"})


# --- restore-check-e: residual exact/secret/invisible shapes ---
# Evil str/list/dict/int subclasses ran hooks that forged "admin"
# identities and sizes; secret-shaped and invisible (CGJ/VS/tag/
# bidi/noncharacter) names rode ids, sources, trash, drill and
# archive entries; NFD/NFC and NBSP spellings split one visual
# name into shadow identities that deduped as different files.
# Secret shape delegates session_value, Windows alias delegates
# path_value, sha256 delegates download_value: no second copies.


def _secret_shaped(text: str) -> bool:
    from src.common.distill_value import secret_shaped
    from src.common.session_value import secret_shaped_text
    # drill-check-d: punctuation/entity/percent-split secret
    # (``s,k-...`` / ``&#115;k-...`` / ``%73k-...``) rode drill
    # messages and evidence past the local separator table;
    # split/encoded judgement delegates to the distill sole
    # authority, the local compact/token copy is deleted.
    # drill-check-f: variant-separator synonym secret text
    # (``magic•link <value>``) rode drill message/evidence
    # while chaos faces refused it; joined-secret judgement
    # delegates simulation, no second copy.
    from src.common.simulation_value import _contains_secret_joined
    # restore-check-k: a bare email identity was refused as a
    # secret (principal-check-o keep list; vault/context/
    # knowledge faces already keep it).  Labelled email still
    # refuses through the authorities below; display/extra
    # faces still judge PII separately.
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    return secret_shaped_text(text) or secret_shaped(text) \
        or _contains_secret_joined(text)


def _sensitive_extra_key(key: str) -> bool:
    """Sensitive extra key itself, synonym/leet spellings too.

    drill-check-f: ``session_token`` / ``p@ssword`` /
    ``passw0rd`` / ``s3cret`` rode a passing drill record and
    evidence beside the event synonym table; plaintext-field
    judgement delegates privacy, no second copy.
    """
    from src.common.event_value import _sensitive_key
    from src.common.privacy_value import _is_plaintext_field
    return _sensitive_key(key) or _is_plaintext_field(key)


def _decoded(text: str) -> str:
    """Entity/percent/escape/QP decoding delegates protocol+threat."""
    from src.common.protocol_value import decoded_identity_text
    from src.common.threat_value import _decode_encoded
    return decoded_identity_text(
        _decode_encoded(decoded_identity_text(text)))


# restore-check-i: variant punctuation is a second identity
# spelling beside the ASCII one (``alice。bob`` / ``alice‐bob``).
_VARIANT_PUNCT = frozenset(
    "。｡․‥…‐‑‒–—―−·・∶꞉／＼")


def _labelled_bad(text: str) -> bool:
    """Bank/pin/dot-slash/leet labelled text (restore-check-l):
    ``bank_account-<digits>`` / ``pin code 1234`` /
    ``magic.link.<value>`` / ``magic_1ink-<value>`` rode ids,
    display, extra metadata and path segments while the
    mascot/grant/archive faces already refused them; labelled
    judgement delegates the mascot authority, bare topic/prose
    and bare email keep."""
    from src.common.mascot_value import _labelled_bad_text
    return _labelled_bad_text(text)


def _extra_identity_refused(text: str) -> bool:
    """Synonym/non-ASCII namespace, leet-reserved, labelled id.

    restore-check-l: ``account:alice`` / ``human密alice`` /
    ``role😀alice`` / ``nu11`` / ``gl0bal_legacy`` posed beside
    the bare identity while grant/mascot/device faces already
    refused them.  Synonym/leet/labelled judgement delegates
    mascot, non-ASCII namespace shape delegates grant; bare
    reserved words (``unknown`` / ``null``), ``read:docs``,
    ``llama3:8b``, café and ``alice密bob`` keep.
    """
    from src.common.mascot_value import (
        _leet_reserved, _synonym_namespace_refused)
    from src.common.principal_names import identity_edge_refused
    # drill-check-g: a wrapped extra key (``[author]``) posed
    # beside the bare key; edge judgement delegates principal.
    if _synonym_namespace_refused(text) or _labelled_bad(text) \
            or " " not in text and identity_edge_refused(text):
        return True
    # restore-check-m: a space-token namespace/leet identity
    # (``lead human密alice`` / ``team nu11`` /
    # ``teacher account:alice``) rode sources, trash, archive
    # source/extra keys and path segments beside the bare
    # identity while backup/report faces already refused it;
    # each whitespace token judges by the grant authority,
    # symbol tokens (``café ★``) and prose names keep.
    if " " in text:
        from src.common.grant_value import (
            _identity_shape_refused as _grant_shape_refused)
        if any(any(ch.isalnum() for ch in token)
               and _grant_shape_refused(token)
               and (":" in token or not token.isascii()
                    or _leet_reserved(token))
               for token in text.split()):
            return True
    if any(ch in "013457@$!" for ch in text) \
            and _leet_reserved(text):
        return True
    if not text.isascii() and any(
            ch.isascii() and ch.isalpha() for ch in text):
        from src.common.grant_value import _identity_shape_refused
        return _identity_shape_refused(text)
    return False


def _identity_refused(text: str) -> bool:
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused, reserved_principal_identity)
    if _extra_identity_refused(text):
        return True
    # restore-check-j: variant bullet/slash/backslash, wrapped
    # and overlay spellings, and synonym-namespace identities
    # (``alice•bob`` / ``[alice]`` / ``subject:alice``) posed
    # beside the bare name; judgement delegates the catalog /
    # principal authorities, no second copy.  Bare reserved
    # words keep (a source may be named ``unknown``); only a
    # namespace separator spelling refuses.  Wrapped phrases
    # with spaces keep, single-token edge spelling refuses.
    return identity_shape_refused(text) \
        or _encoded_variant_refused(text) \
        or overlay_mark_refused(text) \
        or " " not in text and text != "*" \
        and identity_edge_refused(text) \
        or any(ch in text for ch in ":.•⁄;@") \
        and reserved_principal_identity(text) \
        or any(ch in text for ch in ";|,#?") \
        or any(ch in _VARIANT_PUNCT for ch in text) \
        or _decoded(text) != text


def _vocab(value: Any, known=(), cap: int = 64) -> Optional[str]:
    """Encoded/wrapped vocabulary reads the true word.

    restore-check-j: wrapped/variant-tail/leet spellings
    (``[auto]`` / ``auto。`` / ``aut0`` / ``[file]`` /
    ``[passed]``) read unknown beside the encoded spellings
    restore-check-i already folded.  Shadow-word judgement
    delegates the retention authority; with no known set the
    encoded label judgement keeps.
    """
    if type(value) is not str or len(value) > 8192 \
            or _invisible(value):
        return None
    if known:
        from src.common.catalog_value import squashed_key
        from src.common.retention_value import shadow_word
        word = shadow_word(value)
        for candidate in known:
            if word and word == squashed_key(candidate):
                return candidate
        return None
    folded = _decoded(value.strip())
    for variant, ascii_form in (
            ("‐", "-"), ("‑", "-"), ("‒", "-"), ("–", "-"),
            ("—", "-"), ("―", "-"), ("−", "-"), ("。", "."),
            ("｡", "."), ("․", ".")):
        folded = folded.replace(variant, ascii_form)
    return _label(folded, cap)


def _shadow_known_key(key: Any, known) -> bool:
    """Leet/wrapped shadow spelling of a known field.

    restore-check-k: ``c0ntent`` / ``3xists`` / ``d4ta``
    beside the judged field rode the archive whole while
    drill evidence already refused leet shadows; shadow-word
    judgement delegates the retention authority.
    """
    if type(key) is not str:
        return True
    from src.common.catalog_value import squashed_key
    from src.common.retention_value import shadow_word
    word = shadow_word(key)
    return any(word and word == squashed_key(candidate)
               and key != candidate for candidate in known)


def _secret_extra(value: Any, depth: int = 0,
                  budget: Optional[list] = None) -> bool:
    """Secret riding an extra field beside the judged shape."""
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    if budget[0] < 0:
        return True
    if type(value) is str:
        # restore-check-j: labelled PII rode extra metadata
        # beside the judged shape; PII judgement delegates
        # the redaction authority.
        from src.common.redaction import pii_violations
        # drill-check-h: a bare email identity was refused
        # as PII in extra metadata while drill evidence
        # kept it (principal keep list); labelled email
        # still refuses through the authorities.
        bare_email = re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            value) is not None
        return _secret_shaped(value) \
            or bool(pii_violations(value)) and not bare_email \
            or _labelled_bad(value)
    # restore-check-l: a secret nested past depth 4 and one
    # hiding behind a 1000-item garbage prefix rode extra
    # metadata; the node budget bounds the whole walk, so
    # scan every item and refuse once the budget is spent.
    if depth >= 32:
        return True
    if type(value) is list:
        return any(_secret_extra(item, depth + 1, budget)
                   for item in value)
    if type(value) is dict:
        # drill-check-g: synonym/non-ASCII namespace and
        # leet-reserved extra keys (``account:author`` /
        # ``human密author`` / ``nu11``) and a leet duplicate
        # key (``4uthor`` beside ``author``) rode a passing
        # drill record nested in extra metadata while the
        # evidence faces already refused them; identity
        # judgement delegates mascot/grant via
        # ``_extra_identity_refused``, shadow-word retention.
        from src.common.retention_value import shadow_word
        seen = set()
        for key, item in value.items():
            if type(key) is str and (
                    _secret_shaped(key)
                    or _sensitive_extra_key(key)
                    or _extra_identity_refused(key)
                    or shadow_word(key) in seen):
                return True
            if type(key) is str:
                seen.add(shadow_word(key))
            if _secret_extra(item, depth + 1, budget):
                return True
    return False


_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _invisible(text: str, *, allow_vs: bool = False) -> bool:
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        code = ord(ch)
        if code == 0x034F or 0xE0000 <= code <= 0xE007F \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return True
        if allow_vs is not True and (0xFE00 <= code <= 0xFE0F
                                     or 0xE0100 <= code <= 0xE01EF):
            return True
        if ch in _FILLERS:
            return True
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
    return False


_canonical = canonical_text


def _has_visible(text: str) -> bool:
    return any(
        unicodedata.category(ch) not in NONSPACING_ENCLOSING_MARK_CATEGORIES
        and ch not in JOINER_CHARS
        for ch in text)


def _identity(text: str) -> str:
    """One identity spelling: NFKC, Zs folded, runs collapsed."""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", text))
    return " ".join(folded.split())


def _label(value: Any, cap: int = 256) -> Optional[str]:
    """Exact bounded identity text: canonical, visible, no secret.

    restore-check-f: a fullwidth/NBSP/multi-space spelling was a
    second identity beside the canonical one, a mixed homoglyph
    or invisible-filler spelling rode as a shadow id, pure
    punctuation and reserved spellings (``role:`` /
    ``global_legacy``) named restore targets, and a legit name
    padded past cap+1024 was refused by raw length alone.
    Shadow judgement delegates to principal_names, the one
    shadow-fold authority; pure non-Latin names keep.
    """
    if type(value) is not str or len(value) > 8192 \
            or _invisible(value):
        return None
    text = _identity(value)
    if not text or len(text) > cap or not _has_visible(text) \
            or _invisible(text) or _secret_shaped(text) \
            or _identity_refused(text):
        return None
    if text != "*" and not any(
            ch.isalnum() or unicodedata.category(ch).startswith("S")
            for ch in text):
        return None
    from src.common.principal_names import shadow_fold_text
    squashed = "".join(shadow_fold_text(text).split())
    if squashed.startswith(RESERVED_IDENTITY_PREFIXES) \
            or squashed in RESERVED_SPACE_IDS:
        return None
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in JOINER_CHARS).casefold()
    if shadow_fold_text(text) != demarked and any(
            ch.isascii() and ch.isalpha() for ch in text):
        return None
    return text


def _display(value: Any, cap: int = 4096) -> Optional[str]:
    """Exact bounded display text; secret/invisible reads None.

    Emoji variation selectors and ZWJ/ZWNJ stay legal; newlines
    and tabs stay legal in messages.
    """
    if type(value) is not str or len(value) > 8192:
        return None
    text = _canonical(value.strip())
    from src.common.redaction import pii_violations
    # restore-check-l: bank/pin labelled text rode display
    # while a bare email identity was refused as PII
    # (principal-check-o keep list; audit/report faces keep
    # it).  Labelled judgement delegates mascot.
    bare_email = re.fullmatch(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text) is not None
    if not text or len(text) > cap or _secret_shaped(text) \
            or _labelled_bad(text) \
            or pii_violations(text) and not bare_email:
        return None
    probe = text.replace("\n", "").replace("\t", "")
    if _invisible(probe, allow_vs=True):
        return None
    return text


def _path_text(value: Any) -> Optional[str]:
    """Exact bounded path text, original spelling kept.

    Secret-shaped/invisible paths never name a restore target or
    entry; a Windows drive segment keeps its colon.
    """
    if type(value) is not str or len(value) > 4096:
        return None
    text = value.strip()
    if not text or _invisible(text) or _secret_shaped(text):
        return None
    # restore-check-i: entity/QP/percent-encoded path and
    # variant-slash/dot traversal address beside the spelled
    # path (``..&#47;evil`` / ``。。/evil`` / ``..／evil``).
    if _decoded(text) != text or "／" in text or "＼" in text:
        return None
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused
    for index, segment in enumerate(
            text.replace("\\", "/").split("/")):
        # restore-check-k: ADS colon segment (``a.txt:evil``)
        # and trailing dot/space segment address a different
        # Windows file beside the spelled path; a leading
        # drive segment keeps its colon.
        if ":" in segment and not (
                index == 0
                and re.fullmatch(r"[A-Za-z]:", segment)):
            return None
        if segment not in DOT_SEGMENTS and segment.endswith(
                TRAILING_DOT_OR_SPACE):
            return None
        # restore-check-j: variant slash/bullet and overlay
        # segments (``a⧸b.txt`` / ``a•b.txt``) are a second
        # path beside the spelled one.
        if _encoded_variant_refused(segment) \
                or overlay_mark_refused(segment):
            return None
        # restore-check-l: a second-identity segment
        # (``human密alice.txt`` / ``nu11.txt`` /
        # ``bank_account-<digits>.txt`` / ``[alice].txt``)
        # rode beside the spelled path; segment/stem
        # judgement delegates the identity authorities,
        # ordinary names (``null.txt`` / comma names) keep.
        stem = segment.rsplit(".", 1)[0] \
            if "." in segment[1:] else segment
        # restore-check-m: a fullwidth-separator segment
        # (``alice：bob.txt`` / ``alice－bob.txt``) addressed
        # a second path beside the ASCII spelling while the
        # backup face already refused it; ASCII hyphen/
        # underscore/dot and pure-CJK names keep.
        if any(ch in segment for ch in "：－＿．") and any(
                ch.isascii() and ch.isalnum() for ch in segment):
            return None
        # restore-check-m: the empty leading segment of an
        # absolute producer path (``/tmp/x.txt``) read as an
        # edge identity and refused beside the relative
        # spelling; only the leading empty segment skips,
        # internal/trailing empty segments still refuse.
        # Underscore edges are ordinary filename spelling
        # (tempfile ``jarvis-drill-369_gv1_`` random suffix,
        # ``__init__.py``), not a second identity beside the
        # bare name -- unlike identity faces, a path segment
        # keeps them; judge the underscore-stripped core so
        # labelled/synonym segments still refuse.
        core = segment.strip("_")
        stem_core = stem.strip("_")
        if segment not in DOT_SEGMENTS \
                and not (index == 0 and (
                    segment == ""
                    or re.fullmatch(r"[A-Za-z]:", segment))) and (
                not core
                or _extra_identity_refused(core)
                or _extra_identity_refused(stem_core or stem)
                or " " not in stem
                and _identity_refused(stem)
                and any(ch in stem for ch in "[]()<>«»")):
            return None
        folded = segment
        for variant in ("。", "｡", "․"):
            folded = folded.replace(variant, ".")
        if folded in DOT_SEGMENTS and segment not in DOT_SEGMENTS:
            return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def _alias_ok(name: str) -> bool:
    from src.common.path_value import alias_component_or_none
    return alias_component_or_none(name) is not None


def _parse_stamp(value: Any) -> Optional[datetime]:
    if type(value) is not str or len(value) > 128:
        return None
    # restore-check-k: fullwidth digits/colon stamp read
    # unknown beside the ASCII stamp (memory-check-i
    # fullwidth numbers read true).
    text = unicodedata.normalize("NFKC", value.strip())
    if not text or len(text) > 64 or _invisible(text):
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            day = date.fromisoformat(text)
        except ValueError:
            return None
        parsed = datetime(day.year, day.month, day.day)
    if parsed.tzinfo is not None:
        try:
            parsed = parsed.astimezone(timezone.utc).replace(
                tzinfo=None)
        except OverflowError:
            return None  # extreme stamp, UTC out of range (a26)
    return parsed


def judged_window(since: Any, until: Any) -> Optional[Tuple[str, str]]:
    """空界合法；非空须真 ISO 日期/时间且 since<=until，否则 None。"""
    out = []
    stamps = []
    for value in (since, until):
        if value is None or (type(value) is str and value.strip() == ""):
            out.append("")
            stamps.append(None)
            continue
        stamp = _parse_stamp(value)
        if stamp is None:
            return None
        out.append(unicodedata.normalize(
            "NFKC", value.strip()))
        stamps.append(stamp)
    if stamps[0] is not None and stamps[1] is not None \
            and stamps[0] > stamps[1]:
        return None
    return out[0], out[1]


def in_window(created_at: Any, since: Any, until: Any) -> bool:
    window = judged_window(since, until)
    if window is None:
        return False
    stamp = _parse_stamp(created_at)
    if stamp is None:
        return False
    # A future-dated row is tampered stock, not a restore candidate.
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if stamp > now + timedelta(seconds=300):
        return False
    low = _parse_stamp(window[0]) if window[0] else None
    high = _parse_stamp(window[1]) if window[1] else None
    if low is not None and stamp < low:
        return False
    if high is not None and stamp > high:
        return False
    return True


def judged_item_id(row: Any) -> str:
    if type(row) is not dict:
        return ""
    for key in ("id", "document_id", "decision_id"):
        value = dict.get(row, key)
        if value is None or (type(value) is str and not value.strip()):
            continue
        return _label(value) or ""
    return ""


def judged_row_text(row: Any, key: str) -> str:
    if type(row) is not dict or type(key) is not str:
        return ""
    value = dict.get(row, key)
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return _display(value, 1024) or ""


def judged_dry_run(value: Any) -> bool:
    """只有真 True 是演练；"false"/1/容器一律按真恢复判定面拒绝假演练。"""
    return judged_flag(value)


def judged_collection(value: Any) -> Optional[str]:
    # restore-check-f: a fullwidth spelling is the same
    # collection, a filler spelling is no collection at all.
    return _vocab(value, _COLLECTIONS)


def clean_drill_record(outcome: Any, *, at: str) -> dict:
    row = outcome if type(outcome) is dict else {}
    parsed = _parse_stamp(at)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    # drill-check-e: an ancient (year 0001/1999) stamp read as a
    # passed drill beside the chaos report year>=2000 judgement.
    stamp = at.strip() if parsed is not None \
        and parsed.year >= 2000 \
        and parsed <= now + timedelta(seconds=300) else ""

    def _count(key: str, cap: int) -> Optional[int]:
        value = dict.get(row, key)
        if type(value) is not int:
            return None
        return value if 0 <= value <= cap else None

    backup_id = judged_backup_id(dict.get(row, "backup_id"))
    if backup_id is not None and _label(backup_id) is None:
        backup_id = None
    # drill-check-c: an ok record must agree with the producer
    # shape (stamped, named backup, >0 files reconciled on disk);
    # ok=True with no/zero/huge counts was a fake drill pass.
    # The producer disk walk caps scanned entries at 1M.
    restored_files = _count("restored_files", 1_000_000)
    restored_bytes = _count("restored_bytes", 2**63 - 1)
    # drill-check-d: a shadow known key (fullwidth ``ok`` =
    # False beside exact ok) and a secret extra field were
    # silently dropped while the record read passed, and the
    # producer disk counts were never reconciled -- ok=True
    # with disk_files=0 beside restored_files=2 read passed.
    known = {"ok", "backup_id", "encryption_format",
             "restored_files", "restored_bytes", "disk_files",
             "disk_bytes", "message", "at"}
    from src.common.catalog_value import shadow_known_key
    # restore-check-i: encoded shadow known key (``&#111;k``)
    # and nested secret extra rode a passing drill record.
    shadow = any(
        shadow_known_key(key, known)
        or type(key) is str and key not in known
        and _vocab(key, known) is not None
        for key in row)
    # drill-check-e: a sensitive synonym extra key itself
    # (``api_key`` / ``connection_string`` / ``jwt`` with a plain
    # value) rode a passing record; only secret-shaped values
    # were judged.  Sensitive-key judgement delegates event.
    # drill-check-g: the same namespace/leet-reserved extra
    # key at record top level, and a leet duplicate extra key
    # beside the bare one, rode a passing record; identity
    # judgement delegates mascot/grant, shadow-word retention.
    from src.common.retention_value import shadow_word
    extra_seen = set()
    extra_dup = False
    for key in row:
        if type(key) is str and key not in known:
            if shadow_word(key) in extra_seen:
                extra_dup = True
            extra_seen.add(shadow_word(key))
    secret_extra = extra_dup or any(
        type(key) is str and key not in known and (
            _secret_shaped(key) or _sensitive_extra_key(key)
            or _extra_identity_refused(key)
            or _secret_extra(value))
        for key, value in row.items())
    disk_ok = True
    if "disk_files" in row or "disk_bytes" in row:
        disk_ok = _count("disk_files", 1_000_000) == restored_files \
            and _count("disk_bytes", 2**63 - 1) == restored_bytes \
            and restored_files is not None
    ok = judged_flag(dict.get(row, "ok")) and bool(stamp) \
        and backup_id is not None \
        and restored_files is not None and restored_files > 0 \
        and restored_bytes is not None \
        and not shadow and not secret_extra and disk_ok
    return {
        "at": stamp,
        "ok": ok,
        "backup_id": backup_id,
        "encryption_format": judged_encryption_format(
            dict.get(row, "encryption_format")),
        "restored_files": restored_files,
        "restored_bytes": restored_bytes,
        "message": _display(dict.get(row, "message")) or "",
    }


# --- drill-check 20261227: 备份演练证据/状态/台账形状 ---
# 证据 ok="false"、垃圾 check 被忽略、重复键后者胜都曾读成
# last_drill_ok=True（假演练通过）；篡改缓存崩或编造计数；
# drills 台账非 list 崩且无界增长。判定只认真形状。

DRILL_HISTORY_CAP = 100
DRILL_BACKUP_FILES_CAP = 10000
DRILL_DATABASES_CAP = 32


def _evidence_plain(value: Any, depth: int = 0,
                    budget: Optional[list] = None) -> bool:
    """Bounded plain evidence extra: no secret/invisible riding.

    drill-check-c: extra fields beside checks/ok were ignored
    whole, so a secret detail/token rode a passing evidence
    file; unknown fields stay legal only as judged plain data.
    restore-check-f: a shared DAG expanded unbounded past the
    depth cap (100-wide shared lists hung the judgement), and
    -0.0 rode as a non-canonical ratio; a node budget bounds
    the whole walk.
    """
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    if budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 2**63 - 1
    if type(value) is float:
        return math.isfinite(value) and abs(value) <= 1e15 \
            and not (value == 0 and math.copysign(1.0, value) < 0)
    if type(value) is str:
        return _display(value) is not None
    if depth >= 4:
        return False
    if type(value) is list:
        return len(value) <= 100 and all(
            _evidence_plain(item, depth + 1, budget) for item in value)
    if type(value) is dict:
        if len(value) > 100:
            return False
        seen = set()
        for key, item in value.items():
            label = _label(key)
            # drill-check-e: case-shadow duplicate keys and
            # sensitive synonym keys (``connection_string``)
            # rode passing evidence as plain extras.
            if label is None or label.casefold() in seen \
                    or _sensitive_extra_key(label):
                return False
            seen.add(label.casefold())
            if not _evidence_plain(item, depth + 1, budget):
                return False
        return True
    return False


def judged_drill_evidence_ok(payload: Any) -> bool:
    """证据只认 exact dict + 非空 checks，每项 exact dict 且
    ok 恰为 True；任一垃圾/假值整份读 False，绝不忽略坏项。"""
    if type(payload) is not dict or len(payload) > 100:
        return False
    checks = payload.get("checks")
    if type(checks) is not dict or not checks or len(checks) > 1000:
        return False
    seen = set()
    from src.common.retention_value import shadow_word
    for name, check in checks.items():
        label = _label(name)
        # Canonical duplicates (NFD/NFC, padding) are one check
        # wearing two spellings, never two passing checks.
        # drill-check-d: edge/encoded/injection check names
        # (``.a`` / ``%61`` / ``a;rm``) posed beside the bare
        # check; identity shape/edge delegates principal_names.
        from src.common.principal_names import (
            identity_edge_refused, identity_shape_refused)
        # drill-check-f: a leet duplicate check name
        # (``4uthor`` beside ``author``) was two passing
        # checks; shadow-word judgement delegates retention.
        if label is None or label.casefold() in seen \
                or shadow_word(label) in seen \
                or identity_shape_refused(label) \
                or identity_edge_refused(label) \
                or any(ch in label for ch in ";|<>?#,"):
            return False
        seen.add(label.casefold())
        seen.add(shadow_word(label))
        if type(check) is not dict or check.get("ok") is not True:
            return False
        # restore-check-f: a shadow ``ok``/extra key beside the
        # judged one is a second spelling of the same field.
        check_keys = set()
        for key in check:
            key_label = _label(key)
            # drill-check-e: ``Ok`` beside ``ok`` was a second
            # verdict spelling; sensitive synonym extra keys
            # rode the check as plain data.
            # drill-check-f: leet shadow ``0k`` beside ``ok``
            # was a second verdict spelling.
            if key_label is None \
                    or key_label.casefold() in check_keys \
                    or shadow_word(key_label) in check_keys \
                    or key != "ok" and (
                        shadow_word(key_label) == "ok"
                        or _sensitive_extra_key(key_label)):
                return False
            check_keys.add(key_label.casefold())
            check_keys.add(shadow_word(key_label))
        if not _evidence_plain(
                {k: v for k, v in check.items() if k != "ok"}):
            return False
    top_keys = set()
    stamps = {}
    for key, value in payload.items():
        key_label = _label(key)
        if key_label is None or key_label.casefold() in top_keys:
            return False
        top_keys.add(key_label.casefold())
        # A shadow spelling of a known field (fullwidth ``at``)
        # hid a fake stamp from the stamp judgement.
        # drill-check-e: case shadow (``Ok`` / ``STATUS``) and
        # sensitive synonym extra keys rode the same way.
        # drill-check-f: leet shadow known keys (``0k`` /
        # ``st4tus`` / ``ch3cks``) beside the verdict read
        # passed; shadow-word delegates retention.
        if shadow_word(key_label) in (
                "checks", "at", "checked_at", "finished_at",
                "started_at", "ok", "status", "verdict",
                "result") and key != shadow_word(key_label):
            return False
        if key not in ("checks", "at", "checked_at",
                       "finished_at", "started_at", "ok",
                       "status", "verdict", "result") \
                and _sensitive_extra_key(key_label):
            return False
        if key == "checks":
            continue
        # drill-check-d: top-level ok=False / status=failed
        # beside passing checks read as a passed drill; the
        # verdict fields must agree with the checks.
        if key == "ok":
            if value is not True:
                return False
            continue
        if key in ("status", "verdict", "result"):
            if _vocab(value, ("passed", "pass", "ok", "success",
                              "succeeded", "ready",
                              "healthy")) is None:
                return False
            continue
        if key in ("at", "checked_at", "finished_at", "started_at"):
            stamp = _parse_stamp(value)
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if stamp is None or stamp.year < 2000 \
                    or stamp > now + timedelta(seconds=300):
                return False
            stamps[key] = stamp
        elif not _evidence_plain(value):
            return False
    if "started_at" in stamps and "finished_at" in stamps \
            and stamps["finished_at"] < stamps["started_at"]:
        return False
    return True


def parse_drill_evidence(raw: Any) -> bool:
    """有界证据字节判定：重复键/NaN/Infinity 拒绝，垃圾 False。"""
    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        return False

    from src.common.json_codec import strict_object_pairs as _no_dup, finite_parse_float

    def _no_const(_value):
        raise ValueError("non-finite constant")

    try:
        payload = json.loads(raw.decode("utf-8"),
                             object_pairs_hook=_no_dup,
                             parse_constant=_no_const, parse_float=finite_parse_float)
    except Exception:
        return False
    return judged_drill_evidence_ok(payload)


def judged_drill_status(value: Any) -> Optional[dict]:
    """演练状态计数 exact 形状；篡改缓存垃圾读 None 重算。"""
    if type(value) is not dict or set(value) != {
            "backup_files", "databases", "integrity_ok", "last_drill_ok"}:
        return None
    counts = {}
    for key, cap in (("backup_files", DRILL_BACKUP_FILES_CAP),
                     ("databases", DRILL_DATABASES_CAP),
                     ("integrity_ok", DRILL_DATABASES_CAP)):
        item = value.get(key)
        if type(item) is not int or not 0 <= item <= cap:
            return None
        counts[key] = item
    if counts["integrity_ok"] > counts["databases"]:
        return None
    last = value.get("last_drill_ok")
    if last is not None and type(last) is not bool:
        return None
    return {**counts, "last_drill_ok": last}


def judged_drill_cache_hit(hit: Any, now: Any) -> Optional[dict]:
    """缓存命中须 (有限单调戳, 判定状态) 且未过期/不在未来。"""
    if type(hit) not in (tuple, list) or len(hit) != 2:
        return None
    stamp, result = hit
    # drill-check-c: a huge-int stamp crashed math.isfinite
    # (OverflowError) instead of reading a cache miss.
    for value in (stamp, now):
        if type(value) is int:
            if abs(value) > 2**53:
                return None
        elif type(value) is float:
            if not math.isfinite(value) or abs(value) > 2**53:
                return None
        else:
            return None
    if not 0 <= now - stamp < 60.0:
        return None
    return judged_drill_status(result)


def judged_drill_history(value: Any) -> list:
    """drills 台账读面：只留判定行、封顶最新 100，垃圾行跳过。"""
    if type(value) is not list:
        return []
    out = []
    seen = set()
    # restore-check-f: 1000 garbage tail rows hid the real
    # ledger; scan a bounded 100k window past the garbage.
    start = max(0, len(value) - 100000)
    for index in range(start, len(value)):
        row = value[index]
        if type(row) is not dict:
            continue
        at = dict.get(row, "at")
        stamp = _parse_stamp(at)
        if stamp is None:
            continue
        cleaned = clean_drill_record(row, at=at.strip())
        if not cleaned["at"]:
            continue
        # drill-check-c: replaying one record must not inflate
        # the ledger; rows read in stamp order, newest last.
        identity = tuple(sorted(cleaned.items()))
        if identity in seen:
            continue
        seen.add(identity)
        out.append((stamp, index, cleaned))
    out.sort(key=lambda item: (item[0], item[1]))
    return [row for _stamp, _index, row in out[-DRILL_HISTORY_CAP:]]


# --- restore-check-b: CLI 计划/回收站记录/项目恢复形状 ---


def judged_sources(value: Any) -> Optional[list]:
    """恢复源选择判定：裸串是一个源（绝不逐字拆），列表逐项真文本
    去重封顶；任一垃圾条目整单拒绝（None），绝不静默部分恢复
    还报成功。None 读 None（调用方用包内源）。"""
    if value is None:
        return None
    if type(value) is str:
        name = _label(value)
        return [name] if name else None
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out: list = []
    seen_plain: set = set()
    seen_shadow: set = set()
    for item in value:
        name = _label(item)
        if name is None:
            return None
        # restore-check-j/l: case/leet spellings are one
        # source (``4lice`` beside ``alice``); shadow
        # judgement delegates grant, first spelling wins,
        # separator spellings stay distinct.
        from src.common.grant_value import _shadow_dup
        if not _shadow_dup(name, seen_plain, seen_shadow):
            out.append(name)
    return out


def judged_entry_size(value: Any) -> Optional[int]:
    """条目字节数：缺失读 0；只有真 int 非负有界，垃圾读 None
    （调用方跳过该条目，绝不 int() 崩/负字节假报）。"""
    if value is None:
        return 0
    if type(value) is not int:
        return None
    return value if 0 <= value <= 2**63 - 1 else None


def judged_entry_path(value: Any) -> Optional[str]:
    """条目路径真文本；容器绝不 str() repr 当落盘路径。"""
    return _path_text(value)


def judged_restore_id(value: Any) -> Optional[str]:
    """恢复对象 id：真文本、无空白/控制、封顶；垃圾读 None。"""
    text = _label(value)
    if text is None or any(c.isspace() for c in text):
        return None
    return text


def clean_trash_record(record: Any) -> Optional[dict]:
    """回收站记录读面清洗：容器字段绝不 str() repr 骑行进可见性
    判定/列表回显；垃圾文本读空串、垃圾时间读 None。"""
    if type(record) is not dict:
        return None

    def _text(key: str) -> str:
        return _label(dict.get(record, key)) or ""

    deleted_at = dict.get(record, "deleted_at")
    # restore-check-f: a giant int crashed math.isfinite
    # (OverflowError) and -0.0 rode non-canonical; bound first.
    if type(deleted_at) is int:
        if not 0 <= deleted_at <= 4102444800:
            deleted_at = None
    elif type(deleted_at) is float:
        if not math.isfinite(deleted_at) or deleted_at < 0 \
                or deleted_at > 4102444800:
            deleted_at = None
        elif deleted_at == 0:
            deleted_at = 0.0
    else:
        deleted_at = None
    if deleted_at is not None and deleted_at > \
            datetime.now(timezone.utc).timestamp() + 300:
        deleted_at = None
    stored_name = _path_text(dict.get(record, "stored_name")) or ""
    if stored_name and ("/" in stored_name or "\\" in stored_name
                        or not _alias_ok(stored_name)):
        stored_name = ""
    return {
        "backup_id": _text("backup_id"),
        "approval_id": _text("approval_id"),
        "account": _text("account"),
        "space_id": _text("space_id"),
        "area": _text("area"),
        "path": _path_text(dict.get(record, "path")) or "",
        "kind": _text("kind"),
        "deleted_by": _text("deleted_by"),
        "deleted_at": deleted_at,
        "stored_name": stored_name,
    }


# --- restore-check-c: 归档内形状（backup_manager.restore_backup 输入面） ---
# 归档是破坏性恢复的输入：exists/deleted/from_parent/sqlite 只有真
# bool，假值串 "false" 真值读会删真文件/假成功；容器 content 绝不
# repr 落盘；未知 type 绝不假成功；重复 JSON 键绝不后者胜。判定
# 不过整包拒绝（写第一个文件之前），绝不静默部分恢复还报成功。

_ARCHIVE_TYPES = frozenset({"file", "directory"})
_ARCHIVE_ABSENT_TYPES = frozenset(
    {"file", "directory", "unknown", "skipped_protected"})
_ARCHIVE_FLAGS = ("deleted", "from_parent", "sqlite")
_ARCHIVE_MAX_FILES = 1_000_000


def _exact_bool(value: Any) -> bool:
    return type(value) is bool


def _judged_machine_bound(marker: Any) -> bool:
    """标记只认生产者两种形状 {"file": 名} / {"env": [名]}。"""
    if type(marker) is not dict or not marker \
            or not set(marker) <= {"file", "env"}:
        return False
    if "file" in marker:
        name = _label(marker["file"])
        if name is None or "/" in name or "\\" in name \
                or not _alias_ok(name):
            return False
    if "env" in marker:
        names = marker["env"]
        if type(names) is not list or not names or len(names) > 64:
            return False
        seen = set()
        for name in names:
            judged = _label(name, 128)
            # restore-check-f: a fullwidth env name is not the
            # producer's ASCII name the caller will look up.
            if judged is None or judged != name or judged in seen \
                    or not all(c.isalnum() or c == "_" for c in judged):
                return False
            seen.add(judged)
    return True


def _judged_archive_entry(entry: Any) -> bool:
    """单文件条目形状：旗标真 bool、内容真文本、尺寸真 int。

    base64 条目须真可解码且 size/sha256 与解码字节对账
    （生产者口径），垃圾绝不拖到写一半才暴露；sha256 委托
    download_value 唯一判定，假哈希绝不冒充完整性证明。
    """
    if type(entry) is not dict:
        return False
    # restore-check-f: a shadow spelling of a known entry field
    # (fullwidth ``content``) is a second field beside the
    # judged one; canonical duplicate keys refuse whole.
    entry_keys = set()
    for key in entry:
        key_label = _label(key)
        if key_label is None or key_label in entry_keys:
            return False
        entry_keys.add(key_label)
        if _shadow_known_key(key, (
                "deleted", "from_parent", "sqlite",
                "machine_bound", "path", "encoding",
                "size_bytes", "sha256", "content",
                "content_b64", "exists", "type", "files",
                "file_count", "modified")):
            return False
    for flag in _ARCHIVE_FLAGS:
        if flag in entry and not _exact_bool(entry[flag]):
            return False
    if "machine_bound" in entry \
            and not _judged_machine_bound(entry["machine_bound"]):
        return False
    if "path" in entry and _path_text(entry["path"]) is None:
        return False
    if "encoding" in entry and (
            _label(entry["encoding"], 64) is None
            or _label(entry["encoding"], 64) != entry["encoding"]):
        return False
    if entry.get("deleted") is True or entry.get("from_parent") is True:
        return True
    # restore-check-k: a files entry contradicting itself
    # (exists=False / type=directory/garbage beside content)
    # and garbage modified rode the archive judgement.
    if "exists" in entry and entry["exists"] is not True:
        return False
    if "type" in entry and _vocab(
            entry["type"], _ARCHIVE_TYPES) != "file":
        return False
    if "modified" in entry:
        modified = entry["modified"]
        if type(modified) not in (int, float) \
                or not math.isfinite(modified) \
                or not 0 <= modified <= 4102444800 \
                or (modified == 0
                    and math.copysign(1.0, modified) < 0):
            return False
    size = entry.get("size_bytes")
    if size is not None and (
            type(size) is not int or not 0 <= size <= 2**63 - 1):
        return False
    digest = entry.get("sha256")
    if digest is not None:
        from src.common.download_value import judged_sha256
        if type(digest) is not str or judged_sha256(digest) is None:
            return False
        digest = judged_sha256(digest)
    # restore-check-i: secret extra field beside the judged
    # entry, both content spellings contradicting, and legacy
    # text content never reconciled against size/sha256.
    known = {"deleted", "from_parent", "sqlite", "machine_bound",
             "path", "encoding", "size_bytes", "sha256", "content",
             "content_b64", "exists", "type", "files",
             "file_count", "modified"}
    for key, value in entry.items():
        if key not in known and _secret_extra({key: value}):
            return False
    content_b64 = entry.get("content_b64")
    if content_b64 is not None and entry.get("content") is not None:
        return False
    if content_b64 is not None:
        if type(content_b64) is not str:
            return False
        try:
            from src.common.base64_codec import b64_decode
            raw = b64_decode(content_b64)
        except Exception:
            return False
    elif type(entry.get("content")) is str:
        try:
            raw = entry["content"].encode("utf-8")
        except UnicodeEncodeError:
            return False
    else:
        return False
    if size is not None and size != len(raw):
        return False
    if digest is not None \
            and hashlib.sha256(raw).hexdigest() != digest:
        return False
    return True


def clean_archive_data(backup_data: Any) -> Optional[dict]:
    """归档顶层/data/来源/条目全判定；任一垃圾整包读 None 拒绝。"""
    if type(backup_data) is not dict:
        return None
    # restore-check-i: encoded shadow ``data`` key and secret
    # extra top-level field rode the whole archive judgement.
    for key, value in backup_data.items():
        if _label(key) is None or _shadow_known_key(key, ("data",)):
            return None
        if key != "data" and _secret_extra({key: value}):
            return None
    data = backup_data.get("data")
    if type(data) is not dict or len(data) > 64:
        return None
    total_files = 0
    seen_plain: set = set()
    seen_shadow: set = set()
    for source_name, source_data in data.items():
        judged_source = _label(source_name)
        if judged_source is None \
                or type(source_data) is not dict:
            return None
        # restore-check-l: leet shadow source (``4lice``
        # beside ``alice``) was a second archive source;
        # shadow judgement delegates grant.
        from src.common.grant_value import _shadow_dup
        if _shadow_dup(judged_source, seen_plain, seen_shadow):
            return None
        # Encoded shadow source keys (``exist&#115;``) refuse.
        for key in source_data:
            if _label(key) is None or _shadow_known_key(key, (
                    "exists", "type", "path", "files",
                    "file_count", "size_bytes", "content",
                    "content_b64", "deleted", "from_parent",
                    "sqlite", "machine_bound", "encoding",
                    "sha256", "modified")):
                return None
        # restore-check-k: directory/absent path, size_bytes
        # and file_count were never judged (secret/variant
        # path and garbage counts rode the returned archive).
        if "path" in source_data and _path_text(
                source_data["path"]) is None:
            return None
        for count_key in ("size_bytes", "file_count"):
            if count_key in source_data:
                count = source_data[count_key]
                if type(count) is not int \
                        or not 0 <= count <= 2**63 - 1:
                    return None
        exists = source_data.get("exists")
        if not _exact_bool(exists):
            return None
        entry_type = _vocab(
            source_data.get("type"),
            _ARCHIVE_TYPES | _ARCHIVE_ABSENT_TYPES) \
            if source_data.get("type") is not None else None
        if not exists:
            if entry_type is not None and entry_type not in (
                    _ARCHIVE_ABSENT_TYPES):
                return None
            # Absent source carrying a file payload is a
            # contradiction; secret payload never rides it.
            if any(key in source_data for key in
                   ("files", "content", "content_b64")):
                return None
            for key, value in source_data.items():
                if key not in ("exists", "type", "path",
                               "size_bytes") \
                        and _secret_extra({key: value}):
                    return None
            continue
        if entry_type not in _ARCHIVE_TYPES:
            return None
        if entry_type == "file":
            if not _judged_archive_entry(source_data):
                return None
            total_files += 1
        else:
            for key, value in source_data.items():
                if key not in ("exists", "type", "path", "files",
                               "file_count", "size_bytes") \
                        and _secret_extra({key: value}):
                    return None
            files = source_data.get("files")
            if type(files) is not dict:
                return None
            if "file_count" in source_data and source_data[
                    "file_count"] != len(files):
                return None
            if "size_bytes" in source_data and all(
                    type(info) is dict
                    and type(info.get("size_bytes")) is int
                    for info in files.values()) and sum(
                    info["size_bytes"]
                    for info in files.values()) != source_data[
                    "size_bytes"]:
                return None
            total_files += len(files)
            if total_files > _ARCHIVE_MAX_FILES:
                return None
            seen_rel = set()
            for rel_path, file_info in files.items():
                if _path_text(rel_path) is None:
                    return None
                canonical = _identity(rel_path).casefold()
                if canonical in seen_rel:
                    return None
                seen_rel.add(canonical)
                # Windows 别名/保留名段装不上目标机，校验期拒绝，
                # 绝不解压/恢复中途失败留半成品。
                for segment in rel_path.replace("\\", "/").split("/"):
                    if segment in EMPTY_DOT_SEGMENTS \
                            or not _alias_ok(segment):
                        return None
                if not _judged_archive_entry(file_info):
                    return None
    return backup_data


def parse_archive_json(raw: Any) -> Optional[dict]:
    """归档 JSON 判定解析：重复键/NaN/Infinity/非 dict 整包拒绝。"""
    import json

    if type(raw) is not bytes:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    def _no_dup(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate archive key")
            out[key] = value
        return out

    from src.common.json_codec import finite_parse_float

    def _no_constant(value):
        raise ValueError("non-finite archive constant")

    try:
        parsed = json.loads(text, object_pairs_hook=_no_dup,
                            parse_constant=_no_constant, parse_float=finite_parse_float)
    except (ValueError, RecursionError):
        return None
    return clean_archive_data(parsed)


# --- restore-check-d: CLI stage/commit/rollback shapes ---

_CONCRETE_PATHS = (_Path, _PosixPath, _WindowsPath)
_MAX_COMMIT_PAIRS = 100000


def judged_concrete_path(value: Any) -> Optional[_Path]:
    """真 Path 具体类；evil 子类/容器/文本读 None，钩子不跑。"""
    return value if type(value) in _CONCRETE_PATHS else None


def judged_commit_pairs(value: Any) -> Optional[list]:
    """提交清单 exact 形状：list[(stage, final)]、落点不重复。

    垃圾读 None 由调用方整单拒绝（写第一个文件之前）；容器绝不
    repr 进错误、裸串绝不逐字拆、同一落点绝不后写覆盖先写。
    """
    if type(value) is not list or len(value) > _MAX_COMMIT_PAIRS:
        return None
    out = []
    seen_final = set()
    seen_stage = set()
    for item in value:
        if type(item) is not tuple or len(item) != 2:
            return None
        stage = judged_concrete_path(item[0])
        final = judged_concrete_path(item[1])
        if stage is None or final is None or stage == final:
            return None
        if _path_text(str(final)) is None \
                or _path_text(str(stage)) is None \
                or not _alias_ok(final.name):
            return None
        final_key = _canonical(str(final)).casefold()
        stage_key = _canonical(str(stage)).casefold()
        if final_key in seen_final or stage_key in seen_stage:
            return None
        seen_final.add(final_key)
        seen_stage.add(stage_key)
        out.append((stage, final))
    return out


def judged_stage_plan(value: Any) -> Optional[list]:
    """暂存计划 exact 形状：list[(final, entry dict, size int)]。

    final 文件名须单层真名（空/``.``/``..`` 拒绝，绝不把暂存
    目录本身当文件写）；entry 只认 exact dict；size 只认真 int。
    """
    if type(value) is not list or len(value) > _MAX_COMMIT_PAIRS:
        return None
    out = []
    seen_final = set()
    for item in value:
        if type(item) is not tuple or len(item) != 3:
            return None
        final = judged_concrete_path(item[0])
        if final is None or final.name in EMPTY_DOT_SEGMENTS \
                or "/" in final.name or "\\" in final.name \
                or "\x00" in final.name \
                or _path_text(str(final)) is None \
                or not _alias_ok(final.name):
            return None
        final_key = _canonical(str(final)).casefold()
        if final_key in seen_final:
            return None
        seen_final.add(final_key)
        if type(item[1]) is not dict:
            return None
        size = item[2]
        if type(size) is not int or not 0 <= size <= 2**63 - 1:
            return None
        out.append((final, item[1], size))
    return out


def judged_rollback_shapes(created_files: Any, created_dirs: Any,
                           existed: Any) -> tuple:
    """回滚清单清洗：只留真 Path/真文本键，垃圾丢弃不崩不删。

    restore-check-f: the scan was unbounded over garbage and a
    garbage prefix hid real created paths; scan a bounded 1M
    window, keep at most the commit-pair cap of real paths.
    """

    def _paths(value: Any) -> list:
        if type(value) is not list:
            return []
        out = []
        for item in islice(value, 1_000_000):
            if judged_concrete_path(item) is not None:
                out.append(item)
                if len(out) >= _MAX_COMMIT_PAIRS:
                    break
        return out

    keys = set()
    if type(existed) is set:
        for key in islice(existed, 1_000_000):
            if type(key) is str and len(key) <= 4096:
                keys.add(key)
                if len(keys) >= _MAX_COMMIT_PAIRS:
                    break
    return _paths(created_files), _paths(created_dirs), keys
