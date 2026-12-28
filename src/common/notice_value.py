"""Third-party-notices shape judging sole authority (notice-check-b).

The notices generator trusted dist-info metadata as-is: restrictive
spellings (plain ``GPL``, ``BSL``, ``Elastic License 2.0``,
``CC BY-NC``, ``Proprietary``, ``NOASSERTION``) read as permissive,
a package named ``jarvis`` / without METADATA / with only egg-info
was invisible, duplicate dist-info and duplicate headers masked the
second declaration, newline/credential values rode into the table,
and empty or symlinked license texts counted as verified.
Everything here is exact-type, bounded and fail-closed; license
families are delegated to :mod:`src.common.license_value`.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

try:  # package import (src.common.notice_value)
    from .license_value import exact_text, license_families, norm_name
    from .redaction import contains_secret
except ImportError:  # direct file load (packaging script / guards)
    import importlib.util
    import sys
    from pathlib import Path

    def _sibling(name: str):
        path = Path(__file__).with_name(f"{name}.py")
        spec = importlib.util.spec_from_file_location(
            f"notice_value_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        return mod

    _lv = _sibling("license_value")
    exact_text, license_families, norm_name = (
        _lv.exact_text, _lv.license_families, _lv.norm_name)
    contains_secret = _sibling("redaction").contains_secret

MAX_NAME = 128
MAX_VERSION = 128
MAX_LICENSE = 4096
MAX_HOME = 512
MAX_PINS_TEXT = 4_000_000
MAX_PINS = 100_000

_NAME_RE = re.compile(r"^[A-Za-z0-9]|[A-Za-z0-9][A-Za-z0-9._-]*[A-Za-z0-9]$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.!+_-]*$")
# Families that abort a top-level (Python distribution) build.
# MPL is deliberately absent: certifi/orjson ship MPL-2.0 top-level
# and are registered as such in the notices.
_RESTRICTIVE_FAMILIES = {
    "agpl", "lgpl", "gpl", "sspl", "elastic", "bsl", "fsl",
    "openrail", "ccbync",
}
_RESTRICTIVE_PHRASES = (
    "proprietary", "eupl", "cddl", "commons clause",
    "source available", "noncommercial", "non-commercial",
    "noassertion", "unlicensed", "all rights reserved",
)
_KNOWN_PERMISSIVE = {
    "mit", "apache", "bsd", "isc", "psf", "unlicense", "cc0",
    "zpl", "zlib", "hpnd", "odbl", "mpl",
}


def _clean(value: Any, limit: int) -> str | None:
    text = exact_text(value, limit=limit)
    if text is None or "|" in text or "`" in text:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if contains_secret(text):
        return None
    return text


def judged_name(value: Any) -> str | None:
    text = _clean(value, MAX_NAME)
    if text is None or not _NAME_RE.match(text) or " " in text:
        return None
    return text


def judged_version(value: Any) -> str | None:
    text = _clean(value, MAX_VERSION)
    if text is None or not _VERSION_RE.match(text):
        return None
    return text


def judged_license(value: Any) -> str | None:
    return _clean(value, MAX_LICENSE)


def judged_home(value: Any) -> str:
    """http(s) URL without credentials/fragment, else empty."""
    if value is None or value == "":
        return ""
    text = _clean(value, MAX_HOME)
    if text is None or " " in text:
        return ""
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return ""
    if parts.username or parts.password or parts.fragment:
        return ""
    return text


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


def _branch_restrictive(branch: str) -> bool:
    lowered = branch.lower()
    if any(phrase in lowered for phrase in _RESTRICTIVE_PHRASES):
        return True
    families = license_families(branch)
    tokens = set(re.findall(r"[a-z0-9]+", lowered))
    if "psfl" in tokens:
        families.add("psf")
    if "expat" in tokens:
        families.add("mit")
    if families & _RESTRICTIVE_FAMILIES:
        return True
    # Unknown / unjudgeable license does not pass as permissive.
    return not families or not families <= _KNOWN_PERMISSIVE


def restrictive_license(value: Any) -> bool:
    """True unless every OR branch choice is known-permissive.

    ``MIT OR GPL-3.0`` may be taken under MIT; ``MIT AND GPL-3.0``,
    plain ``GPL`` and unknown names abort.
    """
    text = judged_license(value)
    if text is None:
        return True
    branches = _or_branches(text)
    if not branches:
        return True
    return all(_branch_restrictive(branch) for branch in branches)


def judged_pins(text: Any) -> dict[str, str]:
    """requirements.txt ``name==version`` pins, judged.

    Continuation backslashes and environment markers are not part of
    the version; extras are stripped; a duplicate pin with a
    different version is a conflict, never last-wins.
    """
    if type(text) is not str or len(text) > MAX_PINS_TEXT:
        raise ValueError("requirements pins are unjudgeable")
    pins: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        if "==" not in line:
            continue
        name, version = line.split("==", 1)
        name = name.split("[", 1)[0]
        version = version.split(";", 1)[0].strip().rstrip("\\").strip()
        judged_n = judged_name(name.strip())
        judged_v = judged_version(version)
        if judged_n is None or judged_v is None:
            raise ValueError("requirements pin is unjudgeable")
        key = norm_name(judged_n)
        if key in pins and pins[key] != judged_v:
            raise ValueError("requirements pin conflict")
        pins[key] = judged_v
        if len(pins) > MAX_PINS:
            raise ValueError("requirements pins are unbounded")
    return pins
