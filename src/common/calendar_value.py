"""日历形状判定唯一权威（calendar-check 20261227）。

残留面：本机日历 store 的入参/存量行/账号集/提醒窗与
.ics/CalDAV 入口形状。标题倒置、UID upsert、空账号集、
写闸与 UTC 窗口排序归既有 TS 判定/前批，本模块只判形状：
容器/垃圾/无界文本不进 sqlite、不进 IPC 信封、不回吐；
裸串账号集是一个 principal 不是逐字拆；一坏存量行跳过
不毒化整表；提醒分钟有界。存量坏行只跳过不回写不删。
"""
from __future__ import annotations

from src.common.policy_value import EMPTY_OR_DOT_SEGMENTS, HTTP_SCHEMES, DOT_SEGMENTS
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES

from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import PATH_TYPE_NAMES
from src.common.policy_value import RAISE_VERDICT_KEYS

import unicodedata
from datetime import date, datetime, timedelta, timezone
from itertools import islice
from pathlib import Path
from typing import Any, List, Optional
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
judged_calendar_method = _failure_method_or_none
judged_calendar_params = _failure_params_judged
calendar_error_parts = _fallback_error_parts

TITLE_MAX = 1000
LOCATION_MAX = 1000
DESCRIPTION_MAX = 10000
ID_MAX = 256
ACCOUNT_MAX = 256
UID_MAX = 256
SOURCE_MAX = 64
DUE_MINUTES_DEFAULT = 60
DUE_MINUTES_MAX = 1440

ACCOUNT_SET_MAX = 1000
ICS_MAX_BYTES = 5 * 1024 * 1024
EVENT_SCAN_MAX = 100000
COMPONENT_MAX = 10000

__all__ = [
    "account_ids_or_none", "account_or_none", "calendar_error_parts",
    "caldav_url_or_none", "datetime_or_none", "due_minutes",
    "cancelled_status", "duration_or_none", "event_id_or_none",
    "judged_calendar_method",
    "judged_calendar_params", "judged_calendar_space",
    "judged_calendar_verdict", "path_or_none", "text_or_none",
    "uid_or_none",
]


def text_or_none(value: Any, max_len: int, *,
                 allow_empty: bool = False,
                 identity: bool = False) -> Optional[str]:
    """有界真文本（strip 后）；容器/超界/空（不许空时）读 None。

    calendar-check-c: exact str only, evil subclass strip
    hooks never run; the copy is a plain str."""
    # calendar-check-e: a garbage cap crashed the comparison
    # and an astronomical cap widened the bound; the cap is
    # judged exact first.
    if type(max_len) is not int or not 1 <= max_len <= 100000:
        return None
    if type(value) is not str or len(value) > max_len:
        return None
    # NFC fold: NFD/NFC spellings are one visual text, never
    # two shadow titles/ids (calendar-check-e). Identity
    # faces fold NFKC too: a fullwidth id is the one id, not
    # a second beside it (calendar-check-f). Zs variants
    # canonicalise to a plain space for the same reason.
    text = unicodedata.normalize(
        "NFKC" if identity else "NFC", str.strip(value))
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    if not text:
        return "" if allow_empty is True else None
    # calendar-check-f: a leading combining mark has no base
    # glyph; it only splits a shadow spelling.
    if unicodedata.category(text[0]).startswith("M"):
        return None
    # calendar-check-d: control/format/surrogate chars and
    # secret-shaped text never ride into the store or back out.
    # calendar-check-e: Zl/Zp line/paragraph separators, CGJ
    # and tag chars split shadow spellings too; legitimate
    # ZWNJ/ZWJ (names, family emoji) are kept, and variation
    # selectors are refused on identity surfaces only (emoji
    # presentation in body text stays legitimate).
    for ch in text:
        code = ord(ch)
        if code == 0x034F or 0xE0000 <= code <= 0xE007F \
                or 0x20D0 <= code <= 0x20F0 \
                or 0xFE20 <= code <= 0xFE2F:
            return None
        if identity and (0xFE00 <= code <= 0xFE0F
                         or 0xE0100 <= code <= 0xE01EF):
            return None
        # calendar-check-f: enclosing/private-use/unassigned
        # glyphs (Me/Co/Cn) rode titles/ids as shadow
        # spellings; approval/auth faces already refuse them.
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES \
                and ch not in "\n\t\u200c\u200d":
            return None
    # calendar-check-h: invisible filler glyphs (Hangul/
    # Braille/halfwidth filler, object replacement) rode
    # titles as a wholly invisible event; filler judgement
    # delegates to the path authority.
    from src.common.path_value import filler_or_noncharacter

    if filler_or_noncharacter(text):
        return None
    from src.common.redaction import contains_secret

    if contains_secret(text):
        return None
    # calendar-check-f: separator-split secrets (s.k-/sk_-/
    # ghp/.) rode titles past the exact scan; split-secret
    # judgement delegates to the auth authority.
    from src.common.auth_value import _split_secret

    # ci49: a bare email UID (abc@google.com) is an identity,
    # not a credential (principal keep list parity).
    import re as _re
    if not _re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text) and _split_secret(text):
        return None
    # calendar-check-h: encoded / unicode-hyphen secrets
    # (%73k-..., sk&#45;..., sk\u2010...) rode titles past
    # both scans; decoding delegates to the protocol
    # authority, hyphens fold to the plain separator.
    from src.common.protocol_value import decoded_identity_text

    decoded = decoded_identity_text(text)
    folded = "".join(
        "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015"
        "\u2212\ufe58\ufe63\uff0d" else ch
        for ch in decoded)
    if folded != text and (contains_secret(folded)
                           or _split_secret(folded)):
        return None
    return text


def account_or_none(value: Any) -> Optional[str]:
    """账号 principal：空串是分账前旧数据合法值，容器读 None。

    calendar-check-e: non-empty accounts delegate to the
    principal sole authority (human:/NFC fold to one account;
    reserved role:/principal:/__unassigned__ and invisible
    shadow spellings refused) instead of a second weaker
    judgement here."""
    if type(value) is str and not str.strip(value):
        return ""
    from src.common.principal_names import principal_or_none

    return principal_or_none(value)


def event_id_or_none(value: Any) -> Optional[str]:
    """Event id/UID identity (calendar-check-f).

    Namespace/reserved placeholders, Windows device aliases,
    percent-encoded and traversal spellings, colon shadows
    and mixed-script homoglyphs were second ids beside the
    real one (import upsert never converged on them).
    Reserved judgement delegates to the principal authority,
    device stems and homoglyphs to the path authority;
    legitimate UID shapes (abc@google.com, urn:uuid:...)
    keep."""
    text = text_or_none(value, ID_MAX, identity=True)
    if text is None:
        return None
    import re

    from src.common.path_value import (
        _windows_alias_stem, mixed_homoglyph)
    from src.common.grant_value import _named_entity_shadow
    from src.common.principal_names import (
        reserved_principal_identity)

    # calendar-check-h: entity / injection-separator ids
    # (alice&ampbob, alice;bob, alice|bob) were second ids
    # beside the bare one; named-entity judgement delegates
    # to the grant authority.
    if _named_entity_shadow(text) \
            or any(ch in text for ch in ";|?#,<>") \
            or reserved_principal_identity(text) \
            or mixed_homoglyph(text) \
            or text.endswith(".") \
            or _windows_alias_stem(text.split(":", 1)[0]) \
            or re.search(r"%[0-9a-fA-F]{2}", text) \
            or "\\" in text or text.startswith("/") \
            or ".." in text.split("/") \
            or text.startswith(":") or text.endswith(":") \
            or "::" in text or ":$" in text \
            or ": " in text or " :" in text \
            or not text[0].isalnum() or not text[-1].isalnum() \
            or ".." in text or " " in text \
            or text.count("@") > 1 \
            or any(part in EMPTY_OR_DOT_SEGMENTS
                   for part in text.split("/")):
        # calendar-check-g: edge punctuation / empty or dot
        # segments / spaces / edge @ were second ids beside
        # the bare one (.alice, a//b, a/./b, a..b, alice@).
        return None
    return text


def uid_or_none(value: Any) -> Optional[str]:
    """Import UID: empty is legitimate (generated on insert);
    a present UID judges exactly as an event id, so a shadow
    spelling cannot split one imported event into two."""
    if type(value) is str and not str.strip(value):
        return ""
    return event_id_or_none(value)


def account_ids_or_none(value: Any) -> Optional[List[str]]:
    """账号集：None 不过滤；裸串一个 principal；垃圾元素丢弃
    （全垃圾读空集 fail-closed），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        account = account_or_none(value)
        return [account] if account is not None else []
    if type(value) not in (list, tuple, set, frozenset):
        # dict keys / generators / containers never split
        return []
    ids: List[str] = []
    seen = set()
    # calendar-check-d: bounded scan, a garbage flood cannot
    # make the judgement walk an unbounded container.
    # calendar-check-h: 10000 garbage/duplicate rows hid
    # the real account behind them (own schedule read
    # empty); scan wider, collect to the same cap.
    for item in islice(value, ACCOUNT_SET_MAX * 100):
        if len(ids) >= ACCOUNT_SET_MAX:
            break
        account = account_or_none(item)
        if account is not None and account not in seen:
            seen.add(account)
            ids.append(account)
    return ids


def datetime_or_none(value: Any) -> Optional[datetime]:
    """真 datetime，或 date 按当天 00:00 UTC（全天日程）；其余 None。

    calendar-check-c: exact types only, evil subclass
    tzinfo hooks never run; returns a plain copy."""
    if type(value) is datetime:
        plain = datetime(value.year, value.month, value.day,
                         value.hour, value.minute, value.second,
                         value.microsecond, tzinfo=value.tzinfo,
                         fold=value.fold)
        if plain.tzinfo is None:
            return plain.replace(tzinfo=timezone.utc)
        # calendar-check-d: a tampered tzinfo hook must not
        # crash or echo later; normalise to plain UTC here.
        try:
            offset = plain.utcoffset()
            if offset is None:
                return plain.replace(tzinfo=timezone.utc)
            return plain.astimezone(timezone.utc)
        except Exception:
            return None
    if type(value) is date:
        return datetime(value.year, value.month, value.day,
                        tzinfo=timezone.utc)
    return None


def due_minutes(value: Any) -> int:
    """提醒窗分钟：真 int 钳 [1,1440]，垃圾读默认 60。"""
    from src.common.policy_value import clamped_int
    return clamped_int(value, DUE_MINUTES_DEFAULT, 1, DUE_MINUTES_MAX)


def path_or_none(value: Any) -> Optional[Path]:
    if type(value).__name__ in PATH_TYPE_NAMES \
            and type(value).__module__ == "pathlib":
        value = str(value)
    # calendar-check-d: NUL/control/bidi/secret-shaped paths
    # are judged text first, never handed to the filesystem.
    text = text_or_none(value, 4096)
    if text is None and type(value) is str:
        # A topic-naming directory (test_sync_credential_shapes0,
        # pytest tmp dir) is not a labelled credential: probe
        # with topic segments neutralised (path authority),
        # while a real secret elsewhere still refuses via the
        # probe and contains_secret on the original.
        from src.common.path_value import topic_probe_path
        from src.common.redaction import contains_secret

        probe = topic_probe_path(value)
        if probe != value and not contains_secret(value) \
                and text_or_none(probe, 4096) is not None:
            text = value
    if text is None:
        return None
    # calendar-check-e: Windows aliases one store file under
    # several spellings (CON.json, ADS colon, trailing dot);
    # every segment delegates to the path sole authority.
    from src.common.path_value import alias_component_or_none

    for index, part in enumerate(text.replace("\\", "/").split("/")):
        if part in EMPTY_DOT_SEGMENTS:
            continue
        if index == 0 and len(part) == 2 and part[1] == ":" \
                and part[0].isascii() and part[0].isalpha():
            continue  # Windows drive segment, not an ADS colon
        if alias_component_or_none(part) is None:
            return None
    return Path(text)


def caldav_url_or_none(value: Any) -> Optional[str]:
    """CalDAV 入口只认 https（本机 loopback 可 http）有主机无凭据 URL；
    file: 等 scheme 与 userinfo 凭据不进连接。"""
    from urllib.parse import urlsplit

    url = text_or_none(value, 2048)
    if url is None:
        return None
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        return None
    # calendar-check-d: bad written port, percent-encoded
    # host and fragment (secret riding) never connect.
    # calendar-check-h: a query string rode credentials
    # (?password=/ ?token=) into the connector beside the
    # judged host/path; a CalDAV endpoint needs no query.
    if parts.scheme not in HTTP_SCHEMES or not host \
            or parts.username or parts.password or parts.fragment \
            or parts.query \
            or "%" in host or (port is not None
                               and not 1 <= port <= 65535):
        return None
    # calendar-check-e: whitespace anywhere and malformed host
    # labels (empty label, leading/trailing hyphen) rode into
    # the connector; IP literals and single-label LAN hosts
    # (localhost, nextcloud.local) stay legitimate.
    if any(ch.isspace() for ch in url):
        return None
    # caldav-check-b: the password rides this URL, so plain
    # http is loopback-only (any spelling, delegated to the
    # discovery host authority); the gateway path accepted
    # http://example.com while the tool gate required https.
    # Numeric garbage hosts (999.999.999.999) are not names.
    from src.common.discovery_value import (
        host_class_or_none, numeric_host_ok)

    if not numeric_host_ok(host):
        return None
    if parts.scheme == "http" \
            and host_class_or_none(url) != "loopback":
        return None
    import ipaddress

    try:
        ipaddress.ip_address(host)
    except ValueError:
        labels = host.rstrip(".").split(".")
        if not host.rstrip(".") or any(
                not label or label.startswith("-")
                or label.endswith("-")
                or not all(ch.isascii() and (ch.isalnum()
                                             or ch == "-")
                           for ch in label)
                for label in labels):
            return None
    # calendar-check-g: encoded/dot traversal and empty path
    # segments rode into the connector (the server resolves a
    # different calendar than the one judged).
    from urllib.parse import unquote

    segments = parts.path.split("/")
    for index, segment in enumerate(segments):
        decoded = unquote(segment)
        if decoded in DOT_SEGMENTS or "/" in decoded \
                or "\\" in decoded:
            return None
        if segment == "" and 0 < index < len(segments) - 1:
            return None
    return url


def cancelled_status(value: Any) -> bool:
    """ICS STATUS:CANCELLED is not a live event
    (calendar-check-g); exact bounded text only.

    calendar-check-h: shadow spellings (fullwidth,
    entity-encoded) imported as live events; the word
    folds NFKC + protocol decoding to the one status."""
    if type(value) is not str or len(value) > 64:
        return False
    from src.common.protocol_value import decoded_identity_text

    folded = unicodedata.normalize(
        "NFKC", decoded_identity_text(str.strip(value)))
    return folded.casefold() == "cancelled"


def duration_or_none(value: Any) -> Optional[timedelta]:
    """ICS DURATION judged (calendar-check-g): exact timedelta,
    non-negative and bounded; garbage/negative/astronomical
    durations never ride as end=None."""
    if type(value) is not timedelta:
        return None
    if value < timedelta(0) or value > timedelta(days=3660):
        return None
    return value


def judged_calendar_verdict(verdict: Any, facts: Any) -> Optional[dict]:
    """调用方 verdict 回填对账（calendar-check-c）。

    TS 核心仍是判定权威；这里只拒与 staged facts
    自相矛盾的 verdict（bogus action 照过 validate、
    fake empty 藏日程、insert_new 造重复、extra_count
    扩删、import bogus 崩 dtstart、raise source 容器
    repr 回吐）。exact 键集，额外 secret 键拒绝。"""
    if type(verdict) is not dict or type(facts) is not dict:
        return None
    action = verdict.get("action")
    if type(action) is not str:
        return None
    # calendar-check-e: staged facts are exact-typed first;
    # an evil-eq phase/outcome hook forged the branch, a
    # secret-shaped stage echoed back, and an astronomical
    # count rode the reconciliation.
    outcome = facts.get("outcome")
    if outcome is not None and type(outcome) is not str:
        return None
    if outcome == "error":
        stage = text_or_none(facts.get("error_stage"), SOURCE_MAX,
                             identity=True)
        if set(verdict) == RAISE_VERDICT_KEYS \
                and action == "raise" and stage is not None \
                and type(verdict.get("source")) is str \
                and verdict.get("source") == stage:
            return {"action": "raise", "source": stage}
        return None
    phase = facts.get("phase")
    if type(phase) is not str:
        return None
    expected = None
    if phase == "validate":
        title_empty = facts.get("title_empty")
        inverted = facts.get("end_before_start")
        if type(title_empty) is not bool \
                or type(inverted) is not bool:
            return None
        expected = "refuse_title" if title_empty else \
            "refuse_range" if inverted else "proceed"
    elif phase == "account_set":
        filtered = facts.get("filtered")
        count = facts.get("account_count")
        if type(filtered) is not bool or type(count) is not int \
                or not 0 <= count <= ACCOUNT_SET_MAX:
            return None
        expected = "empty" if filtered and count == 0 else "proceed"
    elif phase == "import_row":
        flags = [facts.get(k) for k in
                 ("summary_empty", "has_dtstart", "inverted")]
        if any(type(f) is not bool for f in flags):
            return None
        expected = "skip" if flags[0] or not flags[1] or flags[2] \
            else "proceed"
    elif phase == "upsert":
        uid_empty = facts.get("uid_empty")
        match = facts.get("match_count")
        if type(uid_empty) is not bool or type(match) is not int \
                or not 0 <= match <= EVENT_SCAN_MAX:
            return None
        if uid_empty:
            expected = "insert_new"
        elif match == 0:
            expected = "insert"
        else:
            if set(verdict) != {"action", "extra_count"} \
                    or action != "update_keep" \
                    or type(verdict.get("extra_count")) is not int \
                    or verdict["extra_count"] != match - 1:
                return None
            return {"action": "update_keep",
                    "extra_count": match - 1}
    else:
        return None
    if set(verdict) != {"action"} or action != expected:
        return None
    return {"action": expected}


def judged_calendar_space(value: Any) -> Optional[str]:
    """双引擎 calendar.store 信封 Space（账号 envelope）：
    有界账号文本，容器/超界/空读 None，不 repr 骑行。"""
    # The unbound envelope bucket is a legitimate space claim
    # here (empty account -> global_legacy, see
    # calendar_store_judgement.GLOBAL_SPACE); principal
    # judgement refuses it as a *person*, which must not make
    # every unfiltered calendar call raise MissingSpaceError.
    if type(value) is str and value.strip() == "global_legacy":
        return "global_legacy"
    account = account_or_none(value)
    return account or None
