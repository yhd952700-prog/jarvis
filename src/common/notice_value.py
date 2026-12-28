"""Third-party-notices shape judging sole authority (notice-check-b/d).

The notices generator trusted dist-info metadata as-is: restrictive
spellings (plain ``GPL``, ``BSL``, ``Elastic License 2.0``,
``CC BY-NC``, ``Proprietary``, ``NOASSERTION``) read as permissive,
a package named ``jarvis`` / without METADATA / with only egg-info
was invisible, duplicate dist-info and duplicate headers masked the
second declaration, newline/credential values rode into the table,
and empty or symlinked license texts counted as verified.
Residual (d): the name regex alternation let any alnum-led string
(``a/../../etc``) pass, an unknown ``AND`` term was masked by a
permissive neighbour (``MIT AND SomeCustom``), hyphenated
``Commons-Clause`` missed the spaced phrase, garbage home ports /
host labels rode, non-pin requirement lines were silently skipped,
and direct file loading crashed on a relative import.
Everything here is exact-type, bounded and fail-closed; license
families are delegated to :mod:`src.common.license_value`.
"""
from __future__ import annotations

import ipaddress
import re
import unicodedata
from typing import Any
from urllib.parse import urlsplit

try:  # package import (src.common.notice_value)
    from .license_value import exact_text, license_families, norm_name
    from .redaction import contains_secret
except ImportError:  # direct file load (packaging script / guards)
    # Sibling file-load breaks license_value's own relative imports
    # (session_value chain) at call time; load the real package
    # instead by putting the repo root (parents[2]) on sys.path.
    import sys
    from pathlib import Path

    _root = str(Path(__file__).resolve().parents[2])
    if _root not in sys.path:
        sys.path.insert(0, _root)
    try:
        from src.common.license_value import (  # noqa: E402
            exact_text, license_families, norm_name)
        from src.common.redaction import contains_secret  # noqa: E402
    except ImportError:  # no package reachable: fail closed, no crash
        def exact_text(value: Any, *, limit: int = 512) -> str | None:
            return None

        def license_families(value: Any) -> set[str]:
            return set()

        def norm_name(value: Any) -> str | None:
            return None

        def contains_secret(text: str) -> bool:
            return True

MAX_NAME = 128
MAX_VERSION = 128
MAX_LICENSE = 4096
MAX_HOME = 512
MAX_PINS_TEXT = 4_000_000
MAX_PINS = 100_000
MAX_EXPRESSION = 256

_NAME_RE = re.compile(
    r"^(?:[A-Za-z0-9]|[A-Za-z0-9][A-Za-z0-9._-]*[A-Za-z0-9])$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.!+_-]*$")
_HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
# Families that abort a top-level (Python distribution) build.
# MPL is deliberately absent: certifi/orjson ship MPL-2.0 top-level
# and are registered as such in the notices.
_RESTRICTIVE_FAMILIES = {
    "agpl", "lgpl", "gpl", "sspl", "elastic", "bsl", "fsl",
    "openrail", "ccbync",
}
_RESTRICTIVE_PHRASES = (
    "proprietary", "eupl", "cddl", "commons clause",
    "source available", "noncommercial", "non commercial",
    "noassertion", "unlicensed", "all rights reserved",
    "hippocratic", "anti 996",
)
_KNOWN_PERMISSIVE = {
    "mit", "apache", "bsd", "isc", "psf", "unlicense", "cc0",
    "zpl", "zlib", "hpnd", "odbl", "mpl",
}
# Tokens that may appear in a known-permissive AND term beside the
# family token itself (versions, clause/license words, variants).
_KNOWN_TERM_TOKENS = {
    "mit", "apache", "bsd", "isc", "psf", "psfl", "expat",
    "unlicense", "cc0", "zpl", "zlib", "hpnd", "odbl", "mpl",
    "license", "licence", "clause", "version", "only", "later",
    "software", "foundation", "python", "zope", "public",
    "mozilla", "cmu", "0bsd", "clear", "simplified",
    "freebsd", "netbsd", "openbsd",
}
_KNOWN_EXCEPTIONS = {
    "classpath-exception-2.0", "llvm-exception",
    "openjdk-assembly-exception-1.0", "bison-exception-2.2",
    "font-exception-2.0", "gcc-exception-3.1",
    "gcc-exception-2.0", "gnu-javamail-exception",
    "wxwindows-library-exception", "389-exception",
    "autoconf-exception-3.0", "erlang-otp-linking-exception",
    "fltk-exception", "freertos-exception-2.0",
    "gnu-compiler-exception", "libtool-exception",
    "linux-syscall-note", "openvpn-openssl-exception",
    "qpl-gpl-incompatible-1.0", "swi-exception",
    "u-boot-exception-2.0", "universal-foss-exception-1.0",
    "x11vnc-openssl-exception",
}


def known_exception(value: Any) -> bool:
    """SPDX WITH exception judgement (sbom-check-c reuses the
    sole known-exception list instead of a second copy)."""
    return type(value) is str \
        and value.strip().lower() in _KNOWN_EXCEPTIONS


def _invisible(text: str) -> bool:
    for ch in text:
        code = ord(ch)
        if code in (0x034F, 0x061C, 0x180E) \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xE0001 <= code <= 0xE007F \
                or 0xFDD0 <= code <= 0xFDEF \
                or code & 0xFFFE == 0xFFFE:
            return True
        if unicodedata.category(ch) == "Zs" and ch != " ":
            return True
    return False


def _clean(value: Any, limit: int) -> str | None:
    text = exact_text(value, limit=limit)
    if text is None or "|" in text or "`" in text \
            or "{{" in text or "}}" in text or _invisible(text):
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
    if text is None or not _NAME_RE.match(text):
        return None
    return text


def judged_version(value: Any) -> str | None:
    text = _clean(value, MAX_VERSION)
    if text is None or not _VERSION_RE.match(text):
        return None
    return text


def judged_license(value: Any) -> str | None:
    text = _clean(value, MAX_LICENSE)
    if text is None or any(ch in text for ch in "<>[]"):
        return None
    return text


def _host_ok(hostname: str) -> bool:
    host = hostname[:-1] if hostname.endswith(".") else hostname
    if not host or len(host) > 253:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    return all(
        1 <= len(label) <= 63 and _HOST_LABEL_RE.match(label)
        for label in host.split("."))


def judged_home(value: Any) -> str:
    """http(s) URL without credentials/fragment, else empty."""
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _clean(value, MAX_HOME)
    if text is None or " " in text or "\\" in text:
        return ""
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return ""
    if parts.username or parts.password or parts.fragment:
        return ""
    if port is not None and not 1 <= port <= 65535:
        return ""
    if not _host_ok(parts.hostname):
        return ""
    return text


def _phrase_hit(text: str) -> bool:
    spaced = re.sub(r"[-_/]+", " ", text.lower())
    return any(phrase in spaced for phrase in _RESTRICTIVE_PHRASES)


def _families(branch: str) -> set[str]:
    families = license_families(branch)
    tokens = set(re.findall(r"[a-z0-9]+", branch.lower()))
    if "psfl" in tokens:
        families.add("psf")
    if "expat" in tokens:
        families.add("mit")
    return families


def _term_restrictive(term: str) -> bool:
    """One AND term: unknown terms do not hide behind a neighbour."""
    if _phrase_hit(term):
        return True
    families = _families(term)
    if families & _RESTRICTIVE_FAMILIES:
        return True
    if not families or not families <= _KNOWN_PERMISSIVE:
        # Known permissive variants without a family token.
        tokens = [t for t in re.findall(r"[a-z0-9]+", term.lower())
                   if not t.isdigit()]
        return not tokens or not set(tokens) <= _KNOWN_TERM_TOKENS
    tokens = [t for t in re.findall(r"[a-z0-9]+", term.lower())
              if not t.isdigit()]
    return not set(tokens) <= _KNOWN_TERM_TOKENS


_OPERATOR_RE = re.compile(
    r"\(|\)|(?<![A-Za-z0-9-])(?:AND|OR|WITH)(?![A-Za-z0-9-])",
    flags=re.IGNORECASE)


def _expression_restrictive(text: str) -> bool | None:
    """SPDX-ish AND/OR/WITH expression; None when not an expression.

    OR is a choice (permissive branch suffices), AND binds every
    term, WITH binds a known exception only.  Malformed shapes
    fail closed (True).
    """
    if len(text) > MAX_EXPRESSION:
        return None
    body = text.replace(",", " AND ").replace(";", " AND ")
    if not _OPERATOR_RE.search(body):
        return None
    tokens: list[str] = []
    pos = 0
    for match in _OPERATOR_RE.finditer(body):
        term = body[pos:match.start()].strip(" ")
        if term:
            tokens.append(term)
        tokens.append(match.group(0).upper())
        pos = match.end()
    tail = body[pos:].strip(" ")
    if tail:
        tokens.append(tail)
    index = 0

    def peek() -> str | None:
        return tokens[index] if index < len(tokens) else None

    def parse_or() -> bool:
        nonlocal index
        value = parse_and()
        while peek() == "OR":
            index += 1
            value = parse_and() and value
        return value

    def parse_and() -> bool:
        nonlocal index
        value = parse_atom()
        while peek() == "AND":
            index += 1
            value = parse_atom() or value
        return value

    def parse_atom() -> bool:
        nonlocal index
        token = peek()
        if token is None:
            raise ValueError("dangling operator")
        if token == "(":
            index += 1
            value = parse_or()
            if peek() != ")":
                raise ValueError("unbalanced parenthesis")
            index += 1
            return value
        if token in (")", "AND", "OR", "WITH"):
            raise ValueError("operator without term")
        index += 1
        value = _term_restrictive(token)
        if peek() == "WITH":
            index += 1
            exception = peek()
            if exception is None or exception in (
                    "(", ")", "AND", "OR", "WITH"):
                raise ValueError("WITH without exception")
            index += 1
            if exception.strip().lower() not in _KNOWN_EXCEPTIONS:
                value = True
        return value

    try:
        result = parse_or()
    except (ValueError, RecursionError):
        return True
    if index != len(tokens):
        return True
    return result


def _branch_restrictive(branch: str) -> bool:
    if _phrase_hit(branch):
        return True
    families = _families(branch)
    if families & _RESTRICTIVE_FAMILIES:
        return True
    return not families or not families <= _KNOWN_PERMISSIVE


def restrictive_license(value: Any) -> bool:
    """True unless a known-permissive choice covers the declaration.

    ``MIT OR GPL-3.0`` may be taken under MIT; ``MIT AND GPL-3.0``,
    ``MIT AND SomeCustom``, plain ``GPL`` and unknown names abort.
    """
    text = judged_license(value)
    if text is None:
        return True
    expression = _expression_restrictive(text)
    if expression is not None:
        return expression
    return _branch_restrictive(text)


def copyright_masks_license(value: Any) -> bool:
    """A copyright line that itself declares restrictive terms.

    ``Copyright ..., licensed under GPL-3.0`` must not be dropped
    as a mere copyright notice beside a permissive classifier;
    a plain copyright / all-rights-reserved line may be.
    """
    text = judged_license(value)
    if text is None:
        return True
    if _families(text) & _RESTRICTIVE_FAMILIES:
        return True
    spaced = re.sub(r"[-_/]+", " ", text.lower())
    return any(phrase in spaced for phrase in _RESTRICTIVE_PHRASES
               if phrase != "all rights reserved")


def judged_pins(text: Any) -> dict[str, str]:
    """requirements.txt ``name==version`` pins, judged.

    Continuation backslashes, ``--hash=`` lines and environment
    markers are not part of the version; extras are judged; a
    duplicate pin with a different version is a conflict, never
    last-wins.  Includes (``-r``), direct references and range
    specifiers are unjudgeable here, never silently skipped.
    """
    if type(text) is not str or len(text) > MAX_PINS_TEXT:
        raise ValueError("requirements pins are unjudgeable")
    pins: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-"):
            if re.fullmatch(r"--hash=[a-z0-9]+:[0-9a-fA-F]+\\?", line):
                continue
            raise ValueError("requirements option is unjudgeable")
        if " #" in line:
            line = line.split(" #", 1)[0].rstrip()
        if " --hash=" in line:
            line = line.split(" --hash=", 1)[0].rstrip()
        if "==" not in line:
            raise ValueError("requirements line is not a pin")
        name, version = line.split("==", 1)
        name = name.strip()
        if "[" in name:
            if not name.endswith("]"):
                raise ValueError("requirements extras are unjudgeable")
            base, extras = name[:-1].split("[", 1)
            for extra in extras.split(","):
                if judged_name(extra.strip()) is None:
                    raise ValueError(
                        "requirements extras are unjudgeable")
            name = base
        version = version.split(";", 1)[0].strip().rstrip("\\").strip()
        judged_n = judged_name(name)
        judged_v = judged_version(version)
        if judged_n is None or judged_v is None:
            raise ValueError("requirements pin is unjudgeable")
        key = norm_name(judged_n)
        if key is None:
            raise ValueError("requirements pin is unjudgeable")
        if key in pins and pins[key] != judged_v:
            raise ValueError("requirements pin conflict")
        pins[key] = judged_v
        if len(pins) > MAX_PINS:
            raise ValueError("requirements pins are unbounded")
    return pins
