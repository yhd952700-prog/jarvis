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
from typing import Any

MAX_COMPONENTS = 100_000
MAX_FILES = 1_000_000
MAX_TEXT = 512
MAX_EXPRESSION = 4096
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
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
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
        if name is None or exact_text(comp.get("license"),
                                       limit=MAX_EXPRESSION) is None:
            raise ValueError("registry component lacks name/license")
        if "acknowledged" in comp and comp["acknowledged"] is not None \
                and exact_text(comp["acknowledged"],
                               limit=MAX_EXPRESSION) is None:
            raise ValueError("registry acknowledged is unjudgeable")
        if name in components:
            raise ValueError("registry has a duplicate component name")
        components[name] = comp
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
            or type(inventory.get("items")) is not list:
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
        seen[name] = item
        registered = item["registered"]
        if registered == (license_text.lower() in _NO_LICENSE):
            drift.append("清单文件 registered 与 license 不一致（重新生成清单）")
        if registry is not None and name in pins:
            entry = registry.get(name) or {}
            entry_license = exact_text(entry.get("license"),
                                       limit=MAX_EXPRESSION)
            expected = entry_license if entry_license and \
                entry_license.lower() not in _NO_LICENSE else "UNREGISTERED"
            if license_text != expected or registered != (expected != "UNREGISTERED"):
                drift.append("清单文件许可证与登记册不一致（重新生成清单）")
    if {name: item["version"] for name, item in seen.items()} != pins:
        drift.append("清单文件与锁定依赖不一致（重新生成清单）")
    unregistered = inventory.get("unregistered")
    if type(unregistered) is not list or \
            sorted(str(x) for x in unregistered) != sorted(
                name for name, item in seen.items() if not item["registered"]):
        drift.append("清单文件 unregistered 与条目不一致（重新生成清单）")
    if inventory.get("count") != len(seen):
        drift.append("清单文件 count 与条目不一致（重新生成清单）")
    return drift


# ---------------------------------------------------------- ScanCode gate
BLOCK_MARKERS = (
    "agpl", "sspl", "busl", "bsl", "fsl", "business-source",
    "business source", "elastic-2.0", "elastic license",
    "commons-clause", "commons clause", "cc-by-nc", "cc-by-nd",
    "proprietary", "source-available", "source available",
)
WARN_MARKERS = ("gpl", "lgpl", "unknown", "no-assertion", "noassertion")


def classify_scancode_expression(value: Any) -> str:
    text = exact_text(value, limit=MAX_EXPRESSION)
    if text is None:
        return "block" if value else "ok"
    lowered = text.lower()
    if any(marker in lowered for marker in BLOCK_MARKERS):
        return "block"
    if any(marker in lowered for marker in WARN_MARKERS):
        return "warn"
    return "ok"


def judged_allowlist(data: Any) -> list[dict]:
    """Exemptions: exact path + a real BLOCK marker + reason."""
    if type(data) is not list or len(data) > MAX_COMPONENTS:
        raise ValueError("allowlist is not a list")
    judged = []
    for item in data:
        if type(item) is not dict:
            raise ValueError("allowlist entry is not a mapping")
        path = exact_text(item.get("path"))
        license_text = exact_text(item.get("license"), limit=MAX_EXPRESSION)
        reason = exact_text(item.get("reason"), limit=MAX_EXPRESSION)
        if path is None or license_text is None or reason is None:
            raise ValueError("allowlist entry lacks path/license/reason")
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
            findings.append({
                "path": path, "license": expr,
                "level": classify_scancode_expression(expr),
            })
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
        if type(raw) is not list or len(raw) > MAX_COMPONENTS:
            raise ValueError("scancode errors is not a list")
        for err in raw:
            text = exact_text(err, limit=MAX_EXPRESSION)
            if text is None:
                raise ValueError("scancode error entry unjudgeable")
            errors.append(prefix + text)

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
        for entry in files:
            if type(entry) is dict:
                path = exact_text(entry.get("path")) or "?"
                collect(entry.get("scan_errors"), prefix=f"{path}: ")
    return list(dict.fromkeys(errors))
