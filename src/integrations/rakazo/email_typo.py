"""Email-domain typo suggestion, code-level ported for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo) @ 1cf4ae3
Upstream path    : packages/core/src/account/email-typo.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported)
Copyright header : none in the source file; covered by the repository
                   root LICENSE/NOTICE. packages/core/package.json
                   declares "license": "Apache-2.0". The root NOTICE
                   does not mention this file.
License          : Apache-2.0; full text bundled verbatim as
                   LICENSE.txt and upstream NOTICE as NOTICE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Port type: code-level rewrite TypeScript -> Python. The known-domain
list, .com-typo set, optimal-string-alignment edit distance, and all
guard rules are carried over item by item from the source file; no
TypeScript source text is copied verbatim. Modified for Jarvis:
feature flag (default ON since feature/rakazo-wire;
explicit opt-out) and Python naming/typing.

Wired (feature/rakazo-wire) into the company member-email check
endpoint via src/company_space/email_policy.py: suggestion only,
fail-open, never blocks the main flow.
"""

from __future__ import annotations

import os

ENABLED_ENV = "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED"

KNOWN_DOMAINS = (
    "gmail.com",
    "icloud.com",
    "outlook.com",
    "hotmail.com",
    "yahoo.com",
    "proton.me",
    "protonmail.com",
    "qq.com",
    "163.com",
    "126.com",
    "live.com",
    "me.com",
    "msn.com",
    "aol.com",
    "googlemail.com",
    "foxmail.com",
    "ymail.com",
    "gmx.com",
    "mail.com",
    "email.com",
)

COM_TYPOS = frozenset(
    {"con", "cmo", "ocm", "vom", "xom", "dom", "cpm", "comm", "coom", "come"}
)


class RakazoEmailTypoDisabled(RuntimeError):
    """Raised when the Rakazo email-typo port is used while flag is off."""


def email_typo_enabled() -> bool:
    """Default ON since the F-line wiring batch (feature/rakazo-wire):
    the port is called from the company member-email / allowed-domain
    check endpoints, advisory and fail-open, so it is safe enabled.
    Opt out explicitly with JARVIS_RAKAZO_EMAIL_TYPO_ENABLED=0 (or false/no/off)."""
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _require_enabled() -> None:
    if not email_typo_enabled():
        raise RakazoEmailTypoDisabled(
            f"Rakazo email-typo port is disabled (set {ENABLED_ENV}=1 to enable)"
        )


def _edit_distance(a: str, b: str) -> int:
    """Optimal string alignment distance: edits plus adjacent swaps."""
    width = len(b) + 1
    cells = [0] * ((len(a) + 1) * width)

    def at(i: int, j: int) -> int:
        return cells[i * width + j]

    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            value = max(i, j)
            if i > 0 and j > 0:
                cost = 0 if a[i - 1] == b[j - 1] else 1
                value = min(at(i - 1, j) + 1, at(i, j - 1) + 1, at(i - 1, j - 1) + cost)
                if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                    value = min(value, at(i - 2, j - 2) + 1)
            cells[i * width + j] = value
    return at(len(a), len(b))


def _split_domain(domain: str) -> tuple[str, str]:
    dot = domain.rfind(".")
    return (domain, "") if dot < 0 else (domain[:dot], domain[dot + 1 :])


def _corrected_domain(domain: str) -> str | None:
    if len(domain) > 253 or domain in KNOWN_DOMAINS:
        return None
    name, raw_tld = _split_domain(domain)
    tld = "com" if raw_tld in COM_TYPOS else raw_tld
    for known in KNOWN_DOMAINS:
        known_name, known_tld = _split_domain(known)
        if domain.replace(".", "") == known.replace(".", ""):
            return known
        # Short names sit one edit from real domains (gm.com, ge.com),
        # so only longer ones are fuzzy.
        if len(known_name) < 5:
            continue
        if name == known_name and _edit_distance(tld, known_tld) <= 1:
            return known
        # Typos rarely hit the first letter, while lookalike real
        # domains (cloud.com) often differ there.
        if (
            tld == known_tld
            and name[:1] == known_name[:1]
            and _edit_distance(name, known_name) <= 1
        ):
            return known
    return None if tld == raw_tld else f"{name}.com"


def suggest_email_correction(email: str) -> str | None:
    """A likely intended address when the domain looks mistyped.

    Example: ``a@gmial.com`` -> ``a@gmail.com``; ``None`` when no
    correction is suggested.
    """
    _require_enabled()
    if not isinstance(email, str):
        raise ValueError("email must be a string")
    trimmed = email.strip()
    at = trimmed.rfind("@")
    if at < 1:
        return None
    domain = _corrected_domain(trimmed[at + 1 :].lower())
    return f"{trimmed[: at + 1]}{domain}" if domain else None
