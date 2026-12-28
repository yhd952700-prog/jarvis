"""SBOM / supply-chain shape judging sole authority (sbom-check 20261227).

Garbage components, empty license shapes, container names and
unparseable report rows used to read as a passing release gate, and
container values rode into findings verbatim.  Everything here is
exact-type, bounded, and fail-closed: what cannot be judged does not
pass, and judged text never carries container reprs.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

from .session_value import secret_shaped_text

MAX_COMPONENTS = 100_000
MAX_RESULTS = 100_000
MAX_LICENSES = 1_000
MAX_TEXT = 512
MAX_LOCKFILE_CHARS = 1_000_000
_NO_LICENSE = {"noassertion", "none", "false", "unknown",
               "unlicensed"}
_SEVERITIES = ("critical", "high", "medium", "low", "unknown")
_PINNED = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;\\]+)")
_HASH = re.compile(r"--hash=sha256:([0-9a-fA-F]{64})(?![0-9A-Za-z])")
_UNSAFE_CATEGORIES = {"Cc", "Cf", "Cs", "Zl", "Zp"}


def _text(value: Any) -> str | None:
    # Raw length first: a megabyte of padding must not be stripped
    # (scanned) before the bound applies (sbom-check-b).
    if type(value) is not str or len(value) > MAX_TEXT + 1024:
        return None
    text = value.strip()
    if not text or len(text) > MAX_TEXT:
        return None
    if any(unicodedata.category(ch) in _UNSAFE_CATEGORIES
           for ch in text):
        return None
    if secret_shaped_text(text):
        return None
    return text


def judged_sbom_text(value: Any) -> str | None:
    """Exact bounded non-secret SBOM text (generate_sbom reuses)."""
    return _text(value)


def _license_ok(licenses: Any) -> bool:
    if type(licenses) is not list or not licenses \
            or len(licenses) > MAX_LICENSES:
        return False
    for entry in licenses:
        if type(entry) is not dict:
            continue
        expr = _text(entry.get("expression"))
        if expr and expr.lower() not in _NO_LICENSE:
            return True
        lic = entry.get("license")
        if type(lic) is dict:
            for key in ("id", "name"):
                val = _text(lic.get(key))
                if val and val.lower() not in _NO_LICENSE:
                    return True
    return False


def judged_sbom(sbom: Any) -> dict[str, Any]:
    # Exact type before equality: an evil str subclass must not run
    # its __eq__ hook against the format marker (sbom-check-b).
    if type(sbom) is not dict \
            or type(sbom.get("bomFormat")) is not str \
            or sbom["bomFormat"] != "CycloneDX" \
            or ("specVersion" in sbom
                and _text(sbom.get("specVersion")) is None) \
            or type(sbom.get("components")) is not list \
            or not sbom["components"] \
            or len(sbom["components"]) > MAX_COMPONENTS:
        return {"ok": False, "reason": "unparseable_sbom",
                "components": 0, "missing_license": [],
                "duplicates": []}
    missing: list[str] = []
    duplicates: list[str] = []
    seen: set[str] = set()
    for comp in sbom["components"]:
        if type(comp) is not dict:
            missing.append("unknown")
            continue
        name = _text(comp.get("name"))
        # A nameless/versionless component is unjudged inventory,
        # not a passing one; duplicate names hide drift.
        if name is None or _text(comp.get("version")) is None:
            missing.append(name or "unknown")
            continue
        norm = name.lower().replace("_", "-")
        if norm in seen and name not in duplicates:
            duplicates.append(name)
        seen.add(norm)
        if not _license_ok(comp.get("licenses")):
            missing.append(name)
    return {"ok": not missing and not duplicates,
            "components": len(sbom["components"]),
            "missing_license": missing, "duplicates": duplicates}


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
        version = match.group(2) if match else None
        if match and "*" not in version \
                and not version.startswith("=") \
                and _text(match.group(1)) is not None \
                and _text(version) is not None:
            pinned += 1
            name = match.group(1)
            norm = re.sub(r"[-_.]+", "-", name).lower()
            if norm in seen and name not in duplicates:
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
    lowered = text.lower()
    if lowered in _SEVERITIES:
        return lowered
    if lowered == "moderate":
        return "medium"
    return "unknown"


def judged_vuln_report(report: Any, *, source: Any) -> dict[str, Any]:
    counts = {s: 0 for s in _SEVERITIES}
    fail = {"gate": "fail", "reason": "unparseable_report",
            "counts": counts, "total": 0, "findings": []}
    if type(source) is not str or source != "osv" \
            or type(report) is not dict \
            or type(report.get("results")) is not list \
            or len(report["results"]) > MAX_RESULTS:
        return fail
    findings: list[dict[str, Any]] = []
    scanned = 0
    for result in report["results"]:
        if type(result) is not dict \
                or type(result.get("packages")) is not list:
            return fail
        for pkg in result["packages"]:
            # Nested breadth is bounded too: 200k empty packages
            # must not scan unbounded past the results cap.
            scanned += 1
            if scanned > MAX_RESULTS:
                return fail
            if type(pkg) is not dict \
                    or type(pkg.get("vulnerabilities")) is not list \
                    or len(pkg["vulnerabilities"]) > MAX_RESULTS:
                return fail
            package = pkg.get("package")
            name = _text(package.get("name")) \
                if type(package) is dict else None
            if name is None:
                return fail
            for vuln in pkg["vulnerabilities"]:
                if type(vuln) is not dict \
                        or _text(vuln.get("id")) is None \
                        or ("fixed" in vuln
                            and vuln["fixed"] is not None
                            and _text(vuln.get("fixed")) is None):
                    return fail
                # Judge the maximum stated severity: a low label
                # must not mask a critical database_specific/CVSS.
                rank = {"unknown": -1, "low": 0, "medium": 1,
                        "high": 2, "critical": 3}
                severity = _severity(vuln.get("severity"))
                db = vuln.get("database_specific")
                if type(db) is dict:
                    other = _severity(db.get("severity"))
                    if rank[other] > rank[severity]:
                        severity = other
                    score = db.get("cvss_score")
                    if type(score) in (int, float) \
                            and score == score and abs(score) != float("inf"):
                        by_score = ("critical" if score >= 9 else
                                    "high" if score >= 7 else
                                    "medium" if score >= 4 else
                                    "low" if score > 0 else "unknown")
                        if rank[by_score] > rank[severity]:
                            severity = by_score
                counts[severity] += 1
                findings.append({
                    "id": _text(vuln.get("id")),
                    "package": name,
                    "severity": severity,
                    "fixed": _text(vuln.get("fixed")),
                })
                if len(findings) > MAX_RESULTS:
                    return fail
    # Unknown severity is unjudged, not safe: fail-closed.
    gate = "fail" if counts["critical"] or counts["high"] \
        or counts["unknown"] else "pass"
    return {"gate": gate, "counts": counts, "total": len(findings),
            "findings": findings}
