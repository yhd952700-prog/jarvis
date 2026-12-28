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
               "unlicensed", "unknownlicense", "na", "proprietary",
               "nolicense", "notspecified", "notdeclared", "-"}
_SEVERITIES = ("critical", "high", "medium", "low", "unknown")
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
_UNSAFE_CATEGORIES = {"Cc", "Cf", "Cs", "Zl", "Zp"}
_MARKER_VARS = {"python_version", "python_full_version",
                "sys_platform", "platform_system", "platform_machine",
                "platform_python_implementation",
                "implementation_name", "implementation_version",
                "os_name", "extra"}
_MARKER_OPS = {"==", "!=", "<", "<=", ">", ">=", "~=", "==="}
_TOKEN = re.compile(r"'[^']*'|\"[^\"]*\"|\S+")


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


def _no_license(text: str) -> bool:
    # "Unknown license" / "N/A" / "no license" are the same empty
    # claim as NOASSERTION, spelled out (supply-check-b).
    norm = re.sub(r"[^a-z0-9-]", "", text.lower())
    return norm in _NO_LICENSE or norm.startswith("licenseref-")


def _expression_ok(expr: str) -> bool:
    """SPDX expression syntax: ids joined by AND/OR/WITH, balanced.

    "MIT OR" and "((MIT" name no complete license grant.
    """
    tokens = re.findall(r"\(|\)|[^\s()]+", expr)
    if not tokens or len(tokens) > 64:
        return False
    depth = 0
    expect_operand = True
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
        else:
            if not expect_operand \
                    or not re.fullmatch(
                        r"[A-Za-z0-9][A-Za-z0-9.+-]*", tok) \
                    or _no_license(tok):
                return False
            expect_operand = False
    return depth == 0 and not expect_operand


def _license_ok(licenses: Any) -> bool:
    if type(licenses) is not list or not licenses \
            or len(licenses) > MAX_LICENSES:
        return False
    for entry in licenses:
        if type(entry) is not dict:
            continue
        expr = _text(entry.get("expression"))
        if expr and _expression_ok(expr):
            return True
        lic = entry.get("license")
        if type(lic) is dict:
            for key in ("id", "name"):
                val = _text(lic.get(key))
                if val and not _no_license(val):
                    return True
    return False


def judged_sbom(sbom: Any) -> dict[str, Any]:
    # Exact type before equality: an evil str subclass must not run
    # its __eq__ hook against the format marker (sbom-check-b).
    if type(sbom) is not dict \
            or type(sbom.get("bomFormat")) is not str \
            or sbom["bomFormat"] != "CycloneDX" \
            or ("specVersion" in sbom
                and not (type(sbom.get("specVersion")) is str
                         and re.fullmatch(
                             r"1\.\d{1,2}", sbom["specVersion"]))) \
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
        version = _text(comp.get("version"))
        # A nameless/versionless component is unjudged inventory,
        # not a passing one; "unknown"/"latest" spell the same
        # absence.  Duplicate names hide drift.
        if name is None or version is None \
                or name.lower() in _NO_LICENSE \
                or version.lower() in _NO_LICENSE | {"latest", "*"}:
            missing.append(name or "unknown")
            continue
        norm = re.sub(r"[-_.]+", "-", name).lower()
        if norm in seen and name not in duplicates:
            duplicates.append(name)
        seen.add(norm)
        if not _license_ok(comp.get("licenses")):
            missing.append(name)
    return {"ok": not missing and not duplicates,
            "components": len(sbom["components"]),
            "missing_license": missing, "duplicates": duplicates}


def _marker_ok(tokens: list[str]) -> bool:
    """Environment marker: known vars, comparisons, and/or/not.

    A bare garbage word after ';' is not a marker.
    """
    if not tokens or len(tokens) > 64:
        return False
    comparisons = 0
    for tok in tokens:
        if tok in _MARKER_VARS or tok in ("and", "or", "not", "in",
                                          "(", ")"):
            continue
        if tok in _MARKER_OPS:
            comparisons += 1
            continue
        if len(tok) >= 2 and tok[0] in "'\"" and tok[-1] == tok[0] \
                and _text(tok[1:-1]) is not None:
            continue
        return False
    return comparisons > 0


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
        if match and _VERSION.fullmatch(version) \
                and _text(match.group(1)) is not None \
                and _remainder_ok(code[match.end():]):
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
            if name is None or any(
                    key in package and package[key] is not None
                    and _text(package.get(key)) is None
                    for key in ("version", "ecosystem")):
                return fail
            for vuln in pkg["vulnerabilities"]:
                if type(vuln) is not dict \
                        or _text(vuln.get("id")) is None \
                        or ("fixed" in vuln
                            and vuln["fixed"] is not None
                            and _text(vuln.get("fixed")) is None):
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
                    if allow_str and type(score) is str \
                            and re.fullmatch(
                                r"\d{1,2}(?:\.\d{1,2})?", score):
                        score = float(score)
                    if type(score) in (int, float) \
                            and score == score \
                            and 0 < score <= 10:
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
                    for entry in stated[:16]:
                        if type(entry) is dict \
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
