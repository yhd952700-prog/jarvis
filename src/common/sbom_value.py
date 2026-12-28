"""SBOM / supply-chain shape judging sole authority (sbom-check 20261227).

Garbage components, empty license shapes, container names and
unparseable report rows used to read as a passing release gate, and
container values rode into findings verbatim.  Everything here is
exact-type, bounded, and fail-closed: what cannot be judged does not
pass, and judged text never carries container reprs.
"""
from __future__ import annotations

import re
from typing import Any

MAX_COMPONENTS = 100_000
MAX_RESULTS = 100_000
MAX_TEXT = 512
_SEVERITIES = ("critical", "high", "medium", "low", "unknown")
_PINNED = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;\\]+)")
_HASH = re.compile(r"--hash=sha256:[0-9a-fA-F]{16,}")


def _text(value: Any) -> str | None:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_TEXT:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    return text


def _license_ok(licenses: Any) -> bool:
    if type(licenses) is not list or not licenses:
        return False
    for entry in licenses:
        if type(entry) is not dict:
            continue
        if _text(entry.get("expression")):
            return True
        lic = entry.get("license")
        if type(lic) is dict and (_text(lic.get("id"))
                                  or _text(lic.get("name"))):
            return True
    return False


def judged_sbom(sbom: Any) -> dict[str, Any]:
    if type(sbom) is not dict or sbom.get("bomFormat") != "CycloneDX" \
            or type(sbom.get("components")) is not list \
            or not sbom["components"] \
            or len(sbom["components"]) > MAX_COMPONENTS:
        return {"ok": False, "reason": "unparseable_sbom",
                "components": 0, "missing_license": []}
    missing: list[str] = []
    for comp in sbom["components"]:
        if type(comp) is not dict:
            missing.append("unknown")
            continue
        name = _text(comp.get("name")) or "unknown"
        if not _license_ok(comp.get("licenses")):
            missing.append(name)
    return {"ok": not missing, "components": len(sbom["components"]),
            "missing_license": missing}


def judged_lockfile(text: Any) -> dict[str, Any]:
    if type(text) is not str or not text.strip():
        return {"pinned": 0, "unpinned": [], "missing_hash": [],
                "ok": False, "reason": "unparseable_lockfile"}
    # Join continuation lines so a hashed pin's --hash lines belong
    # to the pin (requirements hashed format).
    logical: list[str] = []
    for raw in text.splitlines():
        stripped = raw.rstrip()
        if logical and logical[-1].endswith("\\"):
            logical[-1] = logical[-1][:-1] + " " + stripped.strip()
        else:
            logical.append(stripped)
    pinned = 0
    unpinned: list[str] = []
    missing_hash: list[str] = []
    for raw in logical:
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = _PINNED.match(line)
        if match:
            pinned += 1
            if not _HASH.search(line):
                missing_hash.append(match.group(1))
        else:
            name = re.split(r"[<>=!~\[\s;]", line, maxsplit=1)[0]
            if name and _text(name):
                unpinned.append(name[:MAX_TEXT])
    return {"pinned": pinned, "unpinned": unpinned,
            "missing_hash": missing_hash,
            "ok": pinned > 0 and not unpinned and not missing_hash}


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
    if source != "osv" or type(source) is not str \
            or type(report) is not dict \
            or type(report.get("results")) is not list \
            or len(report["results"]) > MAX_RESULTS:
        return fail
    findings: list[dict[str, Any]] = []
    for result in report["results"]:
        if type(result) is not dict \
                or type(result.get("packages")) is not list:
            return fail
        for pkg in result["packages"]:
            if type(pkg) is not dict \
                    or type(pkg.get("vulnerabilities")) is not list:
                return fail
            package = pkg.get("package")
            name = _text(package.get("name")) \
                if type(package) is dict else None
            for vuln in pkg["vulnerabilities"]:
                if type(vuln) is not dict:
                    return fail
                severity = _severity(vuln.get("severity"))
                if severity == "unknown":
                    db = vuln.get("database_specific")
                    if type(db) is dict:
                        severity = _severity(db.get("severity"))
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
