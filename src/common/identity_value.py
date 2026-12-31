"""Identity body judgement (identity-check 2026-12-26).

Single authority for the identity *body* fields -- permission
strings and collections, scope names, metadata shape and the
human display name. Principal naming itself stays with
``principal_names``; this module never re-judges who someone is,
only what an identity record may carry.

Defects this closes: a bare-string ``permissions="readwrite"``
landed verbatim, so ``check_permission`` answered by substring
(``"rea"`` held) and ``grant_permission`` crashed on
``str.add``; seed/backup rows turned the same string into
one-character permissions via ``set(...)``; garbage scope
landed and later crashed ``scope.value`` / ``scope_order[...]``
on read faces (gateway identity view included); non-dict
metadata crashed ``AgentIdentity.namespace``; display names
landed unbounded with newlines. Write faces refuse (None),
legacy read faces keep valid entries only -- never str()-ified,
never character-split.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES
from .enum_value import canonical_enum_folded_or_none

import ipaddress
import math
import unicodedata
from urllib.parse import urlparse
from typing import Any, Dict, Optional, Set

from src.common.profile_value import judge_single_line
from src.common.principal_names import RESERVED_PRINCIPAL_IDENTITIES \
    as _RESERVED_IDENTITIES  # sole authority (ci-guard-value-cluster31)
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES

#: Permission strings in the wild are ``<action>:<domain>`` well
#: under this; the bound only refuses abuse/garbage.
MAX_PERMISSION_CHARS = 128
#: A real identity holds a handful of permissions; a collection
#: past this is a caller bug, refused whole on write faces.
MAX_PERMISSIONS = 256
MAX_METADATA_KEYS = 64
MAX_METADATA_KEY_CHARS = 128
#: Same cap as the Bot profile name field (profile_value).
MAX_DISPLAY_NAME_CHARS = 64
_BAD = object()

_SCOPE_NAMES = frozenset(f"L{i}" for i in range(8))


def _mixed_homoglyph(text: str) -> bool:
    """Latin mixed with Cyrillic/Greek is a shadow identity."""
    has_latin = any(c.isascii() and c.isalpha() for c in text)
    has_lookalike = any(0x0370 <= ord(c) <= 0x04FF for c in text)
    return has_latin and has_lookalike


def _fold_shadow(text: str) -> Optional[str]:
    """NFKC one-identity spelling; mixed homoglyph refuses.

    Fullwidth ``ａlice``/``read：all`` beside the exact spelling
    was a second identity/permission that grant/revoke/match
    faces disagreed on (identity-check-e). Café/CJK/pure
    non-Latin text is preserved."""
    if _mixed_homoglyph(text):
        return None
    folded = unicodedata.normalize("NFKC", text)
    if _mixed_homoglyph(folded):
        return None
    return folded


def _enclosing_mark(text: str) -> bool:
    # Enclosing/combining-symbol marks are invisible shadow
    # padding on a visible identity (principal-check-j shape);
    # they rode identity/display/permission/fingerprint (f).
    return any(unicodedata.category(ch) == "Me"
               or "\u20d0" <= ch <= "\u20f0" for ch in text)


def _secret_shaped(text: str) -> bool:
    # Delegate to the distill/redaction authority, no second
    # copy: quoted-printable / entity / percent / split secret
    # spellings are the same secret (identity-check-i;
    # =73k-... rode display/metadata/issuer beside the exact
    # spelling session judgement already refused).
    # Bare email is an identity, not a credential
    # (actor-check-f配套; principal keep list, mascot
    # parity); labelled email still judges below.
    from src.common.approval_value import _bare_email
    if _bare_email(text):
        return False
    from src.common.distill_value import secret_shaped
    if secret_shaped(text):
        return True
    # Synonym/leet secret labels (magic_link/invite_code/
    # reset_code/verification_code) rode identity/display/
    # permission/metadata beside the exact spelling compliance
    # already refused (j); delegate that authority.
    from src.common.compliance_value import _contains_secret_joined
    if _contains_secret_joined(text):
        return True
    # Hyphen/spaced label spellings (magic-link / magic link
    # <value>) judge via the privacy plaintext-field
    # authority, as on the principal/actor faces (j).
    from src.common.privacy_value import _is_plaintext_field
    words = [word.strip(":=,;[]()<>\"'`") for word in text.split()]
    for i in range(len(words) - 1):
        # A labelled value carries a digit; topic prose
        # (bank account explained) is not a credential
        # (actor-check-f配套).
        if len(words[i + 1]) < 4 or not any(
                ch.isdigit() for ch in words[i + 1]) and not (
                i + 2 < len(words)
                and any(ch.isdigit() for ch in words[i + 2])):
            continue
        joined = words[i].replace("-", "_")
        if ("_" in joined and _is_plaintext_field(joined)) \
                or (i + 2 < len(words) and len(words[i + 2]) >= 4
                    and _is_plaintext_field(
                        words[i] + "_" + words[i + 1])):
            return True
    return False


def _filler_glyph(text: str) -> bool:
    # Invisible fillers with visible categories (Khmer inherent
    # vowels included) are shadow padding; delegate the set to
    # the principal authority, no second copy (i).
    from src.common.principal_names import _INVISIBLE_FILLERS
    return any(ch in _INVISIBLE_FILLERS for ch in text)


def _identity_shape_bad(text: str, namespace: bool = True) -> bool:
    """Entity/injection/unicode-dot-hyphen/QP second identity.

    ``alice&ampbob`` / ``alice;bob`` / ``alice\u3002bob`` /
    ``alice=20bob`` posed beside ``alice`` on identity faces
    while principal faces already refused them (i;
    principal-check-n shape).  Entity/encoded judgement
    delegates to the principal authority; AT&T, café,
    alice.bob, alice-bob and email spellings keep."""
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import (
        _HOMOGLYPHS, identity_shape_refused, overlay_mark_refused,
        reserved_principal_identity)
    # Variant punctuation (alice•bob/agent∶alice), overlay
    # marks (a̶lice), synonym namespaces (subject:/login:/
    # chief:/human•) and whole-text wraps ([alice]/«alice»)
    # posed beside the bare name while principal/actor faces
    # already refused them (j).
    if identity_shape_refused(text) \
            or _encoded_variant_refused(text) \
            or overlay_mark_refused(text) \
            or (namespace is not False and reserved_principal_identity(text)) \
            or (len(text) > 2 and text[0] + text[-1]
                in ("[]", "«»")) \
            or text[:1] in "•·・" or text[-1:] in "•·・":
        return True
    if any(ch in text for ch in ";|,?#") \
            or any(ch in text for ch in
                   "\u3002\u2010\u2011\u2013\u2014"):
        return True
    # Quoted-printable spelling decodes beside the bare name;
    # a bare a=b prose spelling keeps (no hex pair).
    import re
    if re.search(r"=[0-9a-fA-F]{2}", text):
        return True
    # Small-caps/regional/Cherokee/Lisu lookalike inside an
    # ASCII name is a second identity (principal-check-n
    # table, delegated); pure-script names keep.
    if any(ch in _HOMOGLYPHS for ch in text) and any(
            ch.isascii() and ch.isalpha() for ch in text):
        return True
    return _filler_glyph(text)


def _display_shape_bad(text: str) -> bool:
    # Display names keep ordinary punctuation (Doe, Jane);
    # entity/QP/lookalike shadow spellings still refuse (i).
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import (
        _HOMOGLYPHS, identity_shape_refused, overlay_mark_refused)
    import re
    return identity_shape_refused(text) \
        or _encoded_variant_refused(text) \
        or overlay_mark_refused(text) \
        or (len(text) > 2 and text[0] + text[-1]
            in ("[]", "«»")) \
        or text[:1] in "•·・" or text[-1:] in "•·・" \
        or bool(re.search(r"=[0-9a-fA-F]{2}", text)) \
        or (any(ch in _HOMOGLYPHS for ch in text) and any(
            ch.isascii() and ch.isalpha() for ch in text))


def _reserved_identity(text: str) -> bool:
    # Reserved placeholders / role-principal prefixes posed as
    # identities beside the reserved ones (f; principal-check-j
    # shape). ``null corp`` is a real name and stays.
    squashed = "".join(text.casefold().split())
    if text.casefold() in _RESERVED_IDENTITIES \
            or squashed.startswith(
                RESERVED_IDENTITY_PREFIXES):
        return True
    # Leet reserved placeholders (nu11/gl0bal_legacy) rode
    # display/identity/account-row faces beside the bare
    # reserved word while token/auth faces already refused
    # them (vault-security cluster4/5); judgement delegates
    # to the catalog leet authority, no second table.
    # ``null corp`` / ``a1ice`` keep.
    from src.common.catalog_value import _leet_reserved_refused
    return _leet_reserved_refused(text)


def _judged_folded(value: Any, max_chars: int) -> Optional[str]:
    judged = judge_single_line(value, max_chars)
    if judged is None:
        return None
    if judged == "":
        return ""
    folded = _fold_shadow(judged)
    if folded is None or _enclosing_mark(folded) \
            or _filler_glyph(folded) or _secret_shaped(folded):
        return None
    return folded


def _leet_permission_refused(text: str) -> bool:
    # Leet reserved placeholder as a permission name beside
    # the bare reserved word permission already refused;
    # namespace scopes (account:read) keep (ci49).
    from src.common.catalog_value import _leet_reserved_refused
    return _leet_reserved_refused(text)


def permission_or_none(value: Any) -> Optional[str]:
    """One permission string, trimmed, or None when invalid.

    The exact ``"*"`` token is the legacy root permission carried
    by account seeds and backup bundles; it is a stored literal,
    never expanded into a wildcard by ``check_permission``. The
    generic single-line judge refuses punctuation-only text, so
    without this carve-out root registration failed and was
    misreported as "account already exists" (ci32-backup).
    Shadow spellings (fullwidth etc.) stay refused.
    """
    if type(value) is str and value.strip() == "*":
        return "*"
    judged = judge_single_line(value, MAX_PERMISSION_CHARS)
    # Shadow spellings refuse, never fold into a real grant:
    # fullwidth/homoglyph ``read:all`` was a second permission
    # grant/revoke/check disagreed on, and folding it would
    # widen a shadow spelling into capability (e).
    if not judged or " " in judged \
            or _fold_shadow(judged) != judged \
            or _enclosing_mark(judged) or _permission_secret(judged) \
            or _identity_shape_bad(judged, namespace=False) \
            or judged.casefold() in _RESERVED_IDENTITIES \
            or _leet_permission_refused(judged):
        return None
    return judged


def _permission_secret(text: str) -> bool:
    # ci49: a permission token (``account:read``) is internal
    # vocabulary, not a credential or a shadow identity; the
    # labelled/namespace judgement refused every account scope
    # and member creation failed as ACCOUNT_EXISTS.  Only an
    # actual credential value refuses on this face.
    from src.common.distill_value import secret_shaped
    from src.common.grant_value import _split_secret
    from src.common.redaction import contains_secret
    return contains_secret(text) or _split_secret(text) \
        or secret_shaped(text)


def permissions_or_none(value: Any) -> Optional[Set[str]]:
    """Strict write-face permission collection, or None.

    ``None`` means no permissions. A bare string/bytes/dict is
    NOT a collection -- ``"readwrite"`` used to land verbatim
    (substring checks) or character-split via ``set(...)``.
    Any invalid entry refuses the whole write, retryable.
    """
    if value is None:
        return set()
    items = _exact_items(value)
    if items is None:
        return None
    if len(items) > MAX_PERMISSIONS:
        return None
    out: Set[str] = set()
    for item in items:
        judged = permission_or_none(item)
        if judged is None:
            return None
        out.add(judged)
    return out


def permissions_or_empty(value: Any) -> Set[str]:
    """Legacy read face: valid entries only, fail-closed.

    A bare string reads empty (never its characters, never a
    guessed single grant); non-string entries are dropped, not
    str()-ified into repr permissions.
    """
    items = _exact_items(value)
    if items is None:
        return set()
    # Garbage/duplicate prefix must not hide true grants past
    # the output cap (i): wide bounded scan, collect judged
    # entries only to the cap.
    out: Set[str] = set()
    for item in items[:MAX_IDENTITY_SCAN]:
        judged = permission_or_none(item)
        if judged is not None:
            out.add(judged)
            if len(out) >= MAX_PERMISSIONS:
                break
    return out


def scope_name_or_none(value: Any) -> Optional[str]:
    """Canonical ``L0``..``L7`` scope name, or None when invalid.

    Accepts the enum (its ``value``), and case/whitespace
    spellings of the name. Anything else -- ``"L9"``, ``3``,
    ``True`` -- is invalid, never defaulted to a wider scope.
    """
    judged = canonical_enum_folded_or_none(
        value, _SCOPE_NAMES, upper=True)
    if judged is not None or type(value) is not str \
            or len(value) > 64:
        return judged
    # Encoded scope spelling is the same scope, never a
    # phantom beside it (i): L&#49; / %4c1 / =4c1 read L1,
    # decoding delegated to the protocol authority plus
    # bounded quoted-printable; garbage still reads None.
    from src.common.protocol_value import decoded_identity_text
    # Wrapped/variant-tail spelling ([L1]/«L1»/L1。) is the
    # same scope, never a phantom beside it (j).
    unwrapped = value.strip()
    if len(unwrapped) > 2 and unwrapped[0] + unwrapped[-1] \
            in ("[]", "«»"):
        unwrapped = unwrapped[1:-1].strip()
    unwrapped = unwrapped.rstrip("。•·・")
    judged = canonical_enum_folded_or_none(
        unwrapped, _SCOPE_NAMES, upper=True)
    if judged is not None:
        return judged
    decoded = decoded_identity_text(unwrapped)
    if "=" in decoded:
        import quopri
        decoded = quopri.decodestring(
            decoded.encode("utf-8", "ignore")).decode(
                "utf-8", "ignore")
    return canonical_enum_folded_or_none(
        decoded, _SCOPE_NAMES, upper=True)


def metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Identity metadata mapping, or None when the shape is bad.

    ``None`` means empty. Keys are bounded single-line text in
    one NFKC identity (shadow duplicate keys refuse, never two
    spellings of one key); values are bounded JSON-ish facts
    (exact containers, depth/node/string caps, finite numbers,
    -0.0 normalised) -- a 100k-item nested list used to land
    verbatim and bloat every later read (identity-check-e).
    A non-dict used to land and crash ``namespace`` on read.
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_METADATA_KEYS:
        return None
    budget = [512]

    def clean(node: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            return _BAD
        if node is None or type(node) is bool:
            return node
        if type(node) is int:
            return node if node.bit_length() <= 63 else _BAD
        if type(node) is float:
            return node + 0.0 if math.isfinite(node) else _BAD
        if type(node) is str:
            # Secret-shaped / bidi-format values rode identity
            # metadata verbatim into every read face (f).
            from src.common.redaction import pii_violations
            if len(node) > 4096 or _secret_shaped(node) \
                    or pii_violations(node) \
                    or _filler_glyph(node) or any(
                    unicodedata.category(ch) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES
                    or (unicodedata.category(ch) == "Cc"
                        and ch not in "\n\t")
                    for ch in node):
                return _BAD
            return node
        if type(node) in (list, tuple):
            if len(node) > 128:
                return _BAD
            out = []
            for item in list(node):
                cleaned = clean(item, depth + 1)
                if cleaned is _BAD:
                    return _BAD
                out.append(cleaned)
            return out
        if type(node) is dict:
            if len(node) > MAX_METADATA_KEYS:
                return _BAD
            out = {}
            seen_keys = set()
            for key in list(dict.keys(node)):
                judged_key = _judged_folded(key, MAX_METADATA_KEY_CHARS)
                # Encoded/case shadow keys are a second spelling
                # of one field (i): n&#97;me beside name, Name
                # beside name, lone encoded key likewise.
                if not judged_key or _identity_shape_bad(judged_key) \
                        or judged_key.casefold() in seen_keys \
                        or _reserved_identity(judged_key):
                    return _BAD
                seen_keys.add(judged_key.casefold())
                cleaned = clean(dict.__getitem__(node, key), depth + 1)
                if cleaned is _BAD:
                    return _BAD
                out[judged_key] = cleaned
            return out
        return _BAD

    result = clean(value, 0)
    return result if type(result) is dict else None


def display_name_or_none(value: Any) -> Optional[str]:
    """Human display name: trimmed single line, "" unset, None bad."""
    judged = _judged_folded(value, MAX_DISPLAY_NAME_CHARS)
    if judged and (_reserved_identity(judged)
                   or _display_shape_bad(judged)):
        return None
    return judged


#: Resolution/mapping faces (identity-check-b): ids, names,
#: owners and refs are bounded single-line text. A container /
#: bool / int used to str()-ify into an identity ("['x']",
#: "True", "123") and match a real record by repr.
MAX_IDENTITY_TEXT_CHARS = 256
MAX_IDENTITY_ROWS = 10000
#: Garbage/duplicate prefix rows must not hide true records
#: past the output cap; the scan itself stays bounded (i).
MAX_IDENTITY_SCAN = 100000


def identity_text_or_empty(value: Any) -> str:
    """Valid identity text trimmed, garbage reads "" (no match)."""
    judged = _judged_folded(value, MAX_IDENTITY_TEXT_CHARS)
    if judged is None or _reserved_identity(judged) \
            or _identity_shape_bad(judged):
        return ""
    return judged


def identity_rows_or_empty(value: Any) -> list:
    """Record collection, or [] for bare string/dict/garbage.

    A bare string used to iterate character rows and a dict its
    keys; neither is a record collection.
    """
    items = _exact_items(value)
    if items is None:
        return []
    # Wide bounded scan collecting record-shaped rows only:
    # 10001 garbage rows hid the true record past the raw cap
    # (i).  Dict/str rows are the record shapes callers judge.
    out = []
    for item in items[:MAX_IDENTITY_SCAN]:
        if type(item) is dict or type(item) is str:
            out.append(item)
            if len(out) >= MAX_IDENTITY_ROWS:
                break
    return out


def principals_or_empty(value: Any) -> list:
    """Visible-principal list: valid text only, deduped in order.

    A bare string used to character-split into one-letter
    principals ("alice" -> a/l/i/c/e).
    """
    items = _exact_items(value)
    if items is None:
        return []
    out: list = []
    seen = set()
    for item in items[:MAX_IDENTITY_SCAN]:
        judged = identity_text_or_empty(item)
        if judged and judged not in seen:
            seen.add(judged)
            out.append(judged)
            if len(out) >= MAX_IDENTITY_ROWS:
                break
    return out


def account_row_text_or_default(value: Any, default: str = "") -> str:
    """Stored account-row text: bounded single line (64).

    Garbage/container reads the default instead of riding a
    repr (secret included) into the row / canonical tag.
    """
    judged = _judged_folded(value, 64)
    if judged and (_reserved_identity(judged)
                   or _identity_shape_bad(judged)):
        return default
    return judged if judged else default


def _exact_items(value: Any) -> Optional[list]:
    """List/tuple/set contents via unbound access, else None.

    Evil subclass __iter__/__len__ hooks never run; a bare
    string/dict/generator is not a record collection
    (identity-check-d)."""
    if type(value) is list:
        return list(value)
    if type(value) is tuple:
        return list(value)
    if type(value) is list:
        return list(list.__getitem__(value, slice(None)))
    if type(value) is tuple:
        return list(tuple.__getitem__(value, slice(None)))
    if isinstance(value, (set, frozenset)):
        return list(set.__iter__(value)) if isinstance(value, set) \
            else list(frozenset.__iter__(value))
    return None


def plain_identity_mapping(value: Any,
                           max_keys: int = 256) -> Optional[Dict[str, Any]]:
    """Exact dict with exact str keys (<=256), else None.

    Posture faces used isinstance(dict) + .get, so an evil dict
    subclass hook crashed the face and threw its secret
    (identity-check-d)."""
    if type(value) is not dict or len(value) > max_keys:
        return None
    out: Dict[str, Any] = {}
    folded_keys = set()
    for key in list(dict.keys(value)):
        # Shadow duplicate keys (fullwidth beside exact) and
        # unbounded keys rode posture faces as two spellings of
        # one field (f).
        if type(key) is not str or len(key) > 256 \
                or _enclosing_mark(key) or _filler_glyph(key) \
                or _identity_shape_bad(key):
            return None
        folded = unicodedata.normalize("NFKC", key).casefold()
        if folded in folded_keys:
            return None
        folded_keys.add(folded)
        out[key] = dict.__getitem__(value, key)
    return out


#: Session/login epochs past 2100 are garbage, not freshness.
MAX_IDENTITY_EPOCH = 4102444800.0


def identity_epoch_or_none(value: Any) -> Optional[float]:
    """Finite exact-number epoch in [0, 2100], else None.

    bool/NaN/inf/container timestamps used to count as login
    events or never-expiring sessions (identity-check-d)."""
    if type(value) not in (int, float):
        return None
    try:
        epoch = float(value)  # huge int crashed float() (f)
    except OverflowError:
        return None
    if not math.isfinite(epoch) or not 0.0 <= epoch <= MAX_IDENTITY_EPOCH:
        return None
    return epoch + 0.0


def identity_timeout_or_default(value: Any, default: float,
                                low: float, high: float) -> float:
    """Exact finite timeout inside [low, high], else the default.

    inf/NaN session timeouts meant sessions never expired."""
    if type(value) not in (int, float):
        return default
    try:
        timeout = float(value)  # huge int crashed float() (f)
    except OverflowError:
        return default

    def _finite_bound(bound: Any) -> bool:
        return (type(bound) is float and math.isfinite(bound)) \
            or (type(bound) is int and bound.bit_length() <= 1023)
    if not _finite_bound(low) or not _finite_bound(high) \
            or not math.isfinite(timeout) \
            or not low <= timeout <= high:
        return default
    return timeout + 0.0


def backfill_step_changed(step: Any) -> int:
    """Changed count of one backfill step, garbage reads 0.

    int(step["updated"]) on a garbage count crashed the whole
    startup backfill run (identity-check-d)."""
    mapping = plain_identity_mapping(step)
    if mapping is None:
        return 0
    updated = mapping.get("updated")
    if type(updated) is int and 0 <= updated <= 10_000_000:
        return updated
    filled = _exact_items(mapping.get("filled"))
    return len(filled) if filled is not None else 0


def fingerprint_or_none(value: Any) -> Optional[str]:
    """Public-key fingerprint text, else None.

    A container/int fingerprint used to str()-ify into the
    ledger; private-key material is refused in any case."""
    judged = _judged_folded(value, 512)
    if not judged or len(judged) < 32:
        return None
    # Joiner/separator-split PRIVATE KEY rode past the exact
    # scan (f); compact alnum spelling is the same material.
    compact = "".join(ch for ch in judged.upper() if ch.isalnum())
    if "PRIVATEKEY" in compact:
        return None
    return judged


def issuer_or_none(value: Any) -> Optional[str]:
    """OIDC issuer: bounded https URL, public host, no userinfo.

    https://user:pass@host and newline-bearing issuers used to
    enable SSO (identity-check-d); private/loopback hosts,
    homoglyph hosts and query strings rode beside it (e) --
    an issuer is a public identifier, never an internal
    endpoint or a second spelling of a real host."""
    judged = _judged_folded(value, 256)
    if not judged or any(ch.isspace() for ch in judged) \
            or "\\" in judged or "%2e" in judged.casefold():
        return None
    try:
        parsed = urlparse(judged)
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    if parsed.username or parsed.password or parsed.fragment \
            or parsed.query or "%" in parsed.netloc:
        return None
    if port is not None and not 1 <= port <= 65535:
        return None
    # lower, not casefold: casefold maps ß->ss and ς->σ onto
    # other domains before UTS46 ever sees them (ci35).
    host = parsed.hostname.rstrip(".").lower()
    if not host or _mixed_homoglyph(host):
        return None
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if not address.is_global:
            return None
        canonical_host = f"[{address.compressed}]" \
            if address.version == 6 else address.compressed
    else:
        # inet_aton numeric spellings (0x7f000001, 2130706433,
        # 0177.0.0.1) are loopback in a second spelling and
        # rode as public hosts (f); a real hostname label is
        # never all-numeric/hex in every part.
        labels = host.split(".")
        if all(label and all(ch in "0123456789abcdefx"
                             for ch in label)
               and any(ch.isdigit() for ch in label)
               for label in labels):
            return None
        try:
            # ci35: IDN normalisation sole authority (UTS46);
            # stdlib IDNA2003 mapped fass/ß and sigma spellings
            # onto other domains (idna authority pin).
            from src.common.idna_host import to_ascii_hostname

            canonical_host = to_ascii_hostname(host)
        except (UnicodeError, ValueError):
            return None
        if len(canonical_host) > 253 or any(
                not 1 <= len(label) <= 63
                or label.startswith("-") or label.endswith("-")
                or not all(ch.isascii()
                           and (ch.isalnum() or ch == "-")
                           for ch in label)
                for label in canonical_host.split(".")):
            return None
    # One identity: case/trailing-dot/default-port spellings
    # fold to the canonical issuer (f).
    authority = canonical_host
    if port is not None and port != 443:
        authority = f"{canonical_host}:{port}"
    return f"https://{authority}{parsed.path}"
