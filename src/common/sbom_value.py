"""SBOM / supply-chain shape judging sole authority (sbom-check 20261227).

Garbage components, empty license shapes, container names and
unparseable report rows used to read as a passing release gate, and
container values rode into findings verbatim.  Everything here is
exact-type, bounded, and fail-closed: what cannot be judged does not
pass, and judged text never carries container reprs.
"""
from __future__ import annotations

from src.common.policy_value import SEVERITY_WORDS as _SEVERITY_WORDS
from src.common.policy_value import FORMAT_SEPARATOR_CATEGORIES

import re
import unicodedata
from functools import lru_cache
from typing import Any

from .notice_value import known_exception
from .principal_names import shadow_fold_text as _fold_shadow
from .session_value import secret_shaped_text
from .policy_value import UNSAFE_TEXT_CATEGORIES as _UNSAFE_CATEGORIES
from src.common.policy_value import PARENTHESIS_PAIR

MAX_COMPONENTS = 100_000
MAX_RESULTS = 100_000
MAX_LICENSES = 1_000
MAX_TEXT = 512
MAX_LOCKFILE_CHARS = 1_000_000
_NO_LICENSE = {"noassertion", "none", "false", "unknown",
               "unlicensed", "unknownlicense", "na", "proprietary",
               "nolicense", "notspecified", "notdeclared", "-"}
_SEVERITIES = tuple(reversed(_SEVERITY_WORDS)) + ("unknown",)
_NAME = r"[A-Za-z0-9]|[A-Za-z0-9][A-Za-z0-9._-]*[A-Za-z0-9]"
_PINNED = re.compile(
    rf"^({_NAME})(?:\[({_NAME}(?:\s*,\s*(?:{_NAME}))*)\])?"
    r"==([^\s;\\]+)")
# PEP 440 release shape: a URL/path/garbage version is not a pin,
# however good its hash looks (supply-check-b).
_VERSION = re.compile(
    r"^(?:\d+!)?\d+(?:\.\d+)*"
    r"(?:[-._]?(?:a|b|c|rc|alpha|beta|pre|preview|post|dev)"
    r"[-._]?\d*)?(?:-\d+)?"
    r"(?:\+[A-Za-z0-9]+(?:[-._][A-Za-z0-9]+)*)?$")
_HASH = re.compile(r"--hash=sha256:([0-9a-fA-F]{64})(?![0-9A-Za-z])")
# Component versions also arrive as semver / git SHA / distro shapes;
# a URL or free-text "version" is unjudged inventory (supply-check-e).
_COMPONENT_VERSION = re.compile(
    r"^(?:[0-9a-f]{7,40}"
    r"|v?\d+(?:\.\d+)*"
    # Suffix groups start at every -/+ and only dots continue a
    # group: the old inner [.-] let a hyphen be read as group
    # start or inner separator, so "1-a-a-...-a!" partitioned
    # exponentially and hung the gate (other-b20). Same
    # language, one parse.
    r"(?:[-+][0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*)*"
    r"|\d+:\d+(?:\.\d+)*(?:[-+][0-9A-Za-z.-]+)?)$")
_ECOSYSTEM = re.compile(
    r"^[A-Za-z][A-Za-z0-9]*(?:[ .:_/-][A-Za-z0-9]+)*$")
# CycloneDX component identity vocabularies: a present-but-garbage
# type/scope/purl/hash/supplier used to ride a passing SBOM
# unseen (sbom-check-c).  Absent fields stay absent.
_COMPONENT_TYPES = {
    "application", "framework", "library", "container",
    "operating-system", "device", "firmware", "file",
    "archive", "machine-learning-model", "data",
    "cryptographic-asset", "platform", "device-driver"}
_COMPONENT_SCOPES = {"required", "optional", "excluded"}
_HASH_LENGTHS = {"MD5": 32, "SHA-1": 40, "SHA-256": 64,
                 "SHA-384": 96, "SHA-512": 128, "SHA3-256": 64,
                 "SHA3-384": 96, "SHA3-512": 128,
                 "BLAKE2b-256": 64, "BLAKE2b-384": 96,
                 "BLAKE2b-512": 128, "BLAKE3": 64}
_PURL = re.compile(r"^pkg:[a-z][a-z0-9.+-]*/\S+@[^\s@]+$")
_VULN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")
_SEVERITY_TYPES = {"CVSS_V2", "CVSS_V3", "CVSS_V4"}
# Shadow judgement fold is the one authority in principal_names
# (principal-check-h deleted the sbom-check-d table copy).


def _identity(text: str) -> str:
    return re.sub(r"[-_.\s]+", "-", _fold_shadow(text))


def _view(data: Any) -> dict | None:
    """Exact-str-key view; evil keys / canonical duplicates -> None.

    Iterating items never hashes a stored key, so an evil str
    subclass key cannot run its hash/eq hooks against a judged
    lookup (sbom-check-d); a fullwidth shadow of a judged key is
    the same key, never a second reading beside it.
    """
    if type(data) is not dict:
        return None
    view: dict = {}
    seen: set[str] = set()
    for key, value in dict.items(data):
        if type(key) is not str or len(key) > MAX_TEXT:
            return None
        canonical = _fold_shadow(key).strip()
        if canonical in seen:
            return None
        seen.add(canonical)
        view[key] = value
    return view


def _version_ok(version: str) -> bool:
    return bool(_VERSION.fullmatch(version)
                or _COMPONENT_VERSION.fullmatch(version))


_MARKER_VARS = {"python_version", "python_full_version",
                "sys_platform", "platform_system", "platform_machine",
                "platform_python_implementation",
                "implementation_name", "implementation_version",
                "os_name", "extra"}
_MARKER_OPS = {"==", "!=", "<", "<=", ">", ">=", "~=", "==="}
_TOKEN = re.compile(r"'[^']*'|\"[^\"]*\"|\S+")


_SLUG_NAME = re.compile(
    r"^@?[a-z][a-z0-9]*(?:[/._-][a-z][a-z0-9]*)+$")
_SECRET_LABEL_SEGMENTS = {
    "password", "passwd", "secret", "token", "apikey", "api",
    "key", "credential", "credentials", "private", "auth",
    "bearer", "session", "cookie", "sk"}


def _slug_name(text: str) -> bool:
    """Word-segment component slug (ci46-frontend).

    Registered ported-module names such as
    ``paperclip/email-rules-judgement`` read as a labelled secret
    to the generic secret judgement (``email``/``name`` segment +
    value segments), so the committed SBOM failed its own
    ``malformed SBOM component`` gate on Windows while matching a
    fresh generation byte for byte.  A pure lowercase word slug
    (short alphabetic segments, no secret-label segment, bounded
    length) carries no credential entropy; anything with a long
    random-looking segment or a secret label keeps the full
    secret judgement below.
    """
    if len(text) > 80 or not _SLUG_NAME.fullmatch(text):
        return False
    segments = re.split(r"[/._-]", text.lstrip("@"))
    return all(len(seg) <= 16 for seg in segments) and not (
        set(segments) & _SECRET_LABEL_SEGMENTS)


def _text(value: Any) -> str | None:
    # Raw length first: a megabyte of padding must not be stripped
    # (scanned) before the bound applies (sbom-check-b).
    if type(value) is not str or len(value) > MAX_TEXT + 1024:
        return None
    return _text_cached(value)


@lru_cache(maxsize=8192)
def _text_cached(value: str) -> str | None:
    # Bounded memo: a 100k-component SBOM repeats names, versions
    # and license ids; re-judging each copy is the slow path.
    # NFC + Zs fold: NFD/NBSP spellings are the same identity, not
    # a shadow component beside the judged one (supply-check-e).
    text = unicodedata.normalize("NFC", value)
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text).strip()
    if not text or len(text) > MAX_TEXT:
        return None
    for ch in text:
        code = ord(ch)
        if unicodedata.category(ch) in _UNSAFE_CATEGORIES \
                or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            # CGJ / variation selectors / noncharacters ride
            # invisibly in names and ids.
            return None
    if not any(unicodedata.category(ch)[0] in "LNS"
               for ch in text):
        # Pure marks/punctuation ("!!!") have no visible identity.
        return None
    # ci55: a secret-label first segment with a value segment
    # ("password/hunter2value") is a labelled secret, not a slug;
    # generic secret judgement no longer catches the slash form.
    _segs = re.split(r"[/._-]", text.lstrip("@").lower())
    if len(_segs) > 1 and _segs[0] in {
            "password", "passwd", "secret", "credential",
            "credentials", "private", "bearer", "session",
            "cookie", "sk", "apikey"}:
        return None
    if _slug_name(text):
        return text
    if secret_shaped_text(text):
        return None
    # A space- or combining-mark-split secret ("sk- <token>",
    # "sk-<mark><token>") reassembles in every downstream join;
    # judge the compact spelling too.  Legitimate accented text
    # keeps its marks; only this check folds them (sbom-check-d).
    compact = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not ch.isspace()
        and not unicodedata.category(ch).startswith("M")
        and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES
        and ch != "\u034f")
    if compact != text and secret_shaped_text(compact):
        return None
    return text


def judged_sbom_text(value: Any) -> str | None:
    """Exact bounded non-secret SBOM text (generate_sbom reuses)."""
    return _text(value)


def _descriptive_ok(value: Any) -> bool:
    """Present descriptive text must not ride a secret/invisible.

    Descriptions, copyrights, property values and reference URLs
    are longer than identity text (real property values reach
    ~800 chars), so they judge secret/invisible shape at a
    descriptive bound instead of the identity cap (sbom-check-d).
    """
    if type(value) is not str or len(value) > 4096:
        return False
    text = unicodedata.normalize("NFC", value).strip()
    if not text:
        return True
    for ch in text:
        code = ord(ch)
        if unicodedata.category(ch) in _UNSAFE_CATEGORIES \
                or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return False
    if secret_shaped_text(text):
        return False
    compact = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not ch.isspace()
        and not unicodedata.category(ch).startswith("M")
        and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES
        and ch != "\u034f")
    return compact == text or not secret_shaped_text(compact)


def _no_license(text: str) -> bool:
    # "Unknown license" / "N/A" / "no license" are the same empty
    # claim as NOASSERTION, spelled out (supply-check-b).
    norm = re.sub(r"[^a-z0-9-]", "", text.lower())
    return norm in _NO_LICENSE \
        or norm.startswith("licenseref-") \
        or "proprietary" in norm \
        or "allrightsreserved" in norm


def _expression_ok(expr: str) -> bool:
    """SPDX expression syntax: ids joined by AND/OR/WITH, balanced.

    "MIT OR" and "((MIT" name no complete license grant.
    """
    # Shadow spellings judge as their true grant: fullwidth
    # "ＭＩＴ" is MIT, not an unjudged license (sbom-check-d).
    tokens = []
    for tok in re.findall(r"\(|\)|[^\s()]+", expr):
        folded = _fold_shadow(tok)
        if folded in ("and", "or", "with"):
            tokens.append(folded.upper())
        elif tok in PARENTHESIS_PAIR or re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9.+-]*", tok):
            tokens.append(tok)
        elif re.fullmatch(r"[a-z0-9][a-z0-9.+-]*", folded):
            tokens.append(folded)
        else:
            tokens.append(tok)
    if not tokens or len(tokens) > 64:
        return False
    depth = 0
    expect_operand = True
    after_with = False
    for tok in tokens:
        if tok == "(":
            if not expect_operand:
                return False
            depth += 1
        elif tok == ")":
            if expect_operand or depth == 0:
                return False
            depth -= 1
            expect_operand = False
        elif tok in ("AND", "OR", "WITH"):
            if expect_operand:
                return False
            expect_operand = True
            after_with = tok == "WITH"
        else:
            # WITH binds a known exception only: an invented
            # exception name is no judged grant (sbom-check-c,
            # sole list in notice_value).
            if not expect_operand \
                    or not re.fullmatch(
                        r"[A-Za-z0-9][A-Za-z0-9.+-]*", tok) \
                    or _no_license(tok) \
                    or (after_with and not known_exception(tok)):
                return False
            expect_operand = False
            after_with = False
    return depth == 0 and not expect_operand


def _license_ok(licenses: Any) -> bool:
    if type(licenses) is not list or not licenses \
            or len(licenses) > MAX_LICENSES:
        return False
    for entry in licenses:
        view = _view(entry)
        if view is None:
            continue
        expr = _text(view.get("expression"))
        if expr and _expression_ok(expr):
            return True
        lic = _view(view.get("license"))
        if lic is not None:
            for key in ("id", "name"):
                val = _text(lic.get(key))
                if val and not _no_license(val) \
                        and not _no_license(_fold_shadow(val)):
                    return True
    return False


def _component_identity_ok(comp: dict) -> bool:
    """Present identity fields must judge; absent stays absent."""
    for key, vocab in (("type", _COMPONENT_TYPES),
                       ("scope", _COMPONENT_SCOPES)):
        if key in comp and comp[key] is not None:
            val = _text(comp.get(key))
            # Shadow spelling reads its true vocabulary value.
            if val is None or _fold_shadow(val) not in vocab:
                return False
    if "purl" in comp and comp["purl"] is not None:
        purl = _text(comp.get("purl"))
        if purl is None or not _PURL.fullmatch(_fold_shadow(purl)):
            return False
    if "bom-ref" in comp and comp["bom-ref"] is not None:
        if _text(comp.get("bom-ref")) is None:
            return False
    if "hashes" in comp and comp["hashes"] is not None:
        hashes = comp["hashes"]
        if type(hashes) is not list or not hashes \
                or len(hashes) > 64:
            return False
        for entry in hashes:
            view = _view(entry)
            if view is None:
                return False
            alg_text = _text(view.get("alg"))
            alg = next((known for known in _HASH_LENGTHS
                        if alg_text is not None
                        and _fold_shadow(alg_text)
                        == _fold_shadow(known)), None)
            content = _text(view.get("content"))
            if alg is None or content is None \
                    or len(content) != _HASH_LENGTHS[alg] \
                    or not re.fullmatch(r"[0-9a-fA-F]+", content):
                return False
    for key in ("supplier", "author", "publisher"):
        if key in comp and comp[key] is not None:
            party = comp[key]
            if type(party) is str and key != "supplier":
                if _text(party) is None:
                    return False
            elif type(party) is dict:
                party = _view(party)
                if party is None:
                    return False
                names = [party.get(k) for k in
                         ("name", "organization", "contact")
                         if party.get(k) is not None]
                if not names or any(type(n) is not str
                                    or _text(n) is None
                                    for n in names):
                    return False
            else:
                return False
    # Present descriptive fields judge too: a secret in group /
    # description / copyright / references / properties rode a
    # passing SBOM unseen (sbom-check-d).  Absent stays absent.
    for key in ("group", "description", "copyright"):
        if key in comp and comp[key] is not None:
            if not _descriptive_ok(comp[key]):
                return False
    if "externalReferences" in comp \
            and comp["externalReferences"] is not None:
        refs = comp["externalReferences"]
        if type(refs) is not list or len(refs) > 64:
            return False
        for entry in refs:
            view = _view(entry)
            if view is None or _text(view.get("type")) is None \
                    or not _descriptive_ok(view.get("url")):
                return False
            if view.get("comment") is not None \
                    and not _descriptive_ok(view.get("comment")):
                return False
    if "properties" in comp and comp["properties"] is not None:
        props = comp["properties"]
        if type(props) is not list or len(props) > 256:
            return False
        for entry in props:
            view = _view(entry)
            if view is None or _text(view.get("name")) is None \
                    or not _descriptive_ok(view.get("value")):
                return False
    return True


def judged_sbom(sbom: Any) -> dict[str, Any]:
    # Exact type before equality: an evil str subclass must not run
    # its __eq__ hook against the format marker (sbom-check-b).
    sbom = _view(sbom)
    if sbom is None \
            or type(sbom.get("bomFormat")) is not str \
            or sbom["bomFormat"] != "CycloneDX" \
            or ("specVersion" in sbom
                and not (type(sbom.get("specVersion")) is str
                         and re.fullmatch(
                             r"1\.\d", sbom["specVersion"]))) \
            or type(sbom.get("components")) is not list \
            or not sbom["components"] \
            or len(sbom["components"]) > MAX_COMPONENTS:
        return {"ok": False, "reason": "unparseable_sbom",
                "components": 0, "missing_license": [],
                "duplicates": []}
    missing: list[str] = []
    duplicates: list[str] = []
    seen: set[str] = set()
    dup_seen: set[str] = set()
    ref_seen: set[str] = set()
    for raw_comp in sbom["components"]:
        comp = _view(raw_comp)
        if comp is None:
            missing.append("unknown")
            continue
        name = _text(comp.get("name"))
        version = _text(comp.get("version"))
        # A nameless/versionless component is unjudged inventory,
        # not a passing one; "unknown"/"latest" spell the same
        # absence.  Duplicate names hide drift.
        if name is None or version is None \
                or _fold_shadow(name) in _NO_LICENSE \
                or (_fold_shadow(version)
                    in _NO_LICENSE | {"latest", "*"}) \
                or not _version_ok(version) \
                or "://" in name or name.startswith(("/", ".")) \
                or ".." in name.split("/") \
                or not _component_identity_ok(comp):
            missing.append(name or "unknown")
            continue
        ref = _text(comp.get("bom-ref"))
        if ref is not None:
            ref_id = _identity(ref)
            if ref_id in ref_seen and name not in dup_seen:
                dup_seen.add(name)
                duplicates.append(name)
            ref_seen.add(ref_id)
        norm = _identity(name)
        if norm in seen and norm not in dup_seen:
            dup_seen.add(norm)
            duplicates.append(name)
        seen.add(norm)
        if not _license_ok(comp.get("licenses")):
            missing.append(name)
    return {"ok": not missing and not duplicates,
            "components": len(sbom["components"]),
            "missing_license": missing, "duplicates": duplicates}


def _marker_ok(tokens: list[str]) -> bool:
    """Environment marker grammar, not just known words.

    "and and and python_version == '3'" and chained comparisons
    name no real environment; parse or/and/not/comparison with
    exactly one operator per comparison (supply-check-e).
    """
    if not tokens or len(tokens) > 64:
        return False
    pos = 0

    def peek() -> str | None:
        return tokens[pos] if pos < len(tokens) else None

    def parse_expr() -> bool:
        nonlocal pos
        if not parse_and():
            return False
        while peek() == "or":
            pos += 1
            if not parse_and():
                return False
        return True

    def parse_and() -> bool:
        nonlocal pos
        if not parse_not():
            return False
        while peek() == "and":
            pos += 1
            if not parse_not():
                return False
        return True

    def parse_not() -> bool:
        nonlocal pos
        if peek() == "not":
            pos += 1
        return parse_atom()

    def parse_atom() -> bool:
        nonlocal pos
        if peek() == "(":
            pos += 1
            if not parse_expr() or peek() != ")":
                return False
            pos += 1
            return True
        return parse_comparison()

    def operand() -> bool:
        nonlocal pos
        tok = peek()
        if tok in _MARKER_VARS:
            pos += 1
            return True
        if tok is not None and len(tok) >= 2 \
                and tok[0] in "'\"" and tok[-1] == tok[0] \
                and _text(tok[1:-1]) is not None:
            pos += 1
            return True
        return False

    def parse_comparison() -> bool:
        nonlocal pos
        if not operand():
            return False
        tok = peek()
        if tok in _MARKER_OPS or tok == "in":
            pos += 1
        elif tok == "not" and pos + 1 < len(tokens) \
                and tokens[pos + 1] == "in":
            pos += 2
        else:
            return False
        return operand()

    return parse_expr() and pos == len(tokens)


def _remainder_ok(remainder: str) -> bool:
    """After the pin only --hash tokens and one marker may ride.

    Trailing garbage/URLs after a pin used to pass unseen.
    """
    tokens = _TOKEN.findall(remainder)
    marker: list[str] = []
    in_marker = False
    for tok in tokens:
        if tok.startswith("--hash="):
            if ";" in tok and not in_marker:
                in_marker = True
                rest = tok.split(";", 1)[1]
                if rest:
                    marker.append(rest)
            continue
        if tok == ";" or tok.startswith(";"):
            if in_marker:
                return False
            in_marker = True
            if len(tok) > 1:
                marker.append(tok[1:])
            continue
        if in_marker:
            # Marker pieces may be glued: sys_platform=='win32'.
            pieces = re.findall(
                r"'[^']*'|\"[^\"]*\"|===|==|!=|<=|>=|~=|<|>|"
                r"\(|\)|[A-Za-z_][A-Za-z0-9_]*", tok)
            if not pieces or "".join(pieces) != tok:
                return False
            marker.extend(pieces)
            continue
        return False
    return not in_marker or _marker_ok(marker)


def judged_lockfile(text: Any) -> dict[str, Any]:
    fail = {"pinned": 0, "unpinned": [], "missing_hash": [],
            "unsafe_options": [], "duplicates": [],
            "ok": False, "reason": "unparseable_lockfile"}
    if type(text) is not str or not text.strip() \
            or len(text) > MAX_LOCKFILE_CHARS:
        return fail
    # Join continuation lines so a hashed pin's --hash lines belong
    # to the pin (requirements hashed format).  Parts list, joined
    # once: repeated concatenation of a growing line is quadratic
    # (4000 hash continuations took ~1.9s, sbom-check-b).
    logical: list[str] = []
    parts: list[str] = []
    for raw in text.splitlines():
        stripped = raw.rstrip()
        if not parts and stripped.strip().startswith("#"):
            # A comment's trailing backslash must not swallow the
            # next requirement line past the gate (supply-check-b).
            logical.append(stripped.strip())
            continue
        if parts:
            parts.append(stripped.strip())
        else:
            parts.append(stripped)
        if parts[-1].endswith("\\"):
            parts[-1] = parts[-1][:-1]
        else:
            logical.append(" ".join(parts))
            parts = []
    if parts:
        logical.append(" ".join(parts))
    pinned = 0
    unpinned: list[str] = []
    missing_hash: list[str] = []
    unsafe_options: list[str] = []
    duplicates: list[str] = []
    seen: set[str] = set()
    dup_seen: set[str] = set()
    for raw in logical:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-"):
            # Option lines change where code comes from (index URL,
            # find-links, editable VCS, included files): never skip
            # them silently past the release gate.  Only the option
            # name is reported, never its value.
            opt = re.split(r"[=\s]", line, maxsplit=1)[0]
            unsafe_options.append(opt[:MAX_TEXT] if _text(opt)
                                  else "option")
            continue
        # A hash inside a trailing comment is not a hash option.
        code = re.split(r"\s#", line, maxsplit=1)[0]
        # Inline options after the pin change where code comes from
        # exactly like option lines; only --hash may ride a pin.
        # Report the option name only, never its value.
        for token in code.split()[1:]:
            if token.startswith("-") \
                    and not token.startswith("--hash="):
                opt = re.split(r"[=\s]", token, maxsplit=1)[0]
                unsafe_options.append(
                    opt if _text(opt) else "option")
        match = _PINNED.match(code)
        version = match.group(3) if match else None
        extras = match.group(2) if match else None
        extras_norm = [re.sub(r"[-_.]+", "-", e.strip()).lower()
                       for e in extras.split(",")] \
            if extras else []
        if match and _VERSION.fullmatch(version) \
                and _text(match.group(1)) is not None \
                and len(extras_norm) == len(set(extras_norm)) \
                and _remainder_ok(code[match.end():]):
            pinned += 1
            name = match.group(1)
            norm = re.sub(r"[-_.]+", "-", name).lower()
            if norm in seen and norm not in dup_seen:
                dup_seen.add(norm)
                duplicates.append(name)
            seen.add(norm)
            hashes = _HASH.findall(code)
            # A malformed --hash token (trailing garbage, wrong
            # length/algorithm) is not a hash.
            if not hashes or code.count("--hash=") != len(hashes):
                missing_hash.append(name)
        else:
            name = re.split(r"[<>=!~\[\s;]", code, maxsplit=1)[0]
            unpinned.append(
                name if name and _text(name) else "unknown")
    return {"pinned": pinned, "unpinned": unpinned,
            "missing_hash": missing_hash,
            "unsafe_options": unsafe_options,
            "duplicates": duplicates,
            "ok": pinned > 0 and not unpinned and not missing_hash
            and not unsafe_options and not duplicates}


def _severity(value: Any) -> str:
    text = _text(value)
    if text is None:
        return "unknown"
    lowered = _fold_shadow(text)
    if lowered in _SEVERITIES:
        return lowered
    if lowered == "moderate":
        return "medium"
    return "unknown"


def judged_vuln_report(report: Any, *, source: Any) -> dict[str, Any]:
    counts = {s: 0 for s in _SEVERITIES}
    fail = {"gate": "fail", "reason": "unparseable_report",
            "counts": counts, "total": 0, "findings": []}
    report = _view(report)
    if type(source) is not str or source != "osv" \
            or report is None \
            or type(report.get("results")) is not list \
            or len(report["results"]) > MAX_RESULTS:
        return fail
    findings: dict[tuple[str, str], dict[str, Any]] = {}
    scanned = 0
    vuln_seen = 0
    for raw_result in report["results"]:
        result = _view(raw_result)
        if result is None \
                or type(result.get("packages")) is not list:
            return fail
        for raw_pkg in result["packages"]:
            # Nested breadth is bounded too: 200k empty packages
            # must not scan unbounded past the results cap.
            scanned += 1
            if scanned > MAX_RESULTS:
                return fail
            pkg = _view(raw_pkg)
            if pkg is None \
                    or type(pkg.get("vulnerabilities")) is not list \
                    or len(pkg["vulnerabilities"]) > MAX_RESULTS:
                return fail
            package = _view(pkg.get("package"))
            name = _text(package.get("name")) \
                if package is not None else None
            pkg_version = _text(package.get("version")) \
                if package is not None else None
            ecosystem = _text(package.get("ecosystem")) \
                if package is not None else None
            if package is None or name is None \
                    or ("version" in package
                        and package["version"] is not None
                        and (pkg_version is None
                             or not _version_ok(pkg_version))) \
                    or ("ecosystem" in package
                        and package["ecosystem"] is not None
                        and (ecosystem is None
                             or not _ECOSYSTEM.fullmatch(
                                 _fold_shadow(ecosystem)))):
                return fail
            for raw_vuln in pkg["vulnerabilities"]:
                vuln = _view(raw_vuln)
                fixed = _text(vuln.get("fixed")) \
                    if vuln is not None else None
                vuln_id = _text(vuln.get("id")) \
                    if vuln is not None else None
                aliases = vuln.get("aliases") \
                    if vuln is not None else None
                if vuln is None \
                        or vuln_id is None \
                        or not _VULN_ID.fullmatch(
                            _fold_shadow(vuln_id)) \
                        or (aliases is not None and (
                            type(aliases) is not list
                            or len(aliases) > 64
                            or any(_text(a) is None
                                   or not _VULN_ID.fullmatch(
                                       _fold_shadow(
                                           _text(a) or ""))
                                   for a in aliases))) \
                        or ("fixed" in vuln
                            and vuln["fixed"] is not None
                            and (fixed is None
                                 or not _version_ok(fixed))):
                    return fail
                # Judge the maximum stated severity: a low label
                # must not mask a critical database_specific/CVSS,
                # and present-but-unjudged severity evidence (a
                # string/garbage score, a garbage label) is unknown,
                # never silently dropped (supply-check-b).
                rank = {"unknown": -1, "low": 0, "medium": 1,
                        "high": 2, "critical": 3}
                candidates: list[str] = []
                unjudged = False

                def by_score(score: Any, *,
                             allow_str: bool = False) -> None:
                    nonlocal unjudged
                    if allow_str is True and type(score) is str \
                            and re.fullmatch(
                                r"\d{1,2}(?:\.\d{1,2})?", score):
                        score = float(score)
                    if type(score) in (int, float) \
                            and type(score) is not bool \
                            and score == score \
                            and 0 <= score <= 10:
                        candidates.append(
                            "critical" if score >= 9 else
                            "high" if score >= 7 else
                            "medium" if score >= 4 else "low")
                    else:
                        unjudged = True

                stated = vuln.get("severity")
                if type(stated) is list:
                    # Real OSV shape: [{type: CVSS_V3, score: "9.8"}]
                    if not stated or len(stated) > 16:
                        unjudged = True
                    for raw_entry in stated[:16]:
                        entry = _view(raw_entry)
                        # A garbage severity type cannot mint a
                        # judged low score (sbom-check-c); a
                        # shadow spelling reads its true type.
                        if entry is not None \
                                and type(entry.get("type")) is str \
                                and _fold_shadow(
                                    entry["type"]).upper() \
                                in _SEVERITY_TYPES \
                                and "score" in entry:
                            by_score(entry.get("score"),
                                     allow_str=True)
                        else:
                            unjudged = True
                elif stated is not None:
                    judged = _severity(stated)
                    candidates.append(judged)
                    unjudged = unjudged or judged == "unknown"
                db = vuln.get("database_specific")
                if db is not None and type(db) is not dict:
                    unjudged = True
                elif type(db) is dict:
                    db = _view(db)
                    if db is None:
                        unjudged = True
                        db = {}
                    if db.get("severity") is not None:
                        judged = _severity(db.get("severity"))
                        candidates.append(judged)
                        unjudged = unjudged or judged == "unknown"
                    if db.get("cvss_score") is not None:
                        by_score(db.get("cvss_score"))
                severity = max(candidates, key=rank.__getitem__) \
                    if candidates else "unknown"
                if unjudged and rank[severity] < rank["critical"]:
                    severity = "unknown"
                # The same advisory repeated for one package is
                # one finding; keep the worst stated severity so
                # a low repeat cannot mask a critical one.
                vuln_seen += 1
                if vuln_seen > MAX_RESULTS:
                    return fail
                # Shadow spellings are the same package/advisory:
                # one finding, worst severity kept.
                key = (_identity(name), _identity(vuln_id))
                prior = findings.get(key)
                if prior is None:
                    findings[key] = {
                        "id": vuln_id,
                        "package": name,
                        "severity": severity,
                        "fixed": fixed,
                    }
                elif rank[severity] > rank[prior["severity"]]:
                    prior["severity"] = severity
                    prior["fixed"] = fixed or prior["fixed"]
                elif prior["fixed"] is None:
                    prior["fixed"] = fixed
    for finding in findings.values():
        counts[finding["severity"]] += 1
    # Unknown severity is unjudged, not safe: fail-closed.
    gate = "fail" if counts["critical"] or counts["high"] \
        or counts["unknown"] else "pass"
    return {"gate": gate, "counts": counts, "total": len(findings),
            "findings": list(findings.values())}


def judged_trivy_report(report: Any) -> dict[str, Any]:
    """Admit a Trivy JSON report to the same fail-closed gate as
    OSV (queue 96 Trivy audit, 20261229).

    Trivy separates targets from scanners (vuln/secret/misconfig/
    license/SBOM); Jarvis previously judged only OSV-shaped vuln
    reports, so a Trivy run could not gate a release at all.
    Judged here, sole authority: bounded exact-type rows, worst
    severity kept on duplicate advisory+package, unknown severity
    fails closed, any secret finding fails and its matched text
    never rides into the judged output, high/critical/unknown
    misconfigurations fail.  Garbage is unparseable, never pass.
    """
    counts = {s: 0 for s in _SEVERITIES}
    fail = {"gate": "fail", "reason": "unparseable_report",
            "counts": counts, "total": 0, "findings": [],
            "secrets": 0, "misconfigurations": 0}
    report = _view(report)
    if report is None \
            or type(report.get("Results")) is not list \
            or len(report["Results"]) > MAX_RESULTS:
        return fail
    rank = {"unknown": -1, "low": 0, "medium": 1,
            "high": 2, "critical": 3}
    findings: dict[tuple[str, str], dict[str, Any]] = {}
    secrets = 0
    misconfigurations = 0
    scanned = 0
    for raw_result in report["Results"]:
        result = _view(raw_result)
        if result is None:
            return fail
        for key in ("Vulnerabilities", "Secrets",
                    "Misconfigurations"):
            rows = result.get(key)
            if rows is not None and (type(rows) is not list
                                     or len(rows) > MAX_RESULTS):
                return fail
        for raw_vuln in result.get("Vulnerabilities") or []:
            scanned += 1
            if scanned > MAX_RESULTS:
                return fail
            vuln = _view(raw_vuln)
            vuln_id = _text(vuln.get("VulnerabilityID")) \
                if vuln is not None else None
            name = _text(vuln.get("PkgName")) \
                if vuln is not None else None
            fixed = _text(vuln.get("FixedVersion")) \
                if vuln is not None else None
            if vuln is None or vuln_id is None or name is None \
                    or not _VULN_ID.fullmatch(
                        _fold_shadow(vuln_id)):
                return fail
            severity = _severity(vuln.get("Severity"))
            key = (_identity(name), _identity(vuln_id))
            prior = findings.get(key)
            if prior is None:
                findings[key] = {"id": vuln_id, "package": name,
                                 "severity": severity,
                                 "fixed": fixed}
            elif rank[severity] > rank[prior["severity"]]:
                prior["severity"] = severity
                prior["fixed"] = fixed or prior["fixed"]
            elif prior["fixed"] is None:
                prior["fixed"] = fixed
        for raw_secret in result.get("Secrets") or []:
            scanned += 1
            if scanned > MAX_RESULTS \
                    or _view(raw_secret) is None:
                return fail
            # Count only: matched secret text is never copied
            # into judged output (redaction boundary).
            secrets += 1
        for raw_mis in result.get("Misconfigurations") or []:
            scanned += 1
            if scanned > MAX_RESULTS:
                return fail
            mis = _view(raw_mis)
            if mis is None:
                return fail
            severity = _severity(mis.get("Severity"))
            if severity in ("critical", "high", "unknown"):
                misconfigurations += 1
    for finding in findings.values():
        counts[finding["severity"]] += 1
    gate = "fail" if counts["critical"] or counts["high"] \
        or counts["unknown"] or secrets or misconfigurations \
        else "pass"
    return {"gate": gate, "counts": counts,
            "total": len(findings),
            "findings": list(findings.values()),
            "secrets": secrets,
            "misconfigurations": misconfigurations}
