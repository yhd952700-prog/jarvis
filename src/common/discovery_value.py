"""Discovery shape judgement sole authority (discovery-check b).

Discovery-check c: exact types only -- an evil str/list subclass
strip()/lower()/__contains__ hook must never impersonate a
protocol/local provider or ride a secret into an error echo.
Discovery-check d: raw length judged before any strip/NFC scan,
secret-shaped protocol/display/method/model text never rides the
catalog, and host classification understands alternate IP literal
spellings (decimal/octal/hex inet_aton forms, trailing-dot and
*.localhost names) so a private/metadata address cannot slip the
deterministic SSRF gate by respelling itself.
Discovery-check e: embedded-IPv4 IPv6 forms (NAT64, mapped,
compatible) classify by the embedded address, invisible shadow
spellings (Zl/Zp/CGJ, NFD/NBSP variants) fold or fail closed,
bare hex-letter host labels are names not inet_aton garbage, and
upstream error text drops invisible insertions so an echoed key
cannot be reassembled past redaction.
Discovery-check f: fullwidth spellings are the same identity
(NFKC), mixed-script homoglyph / invisible-filler spellings and
pure-punctuation labels fail closed, separator-split secrets
read secret, reserved principal spellings are not model ids,
and a shadow-spelled localhost host fails closed as private
instead of reading public (or borrowing loopback trust).
Discovery-check g: punctuation/entity/percent/combining-mark
split secrets delegate to the grant split-secret authority
plus decoded copies, edge/traversal/device model ids refuse,
garbage prefixes cannot hide later models/methods (bounded
scan, capped collection), and empty/percent-encoded host
labels fail closed as private instead of borrowing loopback.
Model discovery reads caller config and upstream payloads at the
exact point where a wrong reading sends a credential to a
userinfo/query base URL, smuggles CRLF into an Authorization
header, rides a container ``id`` into the model catalog as a repr,
or lets a bare ``families`` string substring-match vision on.
This module only judges shapes, fail-closed; base URL / API key /
model id / timeout judgement delegates to ``provider_value``,
context length to ``catalog_value``, provider-id canonicalization
stays in ``provider_normalization``, secret shape to
``session_value``, and SSRF judgement stays in ``net_guard`` --
none redone here.
"""
from __future__ import annotations

import ipaddress
import unicodedata
from typing import Any, Optional
from urllib.parse import unquote, urlparse

from src.common.provider_value import model_or_none
from src.common.session_value import secret_shaped_text

MAX_MODELS = 1000
MAX_DISPLAY_NAME = 256
MAX_METHODS = 64
MAX_METHOD_LEN = 128
MAX_UPSTREAM_TEXT = 4096
MAX_SCAN = 10000


def _unsafe(text: str, *, identity: bool = False) -> bool:
    # Cc/Cf/Cs/Cn plus Zl/Zp line/paragraph separators and CGJ
    # split one visual label into shadow spellings (e); ZWNJ/ZWJ
    # stay legal in names. Variation selectors are identity
    # shadow suffixes, but legal after a non-ASCII display base
    # (emoji presentation), so display text keeps those.
    for index, ch in enumerate(text):
        if ch in ("\u200c", "\u200d"):
            continue
        # Invisible fillers (braille blank, Hangul filler, object
        # replacement, Khmer inherent) are shadow suffixes (f).
        if ch in "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5":
            return True
        if unicodedata.category(ch).startswith("C") \
                or unicodedata.category(ch) in ("Zl", "Zp") \
                or ch == "\u034f":
            return True
        if "\ufe00" <= ch <= "\ufe0f" \
                or "\U000e0100" <= ch <= "\U000e01ef":
            if identity or index == 0 or text[index - 1].isascii():
                return True
    return False


def _canonical(text: str) -> str:
    """NFKC + Zs-space folding: NFD/NBSP/fullwidth spellings are
    the same identity as their canonical form, never a shadow
    beside it (e/f)."""
    return "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", text))


def _shadow_spelling(text: str) -> bool:
    """Mixed-script homoglyph spelling (f): judgement delegates
    to the one shadow-fold authority; a pure non-Latin name is
    a real name, not a shadow of an ASCII one."""
    if not any(ch.isascii() and ch.isalpha() for ch in text):
        return False
    from src.common.principal_names import shadow_fold_text

    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    return shadow_fold_text(text) != demarked


def _no_substance(text: str) -> bool:
    """Pure punctuation is no label (f); symbol labels keep."""
    return text != "*" and not any(
        ch.isalnum() or unicodedata.category(ch).startswith("S")
        for ch in text)


def _secret_shaped(text: str) -> bool:
    """Exact plus split secret shape (f/g): removing separators
    must not reassemble a credential past judgement, while
    ordinary dotted/slashed names keep reading clean.  Any
    punctuation (s,k- / ghp, / sk;), combining-mark, entity or
    percent split is the same secret: split judgement delegates
    to the grant authority, decoded copies judge too (g)."""
    if secret_shaped_text(text):
        return True
    compact = "".join(
        ch for ch in text if ch not in " |._:/\\")
    dashed = "".join(
        "-" if ch in " |._:/\\" else ch for ch in text)
    if compact != text and (
            secret_shaped_text(compact)
            or secret_shaped_text(dashed)):
        return True
    # NFKC may compose a combining-mark split into one letter
    # (s + acute -> \u015b), hiding the mark from the gate
    # below; the demarked spelling judges exact first (g).
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M"))
    if demarked != text and secret_shaped_text(demarked):
        return True
    suspicious = any(
        unicodedata.category(ch).startswith("M")
        or (unicodedata.category(ch).startswith("P")
            and ch not in "-._/:")
        or ch in "%&\\" for ch in text)
    if not suspicious:
        return False
    from src.common.grant_value import _split_secret

    if _split_secret(text):
        return True
    if demarked != text and _split_secret(demarked):
        return True
    if any(ch in text for ch in "%&\\"):
        import html as _html

        decoded = text
        for _ in range(3):
            nxt = _html.unescape(unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt
            if secret_shaped_text(decoded) \
                    or _split_secret(decoded):
                return True
    return False


def _edge_punctuation(text: str) -> bool:
    """Identity segments start/end alphanumeric (g): .alice /
    -alice / (alice) / a..b pose beside the bare identity."""
    if ".." in text:
        return True
    return any(
        not segment or not segment[0].isalnum()
        or not segment[-1].isalnum()
        for segment in text.split("/"))


def protocol_or_empty(value: Any) -> str:
    """Real single-line protocol label, lowercased; garbage reads
    empty (unsupported), never a repr in the error message."""
    if type(value) is not str or len(value) > 256:
        return ""
    text = _canonical(value).strip().lower()
    if not text or len(text) > 64 or _unsafe(text, identity=True) \
            or any(ch.isspace() for ch in text) \
            or _no_substance(text) or _shadow_spelling(text) \
            or _edge_punctuation(text) or _secret_shaped(text):
        return ""
    return text


def display_name_or_none(value: Any) -> Optional[str]:
    """Upstream display name: real bounded single-line text only;
    containers/control/secret-shaped read None (caller falls back
    to model id). Raw length first: a megabyte of padding was
    NFC-normalized and strip-scanned before the cap applied (d)."""
    if type(value) is not str or len(value) > MAX_DISPLAY_NAME + 1024:
        return None
    text = _canonical(value).strip()
    if not text or len(text) > MAX_DISPLAY_NAME or _unsafe(text) \
            or _no_substance(text) or _shadow_spelling(text) \
            or _secret_shaped(text):
        return None
    # A name of pure combining marks is an invisible identity.
    if all(unicodedata.category(ch) in ("Mn", "Me")
           for ch in text if not ch.isspace()):
        return None
    return text


def model_id_or_none(value: Any) -> Optional[str]:
    """Upstream model id: provider_value shape plus secret shape;
    an upstream echoing the credential as a model id must not ride
    the catalog/UI as a selectable model (d)."""
    text = model_or_none(value)
    if text is None:
        return None
    text = unicodedata.normalize("NFKC", text)
    if _unsafe(text, identity=True) \
            or any(unicodedata.category(ch) == "Zs" for ch in text) \
            or _no_substance(text) or _shadow_spelling(text) \
            or _edge_punctuation(text) or _secret_shaped(text):
        return None
    # Traversal/entity/device/ADS shapes delegate to the catalog
    # label authority (g): alice//bob, c:/alice, conin$,
    # alice:ads.txt and &#97;lice are not model ids, while
    # org/model:free and qwen2.5:3b keep.
    from src.common.catalog_value import _label_shape_refused

    if _label_shape_refused(text):
        return None
    # Reserved principal spellings are not model ids (f).
    from src.common.principal_names import shadow_fold_text

    squashed = "".join(shadow_fold_text(text).split())
    if squashed in ("global_legacy", "__unassigned__") \
            or squashed.startswith(("role:", "principal:", "human:")):
        return None
    return text


def string_set_or_empty(value: Any) -> set:
    """Method/family set: only a real list/tuple of strings counts.
    A bare string is NOT a set (``"clip" in "eclipse"`` must never
    turn vision on); entries are stripped, bounded, and
    secret/unsafe entries dropped, capped."""
    if type(value) not in (list, tuple):
        return set()
    out = set()
    # Garbage prefix must not hide later entries (g): scan
    # bounded, collect capped.
    for item in value[:MAX_SCAN]:
        if len(out) >= MAX_METHODS:
            break
        if type(item) is not str or len(item) > MAX_METHOD_LEN + 64:
            continue
        text = _canonical(item).strip()
        if text and len(text) <= MAX_METHOD_LEN \
                and not _unsafe(text, identity=True) \
                and not _no_substance(text) \
                and not _shadow_spelling(text) \
                and not _edge_punctuation(text) \
                and not _secret_shaped(text):
            out.add(text)
    return out


def status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int in range only (True/"200" are not)."""
    if type(value) is not int or not 100 <= value <= 599:
        return None
    return value


def upstream_text_or_empty(value: Any) -> str:
    """Upstream error text: real string only, never container repr
    (which can carry a token field back into the UI). Invisible
    insertions drop here (e): a key echoed with a zero-width or
    Zl/Zp character inside was reassembled into plain text by the
    caller's whitespace join, past exact-match redaction."""
    if type(value) is not str:
        return ""
    return "".join(
        ch for ch in value[:MAX_UPSTREAM_TEXT]
        if ch in ("\n", "\t", "\r")
        or not (ch in "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5"
                or unicodedata.category(ch).startswith("C")
                or unicodedata.category(ch) in ("Zl", "Zp")
                or ch == "\u034f"
                or "\ufe00" <= ch <= "\ufe0f"
                or "\U000e0100" <= ch <= "\U000e01ef"))


def _aton_part(text: str) -> Optional[int]:
    """One inet_aton numeric part: hex 0x, octal leading 0, decimal."""
    if not text or len(text) > 32:
        return None
    try:
        if text[:2].lower() == "0x":
            if len(text) == 2 or any(
                    ch not in "0123456789abcdefABCDEF" for ch in text[2:]):
                return None
            return int(text, 16)
        if any(ch not in "0123456789" for ch in text):
            return None
        if len(text) > 1 and text[0] == "0":
            if any(ch not in "01234567" for ch in text):
                return None
            return int(text, 8)
        return int(text, 10)
    except ValueError:
        return None


def _numeric_attempt(part: str) -> bool:
    """A host part a resolver could read as an inet_aton number:
    all decimal digits, or a 0x-prefixed hex attempt. Bare
    hex-letter words are names, never numbers (e)."""
    return bool(part) and (
        all(ch in "0123456789" for ch in part)
        or part[:2].lower() == "0x")


def _aton_address(host: str) -> Optional[ipaddress.IPv4Address]:
    """inet_aton spelling (1-4 numeric parts) as an IPv4 address.

    Resolvers accept 2130706433 / 0x7f000001 / 0177.0.0.1 / 127.1 /
    192.168.1 for loopback/private targets; classifying only the
    canonical dotted quad let those spellings carry a credential
    past the private-literal gate (d). Numeric-looking garbage
    (999.1.1.1) returns the unspecified address so callers fail
    closed instead of treating it as a public name.
    """
    parts = host.split(".")
    if not parts or any(not part for part in parts):
        return None
    if not all(_numeric_attempt(part) for part in parts):
        # Bare hex-letter labels (cafe, deadbeef) are DNS names,
        # not inet_aton numbers -- resolvers never read them as
        # addresses, so they are not numeric garbage either (e).
        return None
    if len(parts) > 4:
        return ipaddress.IPv4Address(0)
    values = [_aton_part(part) for part in parts]
    if any(value is None for value in values):
        # Numeric-attempt spelling but unparseable: fail closed.
        return ipaddress.IPv4Address(0)
    if any(value > 255 for value in values[:-1]):
        return ipaddress.IPv4Address(0)
    last_cap = 256 ** (5 - len(values))
    if values[-1] >= last_cap:
        return ipaddress.IPv4Address(0)
    number = values[-1]
    for index, value in enumerate(values[:-1]):
        number += value << (8 * (3 - index))
    return ipaddress.IPv4Address(number)


def numeric_host_ok(host: Any) -> bool:
    """Numeric-looking host spellings must be a real inet_aton
    address (caldav-check-b): 999.999.999.999 / 1.2.3.4.5 /
    4294967296 passed other callers as DNS names. Non-numeric
    names read True here (name judgement stays with the caller);
    the unspecified address is legitimate only spelled as zero.
    """
    if type(host) is not str or not host or len(host) > 253:
        return False
    # Fullwidth digits are the same numeric spelling host_class
    # folds (f): ９９９... must not read as a DNS name here while
    # classifying as numeric garbage there.
    host = unicodedata.normalize("NFKC", host)
    parts = host.rstrip(".").split(".")
    if any(not part for part in parts):
        # Empty label beside numeric parts is numeric garbage,
        # not a DNS name (g): 1..2.3.
        return not any(_numeric_attempt(part) for part in parts)
    if not all(_numeric_attempt(part) for part in parts):
        return True
    addr = _aton_address(host.rstrip("."))
    if addr is None:
        return False
    if int(addr) == 0:
        values = [_aton_part(part) for part in parts]
        return all(value == 0 for value in values)
    return True


def host_class_or_none(base_url: Any) -> Optional[str]:
    """Classify a base URL host: "loopback" | "private" | "public".

    Loopback is the owner's explicit local endpoint (any spelling:
    127.1, 2130706433, localhost., sub.localhost); private covers
    RFC1918/link-local/metadata/reserved/multicast/unspecified and
    every non-global literal. Names that are not literals read
    "public" here -- DNS resolution stays net_guard's judgement.
    Garbage reads None (fail closed at the caller).
    """
    if type(base_url) is not str or len(base_url) > 2048:
        return None
    try:
        host = urlparse(base_url).hostname or ""
    except ValueError:
        return None
    if "%" in host:
        # Percent-encoded host labels borrow loopback trust
        # (%6cocalhost / %31%32%37.0.0.1 read loopback, g):
        # fail closed as private, never loopback/public.
        return "private"
    host = unicodedata.normalize("NFKC", unquote(host)).lower()
    host = host.replace("\u3002", ".").replace("\uff61", ".")
    if host.endswith("..") or host.startswith(".") \
            or ".." in host:
        # Empty labels (localhost.. / .localhost /
        # sub..localhost) are not the owner's loopback (g).
        return "private"
    host = host.rstrip(".")
    if not host:
        return None
    if host == "localhost" or host.endswith(".localhost"):
        return "loopback"
    # Shadow-spelled localhost (homoglyph / zero-width / filler)
    # fails closed as private (f): never public, and never
    # borrowing the owner's loopback trust either.
    from src.common.principal_names import shadow_fold_text

    squashed = "".join(shadow_fold_text(host).split())
    if squashed == "localhost" or squashed.endswith(".localhost"):
        return "private"
    addr = None
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        addr = _aton_address(host)
    if addr is None:
        return "public"
    if isinstance(addr, ipaddress.IPv6Address):
        # Embedded-IPv4 forms classify by the embedded address
        # (e): NAT64 64:ff9b::/96 read "public" even embedding
        # the metadata address, and ::127.0.0.1 / mapped loopback
        # never read as the owner's loopback.
        # egress-check-c: sole embedded judgement in admin_value,
        # shared with net_guard so both faces classify alike.
        from src.common.admin_value import embedded_ipv4_or_none

        embedded = embedded_ipv4_or_none(addr)
        if embedded is not None:
            addr = embedded
    if addr.is_loopback:
        return "loopback"
    if not addr.is_global:
        return "private"
    return "public"
