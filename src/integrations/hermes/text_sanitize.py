"""Terminal-text sanitizing, adapted for Jarvis from Hermes Agent.

Provenance
----------
Upstream project : NousResearch/hermes-agent
Upstream commit  : f475d8c5e7f7a21dfeaa53317d5c4215e6bcc785
Upstream paths   : utils/text.py (tests/utils/test_ansi_strip.py);
                   tools/ansi_strip.py upstream is only a generated
                   shim forwarding to utils.text and was not taken.
License          : MIT, Copyright (c) 2025 Nous Research
                   (full text in LICENSE.txt / THIRD_PARTY_NOTICES.md
                   beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.
Upstream credit  : the Unicode-TAG stripping behaviour is credited in
                   the upstream source to block/goose#10746; that credit
                   is retained here.

What was ported (behaviour, re-implemented for Jarvis; this is a
code-level rewrite, not a verbatim copy of the upstream source, and no
upstream code was executed):
  * strip_ansi: remove ECMA-48 escape sequences (CSI, OSC with BEL/ST,
    DCS/SOS/PM/APC strings, nF charset sequences, Fp/Fe/Fs single-byte
    escapes, and 8-bit C1 forms) so subprocess/terminal output cannot
    leak escape bytes into model context or stored text;
  * sanitize_display_text: additionally drop bare C0/DEL control chars
    (keeping tab/newline, CR normalised to newline) before untrusted
    stored text is echoed back to a terminal;
  * strip_unicode_tags / strip_tool_metadata_text /
    strip_unicode_tags_deep: remove invisible Unicode TAG characters
    (U+E0000-U+E007F, the "ASCII smuggling" channel) and bidi
    embedding/override/isolate controls, while preserving valid emoji
    tag sequences (U+1F3F4 ... U+E007F) and ZWJ/ZWNJ.

Jarvis adaptations (modification record):
  * Feature flag JARVIS_HERMES_TEXT_SANITIZE_ENABLED defaults ON
    (core fusion 2026-12-19); explicit 0/false/no/off is the rollback.
    Calling any function while explicitly disabled raises
    HermesTextSanitizeDisabled unless the caller passes enabled=True.
    Wired into the bot-terminal subprocess output path
    (src/computer/terminal/local.py cap_output; old desktop_control
    terminal deleted in backend-five3 shard A) and the desktop
    gateway-failure evidence lines (src/desktop/gateway_failure.py,
    replacing its weaker local ANSI regex -- one implementation).
  * No new dependencies (standard library only), no I/O.
"""

from __future__ import annotations

from src.common.env_parse import env_flag
from src.common.validation_value import judged_enabled, judged_text

import re
from typing import Any

ENABLED_ENV = "JARVIS_HERMES_TEXT_SANITIZE_ENABLED"


class HermesTextSanitizeDisabled(RuntimeError):
    """Raised when the Hermes text-sanitize port is used while disabled."""


def text_sanitize_enabled() -> bool:
    """Default ON; explicit 0/false/no/off is the rollback."""
    return env_flag(ENABLED_ENV)


def _require_enabled(enabled: bool | None) -> None:
    if not judged_enabled(enabled, text_sanitize_enabled()):
        raise HermesTextSanitizeDisabled(
            f"{ENABLED_ENV} is explicitly off; Hermes text sanitizing "
            "is not enabled"
        )


# ECMA-48 escape sequences. Alternation order matters: the string-like
# forms (OSC/DCS/SOS/PM/APC) must be tried before the single-byte form,
# and CSI before nF/Fp-Fe-Fs.
_ESCAPE_RE = re.compile(
    r"\x1b(?:"
    r"\[[0-?]*[ -/]*[@-~]"          # CSI: params, intermediates, final
    r"|\][\s\S]*?(?:\x07|\x1b\\)"   # OSC, BEL- or ST-terminated
    r"|[PX^_][\s\S]*?\x1b\\"        # DCS / SOS / PM / APC, ST-terminated
    r"|[ -/]+[0-~]"                 # nF (e.g. charset selection ESC ( B)
    r"|[0-~]"                       # Fp / Fe / Fs single byte (ESC 7, ESC D)
    r")"
    r"|\x9b[0-?]*[ -/]*[@-~]"       # 8-bit CSI
    r"|\x9d[\s\S]*?(?:\x07|\x9c)"   # 8-bit OSC
    r"|[\x80-\x9f]",                # any other 8-bit C1 control
    re.DOTALL,
)
_MAYBE_ESCAPE_RE = re.compile(r"[\x1b\x80-\x9f]")

# Bare controls that survive sequence stripping but are dangerous when
# echoed: C0 minus tab/newline/CR, plus DEL.
_BARE_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MAYBE_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")

# Unicode TAG block. Group 1 keeps a valid emoji tag sequence (black-flag
# base + tag spec + CANCEL TAG); every other tag char is removed.
_TAG_RE = re.compile(
    r"(\U0001f3f4[\U000e0020-\U000e007e]+\U000e007f)"
    r"|[\U000e0000-\U000e007f]"
)
_MAYBE_TAG_RE = re.compile(r"[\U000e0000-\U000e007f]")

# Bidi embeddings/overrides (U+202A-U+202E) and isolates
# (U+2066-U+2069): render-order spoofing ("Trojan Source"). ZWJ/ZWNJ
# are deliberately kept for emoji sequences and scripts that need them.
_BIDI_RE = re.compile(r"[\u202a-\u202e\u2066-\u2069]")


def _strip_ansi(text: str) -> str:
    if not text or not _MAYBE_ESCAPE_RE.search(text):
        return text
    return _ESCAPE_RE.sub("", text)


def _strip_unicode_tags(text: str) -> str:
    if not text or not _MAYBE_TAG_RE.search(text):
        return text
    return _TAG_RE.sub(lambda m: m.group(1) or "", text)


def strip_ansi(text: str, *, enabled: bool | None = None) -> str:
    """Remove ANSI/ECMA-48 escape sequences; clean text is unchanged."""
    _require_enabled(enabled)
    text = judged_text(text)
    return _strip_ansi(text)


def sanitize_display_text(text: str, *, enabled: bool | None = None) -> str:
    """Strip escape sequences AND bare control chars for terminal echo.

    Tab and newline are kept; CR/CRLF become newline so carriage-return
    overwrite cannot hide earlier content.
    """
    _require_enabled(enabled)
    text = judged_text(text)
    if not text or not _MAYBE_CONTROL_RE.search(text):
        return text
    cleaned = _strip_ansi(text)
    if "\r" in cleaned:
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    return _BARE_CONTROL_RE.sub("", cleaned)


def strip_unicode_tags(text: str, *, enabled: bool | None = None) -> str:
    """Remove invisible Unicode TAG chars, keeping emoji tag sequences."""
    _require_enabled(enabled)
    text = judged_text(text)
    return _strip_unicode_tags(text)


def strip_tool_metadata_text(text: str, *, enabled: bool | None = None) -> str:
    """TAG stripping plus bidi-control stripping, for tool metadata."""
    _require_enabled(enabled)
    text = judged_text(text)
    cleaned = _strip_unicode_tags(text)
    if not cleaned or not _BIDI_RE.search(cleaned):
        return cleaned
    return _BIDI_RE.sub("", cleaned)


def strip_unicode_tags_deep(value: Any, *, enabled: bool | None = None) -> Any:
    """Apply TAG stripping to every string in a nested dict/list/tuple."""
    _require_enabled(enabled)
    return _strip_deep(value)


def _strip_deep(value: Any, _seen: frozenset = frozenset()) -> Any:
    if isinstance(value, str):
        return _strip_unicode_tags(value)
    if isinstance(value, (dict, list, tuple, set, frozenset)):
        if id(value) in _seen:
            raise ValueError("cyclic structure in deep tag stripping")
        seen = _seen | {id(value)}
        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                key = _strip_unicode_tags(k) if isinstance(k, str) else k
                if key in out:
                    raise ValueError(
                        "key collision after tag stripping; refusing "
                        "to silently drop an entry")
                out[key] = _strip_deep(v, seen)
            return out
        items = [_strip_deep(v, seen) for v in value]
        if isinstance(value, (set, frozenset)):
            return type(value)(items)
        try:
            return type(value)(items)
        except TypeError:
            return type(value)(*items)
    return value
