"""License-gate shape judging sole authority (license-check-b 20261227).

Substring family matching let Summit/Permit read as MIT and an
``MIT AND BSL`` expression read as plain MIT; empty payloads, bare
strings, duplicate registry/SBOM entries and container values read
as a passing gate or rode into output.  Everything here is
exact-type, token-bounded, bounded and fail-closed: what cannot be
judged does not pass, and error text never echoes judged values.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Any

from .principal_names import shadow_fold_text as _fold_shadow
from .policy_value import UNSAFE_TEXT_CATEGORIES as _UNSAFE_CATEGORIES
from .policy_value import PATH_SEPARATOR_PREFIXES
from .policy_value import FORMAT_SEPARATOR_CATEGORIES

MAX_COMPONENTS = 100_000
MAX_FILES = 1_000_000
MAX_TEXT = 512
MAX_EXPRESSION = 4096
MAX_SCAN_ERRORS = 10_000
MAX_FEATURES = 64
MAX_REVOCATIONS = 10_000
_NO_LICENSE = {"noassertion", "none", "false", "unknown",
               "unlicensed", "unregistered"}

# Strictest first: an AND expression is judged by its most
# restricted family, never by a permissive neighbour.
_FAMILY_PRIORITY = (
    "agpl", "lgpl", "gpl", "sspl", "elastic", "openrail", "ccbync",
    "ccbysa", "gfdl", "bsl", "fsl", "epl", "cddl", "eupl", "osl",
    "cpl", "mpl", "apache", "bsd", "mit", "isc", "psf",
    "unlicense", "cc0", "ccby", "zpl", "zlib", "hpnd", "odbl",
    "boost", "publicdomain",
)
_TOKEN_FAMILIES = {
    "agpl": "agpl", "lgpl": "lgpl", "gpl": "gpl", "sspl": "sspl",
    "elastic": "elastic", "openrail": "openrail", "bsl": "bsl",
    "busl": "bsl", "fsl": "fsl", "mpl": "mpl", "apache": "apache",
    "bsd": "bsd", "0bsd": "bsd", "mit": "mit", "isc": "isc",
    "psf": "psf", "python": "psf", "unlicense": "unlicense",
    "cc0": "cc0", "zpl": "zpl", "zlib": "zlib", "hpnd": "hpnd",
    "odbl": "odbl", "epl": "epl", "cddl": "cddl", "eupl": "eupl",
    "gfdl": "gfdl", "osl": "osl", "cpl": "cpl", "boost": "boost",
}
_PHRASE_FAMILIES = (
    (("gnu", "affero"), "agpl"),
    (("gnu", "lesser"), "lgpl"),
    (("gnu", "general"), "gpl"),
    (("gnu", "free", "documentation"), "gfdl"),
    (("mozilla", "public"), "mpl"),
    (("eclipse", "public"), "epl"),
    (("european", "union", "public"), "eupl"),
    (("common", "development"), "cddl"),
    (("python", "software", "foundation"), "psf"),
    (("zope", "public"), "zpl"),
    (("cc", "by", "nc"), "ccbync"),
    (("cc", "by", "sa"), "ccbysa"),
    (("cc", "by"), "ccby"),
    (("business", "source"), "bsl"),
    (("boost", "software"), "boost"),
    (("public", "domain"), "publicdomain"),
)
# Weak-copyleft / share-alike families: not a hard block (MPL is
# registered allow), but never silent ok in the ScanCode gate.
_WARN_FAMILIES = {
    "gpl", "lgpl", "mpl", "epl", "cddl", "eupl", "ccbysa",
    "gfdl", "osl", "cpl",
}
_PERMISSIVE_FAMILIES = {
    "mit", "apache", "bsd", "isc", "psf", "unlicense", "cc0",
    "ccby", "zpl", "zlib", "hpnd", "odbl", "boost", "publicdomain",
}
# Tokens that may ride beside a known family in one term
# (versions, clause/license words, classifier phrasing).
_KNOWN_TERM_TOKENS = {
    "license", "licence", "clause", "version", "only", "later",
    "or", "and", "software", "foundation", "python", "zope",
    "public", "mozilla", "eclipse", "european", "union", "common",
    "development", "distribution", "gnu", "lesser", "greater",
    "affero", "general", "free", "documentation", "cmu", "clear",
    "simplified", "freebsd", "netbsd", "openbsd", "expat", "psfl",
    "x11", "acknowledgement", "acknowledgment", "attribution",
    "advertising", "variant", "style", "permissive", "notice",
    "boost", "domain", "cc", "by", "the",
    # dist-info prose spellings (ci-backend-A44): sherpa-onnx
    # "Apache licensed, as found in the LICENSE file", pypdfium2
    # "dependency licenses", shellingham "ISC License (ISCL)".
    "licensed", "as", "found", "in", "file", "dependency",
    "licenses", "iscl",
}


def _invisible(ch: str) -> bool:
    code = ord(ch)
    return unicodedata.category(ch) in _UNSAFE_CATEGORIES \
        or code == 0x034F or 0xFE00 <= code <= 0xFE0F \
        or 0xE0100 <= code <= 0xE01EF or 0xE0001 <= code <= 0xE007F \
        or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE


# Shadow judgement fold is the one authority in principal_names
# (principal-check-h deleted the license-check-e table copy).


def _exact_items(data: Any) -> dict | None:
    """Exact-str-key view; evil keys / canonical duplicates -> None.

    Iterating items never hashes a stored key, so an evil str
    subclass key cannot run its hash/eq hooks (license-check-e);
    a fullwidth shadow of a judged key is the same key, never a
    second reading beside it.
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


def exact_text(value: Any, *, limit: int = MAX_TEXT) -> str | None:
    # Raw length first: giant whitespace padding must not be
    # strip-scanned into a short judged label (c probe), and
    # secret/bidi text must not ride names, versions or paths.
    # d probe: CGJ/variation-selector/noncharacter suffixes and
    # NFC/NFD or NBSP spellings split one component into shadow
    # identities that dodged duplicate checks; fold canonical
    # spelling, reject invisible shapes and pure-mark labels.
    if type(value) is not str or type(limit) is not int \
            or not 1 <= limit <= MAX_EXPRESSION \
            or len(value) > limit + 128:
        return None
    text = unicodedata.normalize("NFC", value).strip(" \t\n\r")
    if any(_invisible(ch) for ch in text):
        return None
    text = "".join(" " if unicodedata.category(ch) == "Zs" else ch
                   for ch in text)
    text = " ".join(text.split())
    if not text or len(text) > limit:
        return None
    if not any(unicodedata.category(ch)[0] in "LNS" for ch in text):
        return None
    from .session_value import secret_shaped_text

    # ci55: long spaced prose (registry acknowledged reasons)
    # is not a name/license label; the labelled-secret scan
    # fabricates prefixes from prose tokens and refused most
    # ack texts.  Real secret tokens still refuse via the
    # redaction authority; short labels keep the strict scan.
    if len(text) > 48 and " " in text:
        from .redaction import contains_secret

        if contains_secret(text):
            return None
    elif secret_shaped_text(text):
        return None
    # Split secret (license-check-e): a space / combining mark
    # inside the token ("sk- <token>") bypassed the exact shape
    # check into names, reasons and revocation ids.  Compacted
    # spelling judges the same; legitimate accented text keeps
    # its marks in the stored form, only this check folds them.
    compact = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not ch.isspace()
        and not unicodedata.category(ch).startswith("M")
        and unicodedata.category(ch) not in FORMAT_SEPARATOR_CATEGORIES
        and ch != "\u034f")
    if compact != text and not (len(text) > 48 and " " in text) \
            and secret_shaped_text(compact):
        return None
    return text


def norm_name(value: Any) -> str | None:
    text = exact_text(value)
    if text is None:
        return None
    return re.sub(r"[-_.\s]+", "-", _fold_shadow(text))


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _fold_shadow(text))


_VARIANT_RE = re.compile(
    r"^(agpl|lgpl|gpl|mpl|epl|cddl|eupl|gfdl|apache|bsd|mit|isc|"
    r"psf|zpl|zlib|hpnd|odbl|sspl|busl|fsl|osl|cpl)v?\d+$")


def license_families(value: Any) -> set[str]:
    """Known license families named by an expression, token-bounded."""
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        return set()
    tokens = _tokens(text)
    families = {_TOKEN_FAMILIES[t] for t in tokens if t in _TOKEN_FAMILIES}
    # Classifier spellings LGPLv2+/GPLv3/Apache2 name the same
    # family as the hyphenated SPDX id (d probe: GPLv3 read ok).
    for token in tokens:
        match = _VARIANT_RE.match(token)
        if match:
            families.add(_TOKEN_FAMILIES[match.group(1)])
    for phrase, fam in _PHRASE_FAMILIES:
        n = len(phrase)
        if any(tuple(tokens[i:i + n]) == phrase
               for i in range(len(tokens) - n + 1)):
            families.add(fam)
    # SPDX BSL-1.0 is Boost (permissive); the Business Source
    # shorthand BSL / BSL-1.1 / BUSL stays restricted.  Only a
    # bsl token not pinned to 1.0 keeps the restricted family.
    bsl_at = [i for i, t in enumerate(tokens) if t == "bsl"]
    if bsl_at and all(tokens[i + 1:i + 3] == ["1", "0"] for i in bsl_at):
        families.discard("bsl")
        families.add("boost")
    return families


def license_family(value: Any) -> str:
    """Strictest known family, else the normalised whole text."""
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        return ""
    families = license_families(text)
    for fam in _FAMILY_PRIORITY:
        if fam in families:
            return fam
    return "".join(_tokens(text))


_OPERATOR_RE = re.compile(r"\(|\)|(?<![A-Za-z0-9-])(?:AND|OR|WITH)"
                          r"(?![A-Za-z0-9-])")
_MAX_TERMS = 256
_MAX_DEPTH = 32


def _expression_terms(text: str) -> list[str] | None:
    """Operator-split terms, or None on a malformed expression.

    Operators are the uppercase SPDX spellings only: classifier
    prose (``v2 or later``) is one term, not a choice.
    """
    body = text.replace(",", " AND ").replace(";", " AND ")
    tokens: list[str] = []
    pos = 0
    for match in _OPERATOR_RE.finditer(body):
        term = body[pos:match.start()].strip()
        if term:
            tokens.append(term)
        tokens.append(match.group(0))
        pos = match.end()
    tail = body[pos:].strip()
    if tail:
        tokens.append(tail)
    if not tokens or len(tokens) > _MAX_TERMS:
        return None
    return tokens


def _term_tokens_known(term: str) -> bool:
    for token in _tokens(term):
        if token.isdigit() or token in _KNOWN_TERM_TOKENS \
                or token in _TOKEN_FAMILIES \
                or _VARIANT_RE.match(token) \
                or re.fullmatch(r"v\d+", token):
            continue
        return False
    return True


def _parse_expression(tokens: list[str], term_ok) -> bool | None:
    """Evaluate AND=all, OR=any, WITH=base+exception, ()=group.

    Juxtaposition (``... (LGPLv2+)``) binds as AND.  Malformed
    shapes return None; term_ok judges one licence term and, for
    WITH, the exception term that follows it.
    """
    index = 0

    def peek() -> str | None:
        return tokens[index] if index < len(tokens) else None

    def parse_or(depth: int) -> bool:
        nonlocal index
        value = parse_and(depth)
        while peek() == "OR":
            index += 1
            value = parse_and(depth) or value
        return value

    def parse_and(depth: int) -> bool:
        nonlocal index
        value = parse_atom(depth)
        while True:
            if peek() == "AND":
                index += 1
                value = parse_atom(depth) and value
            elif peek() not in (None, "OR", ")"):
                value = parse_atom(depth) and value
            else:
                return value

    def parse_atom(depth: int) -> bool:
        nonlocal index
        if depth > _MAX_DEPTH:
            raise ValueError("expression too deep")
        token = peek()
        if token is None or token in (")", "AND", "OR", "WITH"):
            raise ValueError("operator without term")
        if token == "(":
            index += 1
            value = parse_or(depth + 1)
            if peek() != ")":
                raise ValueError("unbalanced parenthesis")
            index += 1
            return value
        index += 1
        value = term_ok(token)
        if peek() == "WITH":
            index += 1
            exception = peek()
            if exception is None or exception in (
                    "(", ")", "AND", "OR", "WITH"):
                raise ValueError("WITH without exception")
            index += 1
            value = value and term_ok(exception, exception=True)
        return value

    try:
        result = parse_or(0)
    except (ValueError, RecursionError):
        return None
    return result if index == len(tokens) else None


def lic_compatible(declared: Any, actual: Any) -> bool:
    """Declared covers actual: every actual obligation is declared.

    OR is a choice (one covered branch suffices), AND binds
    every term, WITH binds its exception too.  An unknown AND
    term (``MIT AND SomeCustom``) is never masked by a
    permissive neighbour (d probe); a declared custom licence
    still matches itself verbatim.
    """
    d = exact_text(declared, limit=MAX_EXPRESSION)
    a = exact_text(actual, limit=MAX_EXPRESSION)
    if d is None or a is None:
        return False
    if "".join(_tokens(d)) == "".join(_tokens(a)):
        return True
    d_tokens = _expression_terms(d)
    a_tokens = _expression_terms(a)
    if d_tokens is None or a_tokens is None:
        return False
    declared_families = license_families(d)
    declared_terms = {"".join(_tokens(t)) for t in d_tokens
                      if t not in ("(", ")", "AND", "OR", "WITH")}

    def term_ok(term: str, exception: bool = False) -> bool:
        if "".join(_tokens(term)) in declared_terms:
            return True
        if exception:
            return False
        families = license_families(term)
        if not families:
            # Prose tail with no licence family ("as found in the
            # LICENSE file", "dependency licenses", "(ISCL)") is
            # not an obligation; an unknown-token term still fails.
            return _term_tokens_known(term)
        return families <= declared_families \
            and _term_tokens_known(term)

    return _parse_expression(a_tokens, term_ok) is True


def judged_registry(data: Any) -> tuple[set[str], set[str], dict[str, dict]]:
    """(allow families, restricted families, components by norm name).

    Raises ValueError with neutral text on any unjudgeable shape:
    duplicate normalised names must not mask an earlier entry.
    """
    data = _exact_items(data)
    if data is None:
        raise ValueError("registry is not a mapping")
    judged_lists: list[set[str]] = []
    for key in ("allow_licenses", "restricted_licenses"):
        raw = data.get(key)
        if type(raw) is not list or len(raw) > MAX_COMPONENTS:
            raise ValueError(f"registry {key} is not a list")
        families: set[str] = set()
        for entry in raw:
            if exact_text(entry) is None:
                raise ValueError(f"registry {key} has an unjudgeable entry")
            families.add(license_family(entry))
        judged_lists.append(families)
    # One family on both lists reads allowed and restricted at
    # once; the gate must not carry the contradiction (d probe).
    if judged_lists[0] & judged_lists[1]:
        raise ValueError("registry allow/restricted overlap")
    raw_components = data.get("components")
    if type(raw_components) is not list or not raw_components \
            or len(raw_components) > MAX_COMPONENTS:
        raise ValueError("registry components is not a non-empty list")
    components: dict[str, dict] = {}
    for comp in raw_components:
        comp = _exact_items(comp)
        if comp is None:
            raise ValueError("registry component is not a mapping")
        name = norm_name(comp.get("name"))
        license_text = exact_text(comp.get("license"),
                                  limit=MAX_EXPRESSION)
        if name is None or license_text is None:
            raise ValueError("registry component lacks name/license")
        acknowledged = None
        if "acknowledged" in comp and comp["acknowledged"] is not None:
            acknowledged = exact_text(comp["acknowledged"],
                                      limit=MAX_EXPRESSION)
            if acknowledged is None:
                raise ValueError("registry acknowledged is unjudgeable")
        if name in components:
            raise ValueError("registry has a duplicate component name")
        # Plain judged copy only: aliased raw rows let a caller
        # mutate the judged registry and ride extra fields out.
        judged = {"name": exact_text(comp.get("name")),
                  "license": license_text}
        if acknowledged is not None:
            judged["acknowledged"] = acknowledged
        components[name] = judged
    return judged_lists[0], judged_lists[1], components


def judged_sbom_components(data: Any) -> dict[str, str]:
    """SBOM component name -> version; duplicates/garbage raise."""
    data = _exact_items(data)
    if data is None or type(data.get("components")) is not list \
            or not data["components"] \
            or len(data["components"]) > MAX_COMPONENTS:
        raise ValueError("sbom has no judgeable components list")
    components: dict[str, str] = {}
    for comp in data["components"]:
        comp = _exact_items(comp)
        if comp is None:
            raise ValueError("sbom component is not a mapping")
        raw_name = exact_text(comp.get("name"))
        # SBOM 口径保留点号/斜杠（highlight.js、hermes/<stem>），
        # 只做大小写与下划线归一，同 license_inventory._norm；
        # 影子拼写（全角/同形）同判一个身份（license-check-e）。
        name = _fold_shadow(raw_name).replace("_", "-") \
            if raw_name else None
        version = exact_text(comp.get("version"))
        if name is None or version is None:
            raise ValueError("sbom component lacks name/version")
        if name in components:
            raise ValueError("sbom has a duplicate component name")
        components[name] = version
    return components


def judged_inventory_drift(
    inventory: Any,
    pins: dict[str, str],
    registry: dict[str, dict] | None = None,
) -> list[str]:
    """Committed inventory vs pins (and registry licenses if given)."""
    inventory = _exact_items(inventory)
    pins = _exact_items(pins)
    if inventory is None \
            or type(inventory.get("items")) is not list \
            or len(inventory["items"]) > MAX_COMPONENTS \
            or pins is None or len(pins) > MAX_COMPONENTS \
            or any(exact_text(k) is None
                   or k != _fold_shadow(k).strip().replace("_", "-")
                   or exact_text(v) is None
                   for k, v in pins.items()):
        return ["清单文件形状不可判定（重新生成清单）"]
    drift: list[str] = []
    seen: dict[str, dict] = {}
    for item in inventory["items"]:
        item = _exact_items(item)
        if item is None:
            return ["清单文件条目形状不可判定（重新生成清单）"]
        name = norm_name(item.get("name"))
        version = exact_text(item.get("version"))
        license_text = exact_text(item.get("license"), limit=MAX_EXPRESSION)
        if name is None or version is None or license_text is None \
                or type(item.get("registered")) is not bool:
            return ["清单文件条目形状不可判定（重新生成清单）"]
        if name in seen:
            drift.append("清单文件有重复条目（重新生成清单）")
            continue
        seen[name] = {"version": version,
                      "registered": item["registered"]}
        registered = item["registered"]
        if registered == (_fold_shadow(license_text) in _NO_LICENSE):
            drift.append("清单文件 registered 与 license 不一致（重新生成清单）")
        if registry is not None and name in pins:
            registry = _exact_items(registry)
            if registry is None or len(registry) > MAX_COMPONENTS:
                return ["清单文件形状不可判定（重新生成清单）"]
            entry = _exact_items(registry.get(name) or {})
            if entry is None:
                return ["清单文件形状不可判定（重新生成清单）"]
            entry_license = exact_text(entry.get("license"),
                                       limit=MAX_EXPRESSION)
            expected = entry_license if entry_license and \
                _fold_shadow(entry_license) not in _NO_LICENSE \
                else "UNREGISTERED"
            if _fold_shadow(license_text) != _fold_shadow(expected) \
                    or registered != (expected != "UNREGISTERED"):
                drift.append("清单文件许可证与登记册不一致（重新生成清单）")
    if {name: item["version"] for name, item in seen.items()} != pins:
        drift.append("清单文件与锁定依赖不一致（重新生成清单）")
    unregistered = inventory.get("unregistered")
    judged_unregistered = None
    if type(unregistered) is list \
            and len(unregistered) <= MAX_COMPONENTS:
        names = [norm_name(x) for x in unregistered]
        if all(name is not None for name in names) \
                and len(set(names)) == len(names):
            judged_unregistered = sorted(names)
    if judged_unregistered != sorted(
            name for name, item in seen.items() if not item["registered"]):
        drift.append("清单文件 unregistered 与条目不一致（重新生成清单）")
    count = inventory.get("count")
    if type(count) is not int or count != len(seen):
        drift.append("清单文件 count 与条目不一致（重新生成清单）")
    return list(dict.fromkeys(drift))


# ---------------------------------------------------------- ScanCode gate
BLOCK_MARKERS = (
    "agpl", "sspl", "busl", "bsl", "fsl", "business-source",
    "business source", "elastic-2.0", "elastic license",
    "commons-clause", "commons clause", "cc-by-nc", "cc-by-nd",
    "proprietary", "source-available", "source available",
)
WARN_MARKERS = ("gpl", "lgpl", "unknown", "no-assertion", "noassertion")


_BLOCK_TOKENS = {"agpl", "sspl", "busl", "bsl", "fsl", "proprietary"}
_BLOCK_PHRASES = (
    ("business", "source"), ("elastic", "2"), ("elastic", "license"),
    ("commons", "clause"), ("cc", "by", "nc"), ("cc", "by", "nd"),
    ("source", "available"),
)
_WARN_TOKENS = {"gpl", "lgpl", "unknown", "noassertion"}
_WARN_PHRASES = (("no", "assertion"),)


def _has_phrase(tokens: list[str], phrases) -> bool:
    return any(tuple(tokens[i:i + len(phrase)]) == phrase
               for phrase in phrases
               for i in range(len(tokens) - len(phrase) + 1))


def _term_level(term: str) -> str:
    tokens = _tokens(term)
    families = license_families(term)
    # Boost BSL-1.0 is not the Business Source shorthand.
    block_tokens = _BLOCK_TOKENS - {"bsl"} if "boost" in families \
        and "bsl" not in families else _BLOCK_TOKENS
    if block_tokens & set(tokens) or _has_phrase(tokens, _BLOCK_PHRASES):
        return "block"
    if families & {"agpl", "sspl", "elastic", "openrail", "ccbync",
                   "bsl", "fsl"}:
        return "block"
    if _WARN_TOKENS & set(tokens) or _has_phrase(tokens, _WARN_PHRASES) \
            or families & _WARN_FAMILIES:
        return "warn"
    # Unknown terms never read silent ok (d probe): a custom
    # licence, or unknown words beside a known family, warn for
    # human registration like unknown/no-assertion already did.
    if not families or not families <= _PERMISSIVE_FAMILIES \
            or not _term_tokens_known(term):
        return "warn"
    return "ok"


def classify_scancode_expression(value: Any) -> str:
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        # No truthiness hook: garbage blocks, absent/blank is ok.
        if value is None or (type(value) is str and not value.strip()):
            return "ok"
        return "block"
    tokens = _expression_terms(text)
    if tokens is None:
        return "warn"
    levels = [_term_level(t) for t in tokens
              if t not in ("(", ")", "AND", "OR", "WITH")]
    if not levels or "block" in levels:
        return "block" if levels else "warn"
    return "warn" if "warn" in levels else "ok"


def _judged_repo_path(value: Any) -> str | None:
    """One repo-relative file path, canonical spelling.

    Traversal/absolute/drive/backslash and Windows alias shapes
    (CON, ADS colon, trailing dot) name a different file on the
    owner's machine than the gate judged (d probe); segment
    alias judgement delegates to the path authority.
    """
    path = exact_text(value)
    if path is None:
        return None
    if path.startswith("./"):
        path = path[2:]
    if not path or path.startswith(PATH_SEPARATOR_PREFIXES) or "\\" in path \
            or any(ch in path for ch in "*?"):
        return None
    from .path_value import alias_component_or_none

    if any(alias_component_or_none(part) is None
           for part in path.split("/")):
        return None
    return path


def judged_allowlist(data: Any) -> list[dict]:
    """Exemptions: exact path + a real BLOCK marker + reason."""
    if type(data) is not list or len(data) > MAX_COMPONENTS:
        raise ValueError("allowlist is not a list")
    judged = []
    seen_paths: set[str] = set()
    for item in data:
        item = _exact_items(item)
        if item is None:
            raise ValueError("allowlist entry is not a mapping")
        path = _judged_repo_path(item.get("path"))
        license_text = exact_text(item.get("license"), limit=MAX_EXPRESSION)
        reason = exact_text(item.get("reason"), limit=MAX_EXPRESSION)
        if path is None or license_text is None or reason is None:
            raise ValueError("allowlist entry lacks path/license/reason")
        if path in seen_paths:
            raise ValueError("allowlist has a duplicate path")
        seen_paths.add(path)
        if classify_scancode_expression(license_text) != "block":
            raise ValueError("allowlist license is not a block marker")
        judged.append({"path": path, "license": license_text,
                       "reason": reason})
    return judged


def _expressions(entry: dict) -> list[str]:
    expressions: list[str] = []
    detected = entry.get("detected_license_expression")
    if detected is not None:
        text = exact_text(detected, limit=MAX_EXPRESSION)
        if text is None:
            raise ValueError("scancode detected expression unjudgeable")
        expressions.append(text)
    for key, field in (("license_detections", "license_expression"),
                       ("licenses", "key")):
        raw = entry.get(key)
        if raw is None:
            continue
        if type(raw) is not list or len(raw) > MAX_COMPONENTS:
            raise ValueError(f"scancode {key} is not a list")
        for det in raw:
            det = _exact_items(det)
            if det is None:
                raise ValueError(f"scancode {key} entry is not a mapping")
            if det.get(field) is None:
                continue
            text = exact_text(det.get(field), limit=MAX_EXPRESSION)
            if text is None:
                raise ValueError(f"scancode {key} expression unjudgeable")
            expressions.append(text)
    raw = entry.get("license_expressions")
    if raw is not None:
        # A bare string is one expression, never iterated per character.
        if type(raw) is str:
            raw = [raw]
        if type(raw) is not list or len(raw) > MAX_COMPONENTS:
            raise ValueError("scancode license_expressions is not a list")
        for expr in raw:
            text = exact_text(expr, limit=MAX_EXPRESSION)
            if text is None:
                raise ValueError("scancode license expression unjudgeable")
            expressions.append(text)
    return list(dict.fromkeys(expressions))


def judged_scancode_findings(data: Any) -> list[dict]:
    """Per-file findings; an empty/garbage report is not clean."""
    data = _exact_items(data)
    if data is None or type(data.get("files")) is not list \
            or not data["files"] or len(data["files"]) > MAX_FILES:
        raise ValueError("scancode report has no files[] array")
    findings: list[dict] = []
    seen_findings: set[tuple[str, str]] = set()
    for entry in data["files"]:
        entry = _exact_items(entry)
        if entry is None:
            raise ValueError("scancode file entry is not a mapping")
        entry_type = entry.get("type")
        if entry_type is not None and entry_type != "file":
            if entry_type == "directory" and not _expressions(entry):
                continue
            raise ValueError("scancode file entry type unjudgeable")
        path = _judged_repo_path(entry.get("path"))
        if path is None:
            raise ValueError("scancode file entry lacks path")
        for expr in _expressions(entry):
            if (path, _fold_shadow(expr)) in seen_findings:
                continue
            seen_findings.add((path, _fold_shadow(expr)))
            findings.append({
                "path": path, "license": expr,
                "level": classify_scancode_expression(expr),
            })
            if len(findings) > MAX_FILES:
                raise ValueError("scancode findings unbounded")
    return findings


def judged_scan_errors(data: Any) -> list[str]:
    data = _exact_items(data)
    if data is None:
        raise ValueError("scancode report is not a mapping")
    errors: list[str] = []

    def collect(raw: Any, prefix: str = "") -> None:
        if raw is None:
            return
        if type(raw) is str:
            raw = [raw]
        if type(raw) is not list or len(raw) > MAX_SCAN_ERRORS:
            raise ValueError("scancode errors is not a list")
        for err in raw:
            text = exact_text(err, limit=MAX_EXPRESSION)
            if text is None:
                raise ValueError("scancode error entry unjudgeable")
            errors.append(prefix + text)
            if len(errors) > MAX_SCAN_ERRORS:
                raise ValueError("scancode errors unbounded")

    collect(data.get("errors"))
    headers = data.get("headers")
    if headers is not None:
        if type(headers) is not list or len(headers) > MAX_COMPONENTS:
            raise ValueError("scancode headers is not a list")
        for header in headers:
            header = _exact_items(header)
            if header is None:
                raise ValueError("scancode header is not a mapping")
            collect(header.get("errors"))
    files = data.get("files")
    if type(files) is list:
        if len(files) > MAX_FILES:
            raise ValueError("scancode files unbounded")
        for entry in files:
            entry = _exact_items(entry)
            if entry is not None:
                path = exact_text(entry.get("path")) or "?"
                collect(entry.get("scan_errors"), prefix=f"{path}: ")
    return list(dict.fromkeys(errors))


# ------------------------------------------------- offline signed licence
_LICENCE_KEYS = {"licensee", "edition", "issued_at", "expires_at",
                 "features", "nonce", "signature"}
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _iso_date_or_none(text: str | None) -> date | None:
    if text is None or not _ISO_DATE_RE.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def judged_licence_payload(payload: Any, *,
                           allow_expired_before_issue: bool = False) -> dict | None:
    """Exact signed-licence shape; garbage/secret/extra -> None.

    Signature verification stays with the caller over the judged
    canonical fields; what cannot be judged never reads valid.
    """
    payload = _exact_items(payload)
    if payload is None or set(payload) - _LICENCE_KEYS:
        return None
    licensee = exact_text(payload.get("licensee"))
    edition = exact_text(payload.get("edition"), limit=64)
    nonce = exact_text(payload.get("nonce"), limit=128)
    signature = payload.get("signature")
    if licensee is None or edition is None or nonce is None \
            or type(signature) is not str \
            or not 1 <= len(signature) <= 256 \
            or re.fullmatch(r"[A-Za-z0-9+/=]+", signature) is None:
        return None
    issued = exact_text(payload.get("issued_at"), limit=32)
    issued_date = _iso_date_or_none(issued)
    if issued_date is None:
        return None
    # A licence issued in the future is not yet a licence;
    # one day of clock skew is tolerated.
    if (issued_date - date.today()).days > 1:
        return None
    expires = payload.get("expires_at")
    expires_date = None
    if expires is not None:
        expires_date = _iso_date_or_none(
            exact_text(expires, limit=32))
        # Garbage/basic-format expiry, or expiry before issue,
        # is not a judged licence shape (d probe); a past expiry
        # stays judged so the caller reports expired, not invalid.
        if expires_date is None or (expires_date < issued_date
                                    and allow_expired_before_issue is not True):
            return None
    features = payload.get("features")
    if type(features) is not list or len(features) > MAX_FEATURES:
        return None
    judged_features = [exact_text(item, limit=128) for item in features]
    if any(item is None for item in judged_features) \
            or len({_fold_shadow(item) for item in judged_features}) \
            != len(judged_features):
        return None
    return {"licensee": licensee, "edition": edition,
            "issued_at": issued,
            "expires_at": exact_text(expires, limit=32)
            if expires is not None else None,
            "features": judged_features, "nonce": nonce,
            "signature": signature}


def judged_licence_issue(licensee: Any, edition: Any,
                         expires_at: Any, features: Any,
                         issued_at: Any) -> dict | None:
    """Issue-side shape, same judgement as the verify side."""
    if type(features) is str:
        features = [features]
    elif features is None:
        features = []
    # expires_at passes through unjudged at issue time (existing
    # contract: a garbage expiry issues but never verifies).
    probe = {"licensee": licensee, "edition": edition,
             "issued_at": issued_at, "expires_at": None,
             "features": features, "nonce": "issue-probe",
             "signature": "a" * 88}
    judged = judged_licence_payload(probe)
    if judged is None:
        return None
    result = {key: judged[key] for key in
              ("licensee", "edition", "issued_at", "features")}
    result["expires_at"] = expires_at
    return result


def judged_revocations(data: Any) -> set[str]:
    """Revocation ids: exact bounded labels only, capped.

    Both the stored spelling and its shadow-folded form judge
    revoked (license-check-e): a fullwidth revocation id must
    match the judged ASCII nonce/licensee and vice versa.
    """
    view = _exact_items(data)
    items = view.get("revoked") if view is not None else data
    if type(items) is not list or len(items) > MAX_REVOCATIONS:
        return set()
    judged = set()
    for item in items:
        text = exact_text(item)
        if text is not None:
            judged.add(text)
            judged.add(_fold_shadow(text))
    return judged


def judged_revoked_set(revoked: Any) -> set[str] | None:
    if type(revoked) not in (set, frozenset) \
            or len(revoked) > MAX_REVOCATIONS:
        return None
    judged = set()
    for item in revoked:
        text = exact_text(item)
        if text is None:
            return None
        judged.add(text)
        judged.add(_fold_shadow(text))
    return judged


def revocation_match(nonce: Any, licensee: Any,
                     revoked_ids: Any) -> bool:
    """Judged nonce/licensee against judged revocation ids.

    Shadow spellings fold on both sides (license-check-e): an
    ASCII revocation id revokes a fullwidth-spelled licensee,
    and a fullwidth revocation id revokes the ASCII nonce.
    """
    if type(revoked_ids) not in (set, frozenset):
        return False
    folded = {_fold_shadow(item) for item in revoked_ids
              if type(item) is str}
    return any(type(value) is str and _fold_shadow(value) in folded
               for value in (nonce, licensee))
