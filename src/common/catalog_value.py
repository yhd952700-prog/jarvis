"""Catalog shape judgement sole authority (catalog-check 20261226).

Catalogues (model-management routing catalog, executor capability
catalog, local skill catalog) read stored/caller shapes at the exact
point where a wrong reading puts a disabled model into routing,
splits a bare owner string into single characters so account "a"
borrows alice's Key, or rides a list ``name`` into the directory as
a repr. This module only judges shapes, fail-closed: text is never
str()-ified from containers, a bare string is one principal /
capability (never split), safety flags are on only for the real
``True``/``1``, and bad stored rows are skipped instead of poisoning
the whole catalog. Which model routes, which capability may run and
whether a skill may install stay with their existing gates; the
adapter catalog judgement stays with the TS core
(``adapter.catalog``) and the skill-library display/version/install
judgement with ``skill.library`` -- neither is redone here.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES

from src.common.principal_names import RESERVED_SPACE_IDS

import unicodedata
import urllib.parse
from itertools import islice
from typing import Any, Optional
from .distill_value import bare_email_text as _bare_email
from src.common.session_value import secret_shaped_text
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import NULL_WORDS
from src.common.policy_value import SPACE_JOINER_CHARS
enabled_or_false = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)

MAX_LABEL = 200
MAX_PRINCIPAL = 200
MAX_CAPABILITIES = 128
MAX_URL = 2000


def _unsafe(ch: str) -> bool:
    # ZWNJ/ZWJ keep legitimate name use; CGJ / variation selectors
    # split one visual label into a shadow identity.
    if ch in JOINER_CHARS:
        return False
    # Private-use / unassigned / enclosing-mark codepoints render
    # as nothing portable and split one visual label into a
    # shadow identity (label-check-d).
    return unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES or (
        "\u20d0" <= ch <= "\u20f0") or ch == "\u034f" or (
        "\ufe00" <= ch <= "\ufe0f") or (
        "\U000e0100" <= ch <= "\U000e01ef") or (
        0xFDD0 <= ord(ch) <= 0xFDEF) or ord(ch) & 0xFFFE == 0xFFFE


_secret = secret_shaped_text  # sole authority (ci-other-cluster-a18)


def _label_shape_refused(text: str) -> bool:
    """Delegate to the one identity-shape authority.

    principal-check-m moved the traversal/entity/$-device/
    wrapped-reserved judgement into principal_names (the base
    identity authority lacked it); this face keeps no copy.
    """
    from src.common.principal_names import identity_shape_refused
    return identity_shape_refused(text)


def _encoded_variant_refused(text: str) -> bool:
    """Encoded/variant single-token second spelling.

    catalog-check-i: ``caf&eacute;`` / ``alice=20bob`` (QP) /
    ``alice。bob`` / ``alice‐bob`` / ``agent∶alice`` /
    ``alice⦂bob`` (grant-check-o: Z-notation/triangular
    colon variants missed the table; approval-check-n:
    U+29C2 likewise) posed
    beside the canonical label while entity/percent spellings
    already refused.  Decoding delegates to the protocol
    authority; display phrases with spaces keep their dash /
    entity typography.
    """
    if " " in text:
        return False
    # Variant punctuation only between ASCII identity
    # characters: CJK sentence punctuation (目录。) and
    # digit ranges are not identity spellings.
    # Variant slash/backslash separators (label-check-g):
    # fraction/division/big-solidus/box-drawing slashes and a
    # bare backslash address beside the slash label in one
    # token (..\u2044evil traversal, alice\\bob windows
    # spelling); spaced typography keeps.
    if any(ch in text for ch in
           "\u2044\u2215\u29f8\u29f5\u2571\u2572\u2216\\"):
        return True
    for i, ch in enumerate(text):
        if ch in ("。｡‐‑‒–—−·・•∶꞉\u16eb\u0701\u2027\u02f8\u02cd"
                  "\u2982\u02d0\u02d1\u29c2"
                  # principal-check-o: horizontal bar / word
                  # separator / Armenian full stop / danda /
                  # proportion / caret / two-em dash variants
                  # missed the table beside alice-bob/alice.bob.
                  "\u2015\u2e31\u0589\u0964\u2237\u2038"
                  "\u2e3a\u2e3b"
                  # grant-check-p: bullet/dot operators and
                  # Syriac/Samaritan/Mongolian dot-colon variants
                  # missed the table beside alice.bob/alice:bob.
                  "\u2219\u22c5\u0702\u0703\u0704\u0830\u180a") \
                and 0 < i < len(text) - 1:
            left, right = text[i - 1], text[i + 1]
            if left.isascii() and right.isascii() \
                    and left.isalnum() and right.isalnum() \
                    and (left.isalpha() or right.isalpha()):
                return True
    from src.common.protocol_value import decoded_identity_text
    if decoded_identity_text(text) != text:
        return True
    if "=" in text:
        import quopri
        import re
        if re.search(r"=[0-9A-Fa-f]{2}", text):
            decoded = quopri.decodestring(
                text.encode("utf-8", "ignore")).decode(
                    "utf-8", "ignore")
            if decoded and decoded != text:
                return True
    return False


def _leet_reserved_refused(text: str) -> bool:
    """Leet reserved placeholder (label-check-h).

    ``nu11`` / ``n0ne`` / ``undef1ned`` / ``gl0bal_legacy``
    posed beside the bare reserved word while department /
    registry faces already refused leet placeholders.
    Judgement delegates to the retention shadow-word
    authority; ``1`` respells both ``l`` (nu11) and ``i``
    (undef1ned), so both candidates judge.
    """
    from src.common.retention_value import shadow_word
    reserved = ("null", "none", "undefined", "globallegacy",
                "unassigned")
    return shadow_word(text) in reserved or shadow_word(
        text.replace("1", "i")) in reserved


_LABEL_CACHE: dict = {}


def label_or_none(value: Any, high: int = MAX_LABEL, *,
                  allow_secret=False, allow_reserved=False):
    # Success-only memo (ci40266): pure judgement re-run on the
    # same labels on hot paths (store writes, audit attribution).
    # Only passed labels retained, bounded exact-str keys; refused
    # or secret-shaped text is never cached.
    if type(value) is str and len(value) <= 256 \
            and type(high) is int \
            and allow_secret in (True, False) \
            and allow_reserved in (True, False):
        key = (value, high, allow_secret, allow_reserved)
        hit = _LABEL_CACHE.get(key)
        if hit is not None:
            return hit
        result = _label_or_none_uncached(
            value, high, allow_secret=allow_secret,
            allow_reserved=allow_reserved)
        if result is not None:
            if len(_LABEL_CACHE) >= 8192:
                _LABEL_CACHE.clear()
            _LABEL_CACHE[key] = result
        return result
    return _label_or_none_uncached(
        value, high, allow_secret=allow_secret,
        allow_reserved=allow_reserved)


def _label_or_none_uncached(value: Any, high: int = MAX_LABEL, *,
                            allow_secret: bool = False,
                            allow_reserved: bool = False) -> Optional[str]:
    """Single-line bounded label; containers/control read None.

    Exact str only (a subclass strip() fabricated "admin"),
    raw length first (megabyte padding never scanned whole),
    secret-shaped and invisible-format text refused, and a
    garbage/astronomical cap refuses instead of crashing or
    widening the bound (catalog-check-e).
    """
    # Allow flags exact (catalog-check-g): a garbage truthy
    # allow_secret="false" / allow_reserved=1 bypassed the
    # secret/reserved judgement; only real True allows.
    allow_secret = allow_secret is True
    allow_reserved = allow_reserved is True
    if type(high) is not int or not 1 <= high <= 100_000:
        return None
    if type(value) is not str or len(value) > high + 1024:
        return None
    # NFKC (label-check): a fullwidth spelling is the same label,
    # not a shadow identity beside the ASCII one.
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or len(text) > high:
        return None
    if any(_unsafe(ch) for ch in text):
        return None
    # Invisible fillers (label-check-g): Khmer inherent-aq
    # fillers are combining marks, so the demarked shadow fold
    # below read alice\u17b4bob as alicebob and kept it beside
    # the bare label; judgement delegates to the one filler
    # set the principal/path faces already refuse.
    from src.common.principal_names import _INVISIBLE_FILLERS
    if any(ch in _INVISIBLE_FILLERS for ch in text):
        return None
    # Overlay marks (label-check-h): combining strike /
    # underline / overline split one visual label into a
    # shadow identity beside the bare label while principal /
    # actor / approval faces already refused them; judgement
    # delegates to the principal overlay authority, composing
    # accents (cafe + acute) keep.
    from src.common.principal_names import overlay_mark_refused
    if overlay_mark_refused(text):
        return None
    # Canonical identity (catalog-check-f): Zs variants (NBSP /
    # ideographic space) and whitespace runs are one label, not
    # shadow identities splitting capability/task/preset keys;
    # pure combining marks / ZWJ have no visible substance, and
    # a secret split by a space still reads secret compacted.
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in text).split())
    if not text or all(
            unicodedata.category(ch).startswith("M")
            or ch in SPACE_JOINER_CHARS for ch in text):
        return None
    # Leading combining mark (catalog-check-g) has no base
    # character and splits one label into a shadow identity;
    # internal marks (café) keep.
    if unicodedata.category(text[0]).startswith("M"):
        return None
    # Substance + shadow spelling (label-check): pure punctuation
    # ("!!!") is no label (exact "*" wildcard and symbol labels
    # keep), and a homoglyph / invisible-filler spelling is a
    # shadow identity -- judgement delegates to the one shadow
    # fold authority, accented names keep their marks.
    if text != "*" and not any(
            ch.isalnum() or unicodedata.category(ch).startswith("S")
            for ch in text):
        return None
    from src.common.principal_names import shadow_fold_text
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in JOINER_CHARS).casefold()
    if shadow_fold_text(text) != demarked:
        return None
    # Joiner shadow (label-check-d): ZWNJ/ZWJ keep legitimate
    # script/emoji and established internal use (catalog-check
    # e/f: "a\u200db", "name\u200cpart"), but a joiner at an
    # edge or beside space/punctuation is invisible filler
    # splitting one label into a shadow identity.
    for i, ch in enumerate(text):
        if ch in JOINER_CHARS:
            neighbours = (text[i - 1] if i else "",
                          text[i + 1] if i + 1 < len(text) else "")
            if any(not nb or unicodedata.category(nb)[0] in "PZ"
                   for nb in neighbours):
                return None
    # Reserved/namespace second identities (label-check-d/e):
    # null/none/undefined placeholders and agent:/human//bot:/
    # owner:/system:/space:/team: spellings posed as catalog
    # labels (model/provider/owner) beside the bare label while
    # principal faces already refused them.  Judgement delegates
    # to the one principal authority (the local placeholder /
    # role: copy is deleted); "null corp" / "llama3:8b" /
    # "read:docs" / email shapes keep.
    # ci35: allow_reserved is for non-identity faces only --
    # free text ("null" description) and OIDC declarations
    # (response_type "none") are ordinary words there, while
    # identity labels keep refusing placeholders.
    # Allow flags are exact True only (catalog-check-g): a
    # garbage "false"/1 from a stored/caller shape read truthy
    # and bypassed the reserved/secret judgement whole.
    if allow_reserved is not True:
        from src.common.path_value import _windows_alias_stem
        from src.common.principal_names import (
            reserved_principal_identity)
        if reserved_principal_identity(text) \
                or _leet_reserved_refused(text):
            return None
        # Non-ASCII namespace separator (label-check-h):
        # human + CJK/emoji/symbol + alice posed beside the
        # bare label while consent / mascot / department
        # faces already refused the folded namespace spelling;
        # folding delegates to the grant authority, judgement
        # to the principal reserved authority.  alice + CJK +
        # bob and pure CJK labels keep.
        from src.common.grant_value import (
            _nonascii_separator_copies)
        if any(reserved_principal_identity(copy)
               for copy in _nonascii_separator_copies(text)):
            return None
        # Windows alias / ADS spellings (label-check-e): CON /
        # con.txt / progra~1 / alice. / alice:ads / alice::$DATA
        # address a different file than spelled on Windows and
        # split one label into a shadow identity; judgement
        # delegates to the path authority stem check.
        segments = text.replace("\\", "/").split("/")
        if text.endswith(".") or text.startswith(":") \
                or text.endswith(":") or ":$" in text \
                or text.rsplit(":", 1)[-1].casefold() == "ads" \
                and ":" in text \
                or any(_windows_alias_stem(seg.split(":", 1)[0])
                       for seg in segments):
            return None
        # Percent-encoded shadow spelling (label-check-e):
        # alice%3aads / %61lice / alice%20bob is the same label
        # in encoded form beside the bare one (and an encoded
        # secret prefix read clean); a bare % ("100% coverage")
        # keeps.
        for i, ch in enumerate(text[:-2]):
            if ch == "%" and all(
                    c in "0123456789abcdefABCDEF"
                    for c in text[i + 1:i + 3]):
                return None
        # Traversal/entity/$-device/wrapped shapes delegate
        # the one shared shape judgement (catalog-check-h;
        # the registry face judges the same shapes).
        if _label_shape_refused(text) \
                or _encoded_variant_refused(text):
            return None
    # allow_secret (gdpr-check-d): an erasure scope selector may
    # name a secret-shaped category for deletion; it is never
    # reported by name, only matched canonically.
    # Separator-split secret (label-check-d/f): a secret split
    # by any punctuation (s,k- / ghp, / sk; spellings rode past
    # the local separator table) is the same secret; judgement
    # delegates to the one grant split-secret authority, the
    # local weaker table copy is deleted.
    # Bare email (label-check-h): alice@example.com read
    # secret-shaped and refused while principal-check-o /
    # label-check-g keep it as a legitimate identity label;
    # a bare email is PII, not a credential.  Labelled email
    # text is not a bare fullmatch and still judges below.
    import re as _re
    _is_bare_email = _bare_email(text)
    # Channel composite / phone sender identity (ci45 inbox):
    # telegram:alice:1001 and whatsapp:+8613800000000:SMabcdef
    # are dedupe identities, not labelled PII/credentials; a
    # secret-shaped segment still judges below.
    _channel_id = _re.fullmatch(
        r"(?:telegram|whatsapp|gmail|email|slack|discord|"
        r"signal|matrix|webchat|console|inbox):(?:\+\d{7,15}|"
        r"[A-Za-z0-9._%+@-]{1,128})"
        r"(?::[A-Za-z0-9._-]{1,128})?", text) \
        or _re.fullmatch(r"\+\d{7,15}", text) \
        or _re.fullmatch(
            r"(?:\+\d{7,15}|[A-Za-z0-9._%+@-]{1,128})"
            r":[A-Za-z0-9._-]{1,128}", text)
    if _channel_id:
        # ci-cluster-shard28: a secret stem is not a channel
        # composite -- sk:-<30> / sk_:<30> matched the generic
        # composite shape and rode the exemption whole while
        # sk-.<30> already refused.  Channel stems above and
        # ordinary composites (alice:1001) keep.
        # ci-cluster-shard29: xoxb/ghu/glpat/... stems missed
        # this exemption table and rode it whole.
        _stem = text.split(":", 1)[0].strip("_-").casefold()
        if _stem.replace("-", "_") in (
                "sk", "ghp", "gho", "ghu", "ghs", "ghr",
                "github_pat", "akia", "aiza", "xox", "xoxb",
                "xoxp", "xoxa", "xoxr", "xoxs", "glpat", "gsk",
                "hf", "npm", "pypi", "eyj",
                # ci-cluster-shard31 compound stems
                "sk_ant", "sk_proj", "sk_live", "sk_test",
                "rk_live", "whsec", "xoxe", "xapp", "asia",
                "aizasy", "dop_v1", "shpat", "sq0atp", "ya29"):
            _channel_id = None
        from src.common.distill_value import secret_shaped as _ss
        _segs = text.split(":")
        if _segs[0] in ("telegram", "whatsapp", "gmail",
                        "email", "slack", "discord", "signal",
                        "matrix", "webchat", "console", "inbox"):
            _segs = _segs[1:]
        from src.common.privacy_value import _is_plaintext_field
        if any(_ss(seg) or _is_plaintext_field(seg)
               for seg in _segs
               if not _re.fullmatch(r"\+\d{7,15}", seg)):
            _channel_id = None
    # ci49: allow_reserved free text "(null)" is an ordinary
    # word; labelled judgement must not re-refuse it as secret.
    _reserved_free = allow_reserved is True and text.strip(
        "()[]{}<>'\"`*.,!-_").casefold() in NULL_WORDS
    if allow_secret is not True and not _is_bare_email \
            and not _channel_id and not _reserved_free:
        from src.common.grant_value import _split_secret
        # Underscore is a secret character itself, so the grant
        # punctuation fold keeps it; s_k- is still the split
        # spelling of sk- (catalog-check-g).
        from src.common.distill_value import secret_shaped
        if _secret(text) or _split_secret(text) \
                or secret_shaped(text) \
                or _secret(text.replace("_", "")) \
                or _secret(text.replace("_", "-")):
            return None
    return text


def label_or_empty(value: Any, high: int = MAX_LABEL) -> str:
    """Stored label read surface: garbage reads empty, never repr."""
    return label_or_none(value, high) or ""


#: Registry-id namespace stems: a colon/slash/semicolon/@ spelling
#: (``agent:file_write``) is a namespace second identity, while the
#: dotted spelling (``jarvis.memory.search``, ``system.status``,
#: ``team.delegate``) is the canonical registry id form itself.
_REGISTRY_NAMESPACE_STEMS = (
    "role", "principal", "human", "agent", "bot", "user",
    "owner", "space", "company", "system", "admin", "root",
    "service", "team", "group", "member", "employee", "ceo",
    "jarvis", "session", "device",
    # catalog-check-i: principal-check-n role namespace
    # synonyms posed as registry ids beside the bare id.
    "subject", "login", "chief", "guest", "viewer",
    "assistant")


def registry_label_or_none(
        value: Any, high: int = MAX_LABEL, *,
        allow_namespace: bool = False) -> Optional[str]:
    """Registry id (tool/capability/job) shape or None.

    Dotted registry names (``jarvis.memory.search``,
    ``system.status``, ``admin.full``) are registry ids, not
    principals: the principal namespace judgement in
    :func:`label_or_none` refused every one of them once dotted
    separator spellings (``agent.alice``) were judged reserved
    principal identities, so no built-in tool could register and
    chat/quota/usage all failed downstream (ci38-chat, CI
    52370185218).  This is the one registry-face judgement
    (executor capability and tool faces delegate here, no second
    copy): colon/slash/semicolon/@ namespace spellings, reserved
    placeholders, Windows alias/ADS, percent-encoded, shadow and
    split-secret shapes still refuse; principal faces keep
    :func:`label_or_none` and still refuse ``agent.alice``.
    """
    # allow_reserved: registry names are a non-principal face;
    # reserved/namespace judgement below is registry-shaped.
    label = label_or_none(value, high, allow_reserved=True)
    if label is None:
        return None
    from src.common.org_value import _shadow_text, _split_secret
    from src.common.path_value import (
        _windows_alias_stem, mixed_homoglyph)
    from src.common.principal_names import shadow_fold_text
    squashed = shadow_fold_text(label).replace(" ", "").casefold()
    if squashed in ("null", "none", "undefined", "n/a",
                    *RESERVED_SPACE_IDS) \
            or _leet_reserved_refused(label):
        return None
    # Non-ASCII namespace separator (label-check-h):
    # human + CJK + file_write posed beside the bare
    # registry id; folding delegates to the grant authority,
    # the folded stem judges against the registry stems.
    if allow_namespace is not True:
        from src.common.grant_value import (
            _nonascii_separator_copies)
        for copy in _nonascii_separator_copies(label):
            stem, found, rest = copy.casefold().partition(":")
            if found and rest \
                    and stem in _REGISTRY_NAMESPACE_STEMS:
                return None
    # allow_namespace (tag face): ``bot:<id>`` / ``space:<id>``
    # tags are canonical namespace tags, not identity claims;
    # the extracted id is judged as identity downstream.
    for sep in (() if allow_namespace is True
                else (":", "/", ";", "@")):
        stem, found, rest = squashed.partition(sep)
        if found and rest and stem in _REGISTRY_NAMESPACE_STEMS:
            if sep == "@" and "." in rest:
                continue
            return None
    if _label_shape_refused(label) \
            or _encoded_variant_refused(label) \
            or _windows_alias_stem(label) \
            or _windows_alias_stem(label.split(":", 1)[0]) \
            or "%" in label and any(
                all(c in "0123456789abcdefABCDEF"
                    for c in label[i + 1:i + 3])
                for i, ch in enumerate(label[:-2]) if ch == "%") \
            or "\\" in label or label.startswith("../") \
            or label in DOT_SEGMENTS or label.endswith(".") \
            or ":$" in label or label.casefold().endswith(":ads") \
            or _shadow_text(label) or mixed_homoglyph(label) \
            or (_split_secret(label) and not _bare_email(label)):
        return None
    return label


def principals_or_empty(value: Any) -> set:
    """Owner/visibility set: a bare string is ONE principal.

    ``"alice"`` must never become {'a', 'l', 'i', 'c', 'e'} (that
    let account "a" match alice's scope). Judgement delegates to
    the principal authority (principal-check-g: this copy kept
    ``human:alice`` split from ``alice``, accepted ``role:`` /
    secret-shaped / overlong principals, scanned sets unbounded,
    and evil subclass hooks crashed with the secret in the error).
    """
    from src.common.principal_names import (
        principals_or_empty as _judged)
    return set(_judged(value))


def capabilities_or_none(value: Any) -> Optional[list]:
    """Capability selection: bare string is one capability.

    None means unset ([]); a real list/tuple/set of labels deduped
    in order; any garbage entry rejects the whole selection.
    """
    if value is None:
        return []
    if type(value) is str:
        label = registry_label_or_none(value, 128)
        return [label] if label else None
    if type(value) not in (list, tuple, set, frozenset):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    # Exact set/frozenset judged sorted (catalog-check-f): the
    # doc always promised a set, the code refused it, and set
    # iteration order must never leak into routing order.
    if type(value) in (set, frozenset):
        # Exact str only before sorting (catalog-check-g): an
        # evil subclass repr() hook crashed the pure judgement
        # with its payload in the error.
        if any(type(item) is not str for item in value):
            return None
        items = sorted(value)
    else:
        items = value
    out: list = []
    seen: set = set()
    for item in items:
        label = registry_label_or_none(item, 128)
        if label is None:
            return None
        # Case-shadow duplicate (catalog-check-g): Vision /
        # VISION are one capability, not two routing entries.
        if label.casefold() not in seen:
            seen.add(label.casefold())
            out.append(label)
    return out


def base_url_or_none(value: Any) -> Optional[str]:
    """Model base_url: unset reads "", garbage reads None.

    Only http(s) URLs with a host and no embedded credentials or
    whitespace/control; a list/``javascript:``/userinfo value must
    never ride into a routing profile (caller skips the record).
    """
    if value is None:
        return ""
    if type(value) is not str or len(value) > MAX_URL + 1024:
        return None
    text = value.strip()
    if not text:
        return ""
    if len(text) > MAX_URL or any(
            ch.isspace() or _unsafe(ch) for ch in text):
        return None
    if _secret(text):
        return None
    # Split-secret in path/query (catalog-check-g/h): s.k- /
    # s,k- / s;k-<token> rode where the exact spelling was
    # refused (comma/semicolon were split delimiters, so the
    # halves judged clean apart); compact every punctuation
    # separator spelling and judge again.
    from src.common.distill_value import secret_shaped
    # QP secret as a query value (x==73k-...) only decodes
    # judged as the value after the first =, not whole-URL.
    if secret_shaped(text) or any(
            secret_shaped(candidate)
            for part in "".join(
                " " if ch in "/?&#" else ch
                for ch in text).split()
            for candidate in (part, part.split("=", 1)[-1])):
        return None
    for part in "".join(
            " " if ch in "/?&#" else ch
            for ch in text).split():
        compact = "".join(
            ch for ch in part
            if ch not in " |./:\\·•・@#_+=~,;()[]{}<>\"'`")
        if _secret(part) or _secret(compact) \
                or secret_shaped(part):
            return None
    try:
        parsed = urllib.parse.urlparse(text)
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme not in HTTP_SCHEMES or not parsed.hostname:
        return None
    # Empty userinfo (https://@host) is still userinfo
    # (catalog-check-h); any @ in the netloc refuses.
    if "@" in parsed.netloc:
        return None
    # A fragment is never part of an API base (catalog-check-g),
    # not even an empty one (catalog-check-h: /v1# rode, the
    # empty fragment is falsy). Dot segments (raw, %-encoded,
    # encoded-separator, ;params or double-encoded) walk
    # requests out of the judged base path (catalog-check-h:
    # /%2e%2e%2fadmin, /..%2fadmin, /..;/admin and
    # /%252e%252e/admin rode past the single-decode check);
    # an empty path segment (//v1) is a second spelling of
    # the base. A bare % (/100%25) and ;params on a real
    # segment (/a;b) keep.
    if "#" in text or "//" in parsed.path:
        return None
    for segment in parsed.path.split("/"):
        decoded = segment
        for _ in range(3):
            nxt = urllib.parse.unquote(decoded)
            if nxt == decoded:
                break
            decoded = nxt
        head = decoded.split(";", 1)[0]
        if head in (".", "..", "‥", "…") \
                or len(head) > 2 and set(head) == {"."} \
                or "/" in decoded or "\\" in decoded:
            return None
    if port is not None and not 1 <= port <= 65535:
        return None
    # Host label shape (catalog-check-f): empty/hyphen-edge
    # labels, %-encoded hosts and numeric garbage
    # (999.999.999.999) rode as DNS names into routing.
    # Numeric judgement delegates discovery_value (sole
    # authority); localhost/IP/single-label LAN/trailing dot
    # stay legitimate, IPv6 literals skip label judgement.
    host = parsed.hostname
    # Zone id (catalog-check-h): [fe80::1%25eth0] names a
    # local interface, not a portable routing host; any %
    # in the host refuses (%-encoded DNS host already did).
    if "%" in host:
        return None
    if ":" in host:
        import ipaddress
        try:
            canonical_host = "[%s]" % ipaddress.ip_address(host)
        except ValueError:
            return None
    else:
        from src.common.discovery_value import numeric_host_ok
        if not numeric_host_ok(host):
            return None
        labels = host.rstrip(".").split(".")
        # Underscore / overlong labels (catalog-check-g) are
        # not DNS host labels and rode into routing.
        if len(host.rstrip(".")) > 253 or any(
                not label or len(label) > 63 or "_" in label
                or label.startswith("-")
                or label.endswith("-") for label in labels):
            return None
        # Non-canonical numeric host (catalog-check-i):
        # 0x7f.0.0.1 / 0177.0.0.1 / 2130706433 / 127.1 are
        # loopback to browsers beside 127.0.0.1; only the
        # canonical dotted quad (or a real DNS name) routes.
        import re as _re
        if all(_re.fullmatch(r"0[xX][0-9a-fA-F]+|[0-9]+", lab)
               for lab in labels) and not (
                len(labels) == 4 and all(
                    lab == "0" or not lab.startswith("0")
                    for lab in labels)
                and all(lab.isdigit() for lab in labels)):
            return None
        # Canonical host identity (catalog-check-h):
        # EXAMPLE.COM. / münchen.example are the same host
        # as example.com / xn--mnchen-3ya.example, not a
        # second routing profile beside it.
        from src.common.idna_host import to_ascii_hostname

        try:
            canonical_host = to_ascii_hostname(host)
        except ValueError:
            return None
    # Canonical scheme/port identity (catalog-check-h):
    # HTTPS://host:443 is https://host, not a second base.
    scheme = parsed.scheme.casefold()
    default_port = 443 if scheme == "https" else 80
    netloc = canonical_host
    if port is not None and port != default_port:
        netloc = f"{netloc}:{port}"
    # Canonical percent spelling (catalog-check-i):
    # /%76%31 is /v1, not a second base; unreserved bytes
    # decode, reserved hex uppercases.

    def _canon_pct(part: str) -> str:
        out = []
        i = 0
        while i < len(part):
            if part[i] == "%" and i + 2 < len(part) and all(
                    ch in "0123456789abcdefABCDEF"
                    for ch in part[i + 1:i + 3]):
                byte = int(part[i + 1:i + 3], 16)
                ch = chr(byte)
                out.append(ch if ch.isascii() and (
                    ch.isalnum() or ch in "-._~")
                    else "%" + part[i + 1:i + 3].upper())
                i += 3
            else:
                out.append(part[i])
                i += 1
        return "".join(out)
    query = f"?{_canon_pct(parsed.query)}" if parsed.query else ""
    params = f";{_canon_pct(parsed.params)}" \
        if parsed.params else ""
    return (f"{scheme}://{netloc}{_canon_pct(parsed.path)}"
            f"{params}{query}")


def flag_or_none(value: Any) -> Optional[bool]:
    """Write-surface flag: only real bool / int 0/1 judge.

    A written ``"false"`` must never enable a model or claim the
    default slot (bool() truth); garbage reads None so the caller
    rejects the write instead of guessing.
    """
    if value is True or (type(value) is int and value == 1):
        return True
    if value is False or (type(value) is int and value == 0):
        return False
    return None


def timeout_or_none(value: Any, low: float = 1.0,
                    high: float = 600.0) -> Optional[float]:
    """Write-surface timeout seconds: real finite number in range.

    ``True`` is not 1 second and ``"30"`` is not a number the store
    may silently coerce; garbage reads None (caller rejects).
    """
    if type(low) not in (int, float) or type(high) not in (int, float):
        return None
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    if type(low) is int and low.bit_length() > 63:
        return None
    if type(high) is int and high.bit_length() > 63:
        return None
    out = float(value)
    if out != out or out in (float("inf"), float("-inf")):
        return None
    lo, hi = float(low), float(high)
    # Garbage bounds never widen (catalog-check-f): an inf high
    # accepted a 1e308 timeout, a negative low a negative one.
    if lo != lo or hi != hi or lo > hi or lo < 0 or hi > 86_400:
        return None
    if not lo <= out <= hi:
        return None
    return out + 0.0  # -0.0 reads canonical 0.0


def squashed_key(text: str) -> str:
    """Known-key judgement spelling: shadow fold, alnum only.

    ``base_url`` / ``base-url`` / ``baseUrl`` / fullwidth
    spellings are one key (preset-check-e); judgement only,
    stored text is never rewritten by this fold.
    """
    from src.common.principal_names import shadow_fold_text
    return "".join(ch for ch in shadow_fold_text(text)
                   if ch.isascii() and ch.isalnum())


def decoded_squashed_key(text: str, leet=None) -> str:
    """Key identity after entity/percent/escape/QP decoding.

    Guard-check-d: ``&#97;`` / ``%61`` / ``=61`` beside the
    exact ``a`` (and ``api&#95;key`` beside ``api_key``)
    passed duplicate-key judgement in scan/strict/echo as
    a second identity. Decoding delegates to the protocol
    authority; QP is the one encoding it does not cover
    (same contract as shadow_known_key). Judgement only.
    """
    if type(text) is not str:
        return ""
    decoded = text
    if len(decoded) <= 4096:
        from src.common.protocol_value import decoded_identity_text
        decoded = decoded_identity_text(decoded)
        if "=" in decoded:
            import re
            decoded = re.sub(
                r"=([0-9a-fA-F]{2})",
                lambda m: chr(int(m.group(1), 16)), decoded)
    if type(leet) is not dict:
        return squashed_key(decoded)
    # Leet table applied on the shadow-folded spelling
    # before the alnum filter (ci-guard-value-cluster8):
    # ``@``/``$`` leet letters were stripped by squashing
    # before the caller's translate ever saw them, so
    # ``un@ssigned`` / ``@uthor`` / ``$ecret`` never read
    # their true word beside ``h31d``.  Fold first so
    # fullwidth ``＠``/``４`` spellings fold too, then
    # translate again for digits the fold produced.
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(decoded).translate(leet)
    return "".join(ch for ch in folded
                   if ch.isascii() and ch.isalnum()).translate(leet)


def shadow_known_key(key: Any, known) -> bool:
    """True for a non-exact spelling of a known key.

    Exact known keys and ordinary unknown keys keep; a shadow
    spelling beside the exact keys posed a second row the
    judged output silently dropped (catalog-check-h case
    only; preset-check-e fullwidth/separator/camel).
    Encoded spellings (``&#97;pi_key`` / ``%61pi_key`` /
    ``\\u0061pi_key`` / QP ``=61pi_key``) are the same shadow
    key (preset-check-f); decoding delegates to the protocol
    authority, QP is the one encoding it does not cover.
    """
    from src.common.policy_value import (
        exact_str_items, exact_str_member)
    if type(key) is not str or type(known) not in (
            tuple, list, set, frozenset, dict) \
            or exact_str_member(key, known):
        return False
    known_squashed = {squashed_key(name)
                      for name in exact_str_items(known)}
    candidates = [key]
    if len(key) <= 512:
        from src.common.protocol_value import decoded_identity_text
        decoded = decoded_identity_text(key)
        candidates.append(decoded)
        if "=" in decoded:
            import re
            candidates.append(re.sub(
                r"=([0-9a-fA-F]{2})",
                lambda m: chr(int(m.group(1), 16)), decoded))
    return any(
        squashed_key(candidate) in known_squashed
        for candidate in candidates if squashed_key(candidate))


def preset_row_or_none(item: Any) -> Optional[dict]:
    """Custom vendor preset row: judged shape or None (skip/reject).

    id/label must be bounded single-line labels and base_url a real
    http(s) URL without credentials; a stored ``javascript:`` row or
    list label must never ride into the preset payload or crash it.
    model/hint garbage reads empty, never repr.
    """
    if type(item) is not dict or len(item) > 32:
        return None
    # Shadow known keys (catalog-check-h case; preset-check-e
    # fullwidth/separator/camel + api_key in any spelling):
    # beside the exact keys they posed a second preset row
    # the judged output silently dropped; refuse the row.
    # A preset never carries an api_key, exact included.
    from src.common.tracing_value import sensitive_key
    for key in dict.keys(item):
        if type(key) is not str or len(key) > 64 \
                or key == "api_key" or sensitive_key(key) \
                or shadow_known_key(
                    key, ("id", "label", "base_url", "model",
                          "hint", "api_key")):
            return None
    pid = label_or_none(dict.get(item, "id"), 64)
    # Namespace identity (catalog-check-g): agent:alice /
    # human/alice / agent.alice posed as a preset id beside
    # the bare one; judgement delegates the principal
    # authority, model-shaped ids keep.
    if pid is not None:
        from src.common.principal_names import (
            reserved_principal_identity)
        if reserved_principal_identity(pid):
            return None
    label = label_or_none(dict.get(item, "label"), 128)
    base_url = base_url_or_none(dict.get(item, "base_url"))
    if pid is None or label is None or not base_url:
        return None
    return {
        "id": pid,
        "label": label,
        "base_url": base_url,
        "model": label_or_empty(dict.get(item, "model"), 128),
        "hint": label_or_empty(dict.get(item, "hint"), 512),
    }


def capability_map_or_none(value: Any) -> Optional[dict]:
    """Model capability map write shape: dict of label -> real flag.

    ``{"vision": "false"}`` must never read as vision-capable and a
    list of names is not a map; garbage rejects the write (None).
    None means unset ({}).
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 64:
        return None
    out: dict = {}
    seen: set = set()
    for key, flag in dict.items(value):
        # Registry parity (catalog-check-i): dotted
        # capabilities (system.status) the list face accepts
        # were refused by the map face.
        label = registry_label_or_none(key, 64)
        judged = flag_or_none(flag)
        if label is None or judged is None \
                or label.casefold() in seen:
            return None
        seen.add(label.casefold())
        out[label] = judged
    return out


def capability_map_or_empty(value: Any) -> dict:
    """Stored capability map read surface: garbage reads {}, flags
    only real True/1 (a stored ``"false"`` is not a capability)."""
    if type(value) is not dict:
        return {}
    out: dict = {}
    seen: set = set()
    # Garbage prefix must not hide real rows (catalog-check-h:
    # 64 namespace keys read {} with vision=True behind them);
    # scan bounded, collect the judged cap.
    for key, flag in islice(dict.items(value), 10_000):
        if len(out) >= 64:
            break
        label = registry_label_or_none(key, 64)
        if label is not None and label.casefold() not in seen:
            seen.add(label.casefold())
            out[label] = enabled_or_false(flag)
    return out


def context_length_or_none(value: Any) -> Optional[int]:
    """Context length: real positive int (True is not 1 token)."""
    return int_in_range_or_none(value, 1, 100_000_000)


def pricing_or_none(value: Any) -> Optional[dict]:
    """Model pricing map: finite non-negative numbers / currency label.

    A stored ``"free"`` string or negative price must never price a
    model; garbage reads None (unpriced, caller rejects writes).
    """
    if value is None:
        return None
    if type(value) is not dict or not value or len(value) > 32:
        return None
    out: dict = {}
    seen: set = set()
    for key, item in dict.items(value):
        label = label_or_none(key, 64)
        if label is None or label.casefold() in seen:
            return None
        seen.add(label.casefold())
        # Known pricing keys (catalog-check-h): a shadow
        # spelling (Input_Per_1M / input-per-1m / input per
        # 1m) or a text value ("free") under a known key
        # passed the write face yet never prices -- the
        # price authority reads exact keys and numbers only.
        # Key table delegates price_value; unknown text
        # fields (unit) keep.
        from src.common.price_value import PRICING_KEYS
        from src.common.tracing_value import sensitive_key
        # Shadow/sensitive keys (catalog-check-i):
        # inputPer1m / input.per.1m / currencyCode beside
        # the exact keys readers look for were silently
        # dropped second pricing rows; api_key/token fields
        # never belong in a pricing map (token_count keeps).
        squashed = squashed_key(label)
        if sensitive_key(label) or (
                label not in PRICING_KEYS
                and label.casefold() != "currency" and (
                    squashed == "currencycode" or squashed in {
                        squashed_key(name)
                        for name in PRICING_KEYS})):
            return None
        folded = label.casefold().replace("-", "_") \
            .replace(" ", "_")
        if folded in PRICING_KEYS and (
                label != folded or type(item) not in (int, float)):
            return None
        if label.casefold() == "currency":
            # Currency is the locale authority
            # (currency-check-c 2026-12-28): label/number
            # judgement rode USDD / "US D" / 123 as a
            # currency in stored pricing. Canonical code
            # or the whole pricing map is garbage (None).
            from src.common.locale_value import (
                currency_code_or_none)
            code = currency_code_or_none(item)
            if code is None:
                return None
            # Canonical key spelling too (catalog-check-h:
            # "Currency" stored beside the exact key readers
            # look for).
            out["currency"] = code
        elif type(item) in (int, float):
            if type(item) is int and item.bit_length() > 63:
                return None
            amount = float(item)
            if amount != amount or amount in (
                    float("inf"), float("-inf")) or amount < 0 \
                    or amount > 1e12:
                return None
            out[label] = amount + 0.0  # -0.0 reads canonical 0.0
        else:
            text = label_or_none(item, 16)
            if text is None:
                return None
            out[label] = text
    return out


def task_rules_or_none(value: Any) -> Optional[list]:
    """Binding task rules: list of {task_type, model_pk} labels.

    A bare string must never iterate per character into routing;
    garbage rejects the write (None). None means unset ([]).
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > 128:
        return None
    out: list = []
    seen: set = set()
    from src.common.tracing_value import sensitive_key
    for rule in value:
        if type(rule) is not dict:
            return None
        # Shadow/sensitive keys (catalog-check-i):
        # Task_Type/modelPk beside the exact keys posed a
        # second rule the judged output silently dropped;
        # credential fields never ride a routing rule.
        if any(type(key) is not str or len(key) > 64
               or sensitive_key(key)
               or shadow_known_key(
                   key, ("task_type", "model_pk"))
               for key in dict.keys(rule)):
            return None
        task_type = label_or_none(dict.get(rule, "task_type"), 64)
        model_pk = label_or_none(dict.get(rule, "model_pk"), 200)
        if task_type is None or model_pk is None \
                or task_type.casefold() in seen:
            return None
        seen.add(task_type.casefold())
        out.append({"task_type": task_type, "model_pk": model_pk})
    return out


def task_rules_or_empty(value: Any) -> list:
    """Stored task rules read surface: bad rows skipped, never crash."""
    if type(value) not in (list, tuple):
        return []
    out: list = []
    seen: set = set()
    # Garbage prefix must not hide real rules (catalog-check-h:
    # 128 bad rows read [] with a chat rule behind them);
    # scan bounded, collect the judged cap.
    for rule in islice(value, 10_000):
        if len(out) >= 128:
            break
        judged = task_rules_or_none([rule])
        if judged and judged[0]["task_type"].casefold() not in seen:
            seen.add(judged[0]["task_type"].casefold())
            out.extend(judged)
    return out
