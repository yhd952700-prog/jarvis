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

MAX_COMPONENTS = 100_000
MAX_FILES = 1_000_000
MAX_TEXT = 512
MAX_EXPRESSION = 4096
MAX_SCAN_ERRORS = 10_000
MAX_FEATURES = 64
MAX_REVOCATIONS = 10_000
_UNSAFE_CATEGORIES = {"Cc", "Cf", "Cs", "Zl", "Zp"}
_NO_LICENSE = {"noassertion", "none", "false", "unknown",
               "unlicensed", "unregistered"}

# Strictest first: an AND expression is judged by its most
# restricted family, never by a permissive neighbour.
_FAMILY_PRIORITY = (
    "agpl", "lgpl", "gpl", "sspl", "elastic", "openrail", "ccbync",
    "bsl", "fsl", "mpl", "apache", "bsd", "mit", "isc", "psf",
    "unlicense", "cc0", "zpl", "zlib", "hpnd", "odbl",
)
_TOKEN_FAMILIES = {
    "agpl": "agpl", "lgpl": "lgpl", "gpl": "gpl", "sspl": "sspl",
    "elastic": "elastic", "openrail": "openrail", "bsl": "bsl",
    "busl": "bsl", "fsl": "fsl", "mpl": "mpl", "apache": "apache",
    "bsd": "bsd", "0bsd": "bsd", "mit": "mit", "isc": "isc",
    "psf": "psf", "unlicense": "unlicense", "cc0": "cc0",
    "zpl": "zpl", "zlib": "zlib", "hpnd": "hpnd", "odbl": "odbl",
}
_PHRASE_FAMILIES = (
    (("gnu", "affero"), "agpl"),
    (("gnu", "lesser"), "lgpl"),
    (("gnu", "general"), "gpl"),
    (("mozilla", "public"), "mpl"),
    (("python", "software", "foundation"), "psf"),
    (("zope", "public"), "zpl"),
    (("cc", "by", "nc"), "ccbync"),
    (("business", "source"), "bsl"),
)


def exact_text(value: Any, *, limit: int = MAX_TEXT) -> str | None:
    # Raw length first: giant whitespace padding must not be
    # strip-scanned into a short judged label (c probe), and
    # secret/bidi text must not ride names, versions or paths.
    if type(value) is not str or type(limit) is not int \
            or not 1 <= limit <= MAX_EXPRESSION \
            or len(value) > limit + 128:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in _UNSAFE_CATEGORIES
           for ch in text):
        return None
    from .session_value import secret_shaped_text

    if secret_shaped_text(text):
        return None
    return text


def norm_name(value: Any) -> str | None:
    text = exact_text(value)
    if text is None:
        return None
    return re.sub(r"[-_.]+", "-", text).lower()


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def license_families(value: Any) -> set[str]:
    """Known license families named by an expression, token-bounded."""
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        return set()
    tokens = _tokens(text)
    families = {_TOKEN_FAMILIES[t] for t in tokens if t in _TOKEN_FAMILIES}
    for phrase, fam in _PHRASE_FAMILIES:
        n = len(phrase)
        if any(tuple(tokens[i:i + n]) == phrase
               for i in range(len(tokens) - n + 1)):
            families.add(fam)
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


def _or_branches(text: str) -> list[str]:
    branches, depth, start = [], 0, 0
    for match in re.finditer(r"\(|\)|\bOR\b", text, flags=re.IGNORECASE):
        token = match.group(0)
        if token == "(":
            depth += 1
        elif token == ")":
            depth = max(0, depth - 1)
        elif depth == 0:
            branches.append(text[start:match.start()])
            start = match.end()
    branches.append(text[start:])
    return [b.strip(" ()") for b in branches if b.strip(" ()")]


def lic_compatible(declared: Any, actual: Any) -> bool:
    """Declared covers actual: every actual AND family is declared.

    OR branches match branch-wise; an actual ``MIT AND AGPL`` is
    never covered by a declared plain ``MIT``.
    """
    d = exact_text(declared, limit=MAX_EXPRESSION)
    a = exact_text(actual, limit=MAX_EXPRESSION)
    if d is None or a is None:
        return False
    if "".join(_tokens(d)) == "".join(_tokens(a)):
        return True
    for d_branch in _or_branches(d):
        d_families = license_families(d_branch)
        for a_branch in _or_branches(a):
            a_families = license_families(a_branch)
            if a_families and a_families <= d_families:
                return True
            if not a_families and not d_families and \
                    "".join(_tokens(d_branch)) == "".join(_tokens(a_branch)):
                return True
    return False


def judged_registry(data: Any) -> tuple[set[str], set[str], dict[str, dict]]:
    """(allow families, restricted families, components by norm name).

    Raises ValueError with neutral text on any unjudgeable shape:
    duplicate normalised names must not mask an earlier entry.
    """
    if type(data) is not dict:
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
    raw_components = data.get("components")
    if type(raw_components) is not list or not raw_components \
            or len(raw_components) > MAX_COMPONENTS:
        raise ValueError("registry components is not a non-empty list")
    components: dict[str, dict] = {}
    for comp in raw_components:
        if type(comp) is not dict:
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
    if type(data) is not dict or type(data.get("components")) is not list \
            or not data["components"] \
            or len(data["components"]) > MAX_COMPONENTS:
        raise ValueError("sbom has no judgeable components list")
    components: dict[str, str] = {}
    for comp in data["components"]:
        if type(comp) is not dict:
            raise ValueError("sbom component is not a mapping")
        raw_name = exact_text(comp.get("name"))
        # SBOM 口径保留点号/斜杠（highlight.js、hermes/<stem>），
        # 只做大小写与下划线归一，同 license_inventory._norm。
        name = raw_name.lower().replace("_", "-") if raw_name else None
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
    if type(inventory) is not dict \
            or type(inventory.get("items")) is not list \
            or len(inventory["items"]) > MAX_COMPONENTS \
            or type(pins) is not dict or len(pins) > MAX_COMPONENTS \
            or any(exact_text(k) is None
                   or k != k.strip().lower().replace("_", "-")
                   or exact_text(v) is None
                   for k, v in pins.items()):
        return ["清单文件形状不可判定（重新生成清单）"]
    drift: list[str] = []
    seen: dict[str, dict] = {}
    for item in inventory["items"]:
        if type(item) is not dict:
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
        if registered == (license_text.lower() in _NO_LICENSE):
            drift.append("清单文件 registered 与 license 不一致（重新生成清单）")
        if registry is not None and name in pins:
            if type(registry) is not dict \
                    or len(registry) > MAX_COMPONENTS:
                return ["清单文件形状不可判定（重新生成清单）"]
            entry = registry.get(name) or {}
            if type(entry) is not dict:
                return ["清单文件形状不可判定（重新生成清单）"]
            entry_license = exact_text(entry.get("license"),
                                       limit=MAX_EXPRESSION)
            expected = entry_license if entry_license and \
                entry_license.lower() not in _NO_LICENSE else "UNREGISTERED"
            if license_text != expected or registered != (expected != "UNREGISTERED"):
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


def classify_scancode_expression(value: Any) -> str:
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        # No truthiness hook: garbage blocks, absent/blank is ok.
        if value is None or (type(value) is str and not value.strip()):
            return "ok"
        return "block"
    tokens = _tokens(text)
    if _BLOCK_TOKENS & set(tokens) or _has_phrase(tokens, _BLOCK_PHRASES):
        return "block"
    if _WARN_TOKENS & set(tokens) or _has_phrase(tokens, _WARN_PHRASES):
        return "warn"
    return "ok"


def judged_allowlist(data: Any) -> list[dict]:
    """Exemptions: exact path + a real BLOCK marker + reason."""
    if type(data) is not list or len(data) > MAX_COMPONENTS:
        raise ValueError("allowlist is not a list")
    judged = []
    seen_paths: set[str] = set()
    for item in data:
        if type(item) is not dict:
            raise ValueError("allowlist entry is not a mapping")
        path = exact_text(item.get("path"))
        license_text = exact_text(item.get("license"), limit=MAX_EXPRESSION)
        reason = exact_text(item.get("reason"), limit=MAX_EXPRESSION)
        if path is None or license_text is None or reason is None:
            raise ValueError("allowlist entry lacks path/license/reason")
        # Exemptions name one repo-relative file, never a
        # traversal/absolute/wildcard escape hatch (c probe).
        if path.startswith(("/", "\\")) or "\\" in path \
                or any(part in ("", ".", "..")
                       for part in path.split("/")) \
                or any(ch in path for ch in "*?"):
            raise ValueError("allowlist path is not repo-relative")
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
            if type(det) is not dict:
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
    if type(data) is not dict or type(data.get("files")) is not list \
            or not data["files"] or len(data["files"]) > MAX_FILES:
        raise ValueError("scancode report has no files[] array")
    findings: list[dict] = []
    seen_findings: set[tuple[str, str]] = set()
    for entry in data["files"]:
        if type(entry) is not dict:
            raise ValueError("scancode file entry is not a mapping")
        entry_type = entry.get("type")
        if entry_type is not None and entry_type != "file":
            if entry_type == "directory" and not _expressions(entry):
                continue
            raise ValueError("scancode file entry type unjudgeable")
        path = exact_text(entry.get("path"))
        if path is None:
            raise ValueError("scancode file entry lacks path")
        for expr in _expressions(entry):
            if (path, expr) in seen_findings:
                continue
            seen_findings.add((path, expr))
            findings.append({
                "path": path, "license": expr,
                "level": classify_scancode_expression(expr),
            })
            if len(findings) > MAX_FILES:
                raise ValueError("scancode findings unbounded")
    return findings


def judged_scan_errors(data: Any) -> list[str]:
    if type(data) is not dict:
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
            if type(header) is not dict:
                raise ValueError("scancode header is not a mapping")
            collect(header.get("errors"))
    files = data.get("files")
    if type(files) is list:
        if len(files) > MAX_FILES:
            raise ValueError("scancode files unbounded")
        for entry in files:
            if type(entry) is dict:
                path = exact_text(entry.get("path")) or "?"
                collect(entry.get("scan_errors"), prefix=f"{path}: ")
    return list(dict.fromkeys(errors))


# ------------------------------------------------- offline signed licence
_LICENCE_KEYS = {"licensee", "edition", "issued_at", "expires_at",
                 "features", "nonce", "signature"}


def judged_licence_payload(payload: Any) -> dict | None:
    """Exact signed-licence shape; garbage/secret/extra -> None.

    Signature verification stays with the caller over the judged
    canonical fields; what cannot be judged never reads valid.
    """
    if type(payload) is not dict or set(payload) - _LICENCE_KEYS:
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
    if issued is None:
        return None
    try:
        issued_date = date.fromisoformat(issued)
    except ValueError:
        return None
    # A licence issued in the future is not yet a licence;
    # one day of clock skew is tolerated.
    if (issued_date - date.today()).days > 1:
        return None
    expires = payload.get("expires_at")
    if expires is not None and exact_text(expires, limit=32) is None:
        return None
    features = payload.get("features")
    if type(features) is not list or len(features) > MAX_FEATURES:
        return None
    judged_features = [exact_text(item, limit=128) for item in features]
    if any(item is None for item in judged_features) \
            or len(set(judged_features)) != len(judged_features):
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
    """Revocation ids: exact bounded labels only, capped."""
    items = data.get("revoked") if type(data) is dict else data
    if type(items) is not list or len(items) > MAX_REVOCATIONS:
        return set()
    judged = set()
    for item in items:
        text = exact_text(item)
        if text is not None:
            judged.add(text)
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
    return judged
