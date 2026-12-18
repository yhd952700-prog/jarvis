"""Compatibility matrix: plugin / Connector / Provider / DB / API / config /
credential / signing -- current status, machine-checkable.

Hughes 2026-12-18: every release records compatibility across these eight
surfaces; unverified external scripts are forbidden; sensitive compatibility
decisions are Hughes-reserved. Rows carry evidence pointers into the tree;
``status`` is one of verified / partial / unverified -- never upgrade a row
without real test evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CompatSurface(str, Enum):
    PLUGIN = "plugin"
    CONNECTOR = "connector"
    PROVIDER = "provider"
    DB = "db"
    API = "api"
    CONFIG = "config"
    CREDENTIAL = "credential"
    SIGNING = "signing"


class CompatStatus(str, Enum):
    VERIFIED = "verified"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"


@dataclass(frozen=True)
class CompatRow:
    surface: CompatSurface
    component: str
    status: CompatStatus
    min_version: str
    note: str
    evidence: str


MATRIX: tuple[CompatRow, ...] = (
    CompatRow(CompatSurface.PLUGIN, "plugin discovery + surface (t2/t3)",
              CompatStatus.PARTIAL, "1.0.0",
              "discovery/surface wired; third-party plugin compat window "
              "not yet frozen for 2.0", "src/gateway/plugin_migration.py"),
    CompatRow(CompatSurface.CONNECTOR, "Connect Apps centre (96 apps)",
              CompatStatus.PARTIAL, "2.0.0",
              "three-level permission fail-closed; real OAuth per-app "
              "verification pending Hughes credentials",
              "docs (Connect Apps centre, 2026-12-17)"),
    CompatRow(CompatSurface.PROVIDER, "Model Hub provider adapters",
              CompatStatus.PARTIAL, "2.0.0",
              "extensible adapter, dynamic model discovery; DeepSeek live "
              "verified, Claude/GPT/Gemini keys pending Hughes",
              "JOURNAL-deepseek-live-20261217.md"),
    CompatRow(CompatSurface.DB, "SQLite + alembic 001-007, data-schema v2",
              CompatStatus.VERIFIED, "0.1.2",
              "upgrade head + backup/verify/restore drill; downgrade "
              "refused without explicit flag",
              "alembic/versions, src/upgrade/dataversion.py"),
    CompatRow(CompatSurface.API, "OpenAPI surface + deprecation register",
              CompatStatus.PARTIAL, "1.0.0",
              "196 candidates observed, none deleted; removal only via "
              "registered MAJOR migration",
              "API-DEPRECATION-REGISTER.md, openapi.yaml"),
    CompatRow(CompatSurface.CONFIG, "program/data separation, app.env",
              CompatStatus.PARTIAL, "0.1.2",
              "secrets wrapped from 0.1.2; data dir outside installer-"
              "overwritten tree", "src/upgrade/compat.py"),
    CompatRow(CompatSurface.CREDENTIAL, "DPAPI-wrapped keys, vault_ref",
              CompatStatus.PARTIAL, "0.1.2",
              "machine-bound wrap; vault gated by Hughes approval bound to "
              "item+Space; legacy downgrade path in compat.py",
              "src/upgrade/keyformat.py"),
    CompatRow(CompatSurface.SIGNING, "installer / update package signing",
              CompatStatus.UNVERIFIED, "2.0.0",
              "formal 2.0.0 package delivered unsigned (stated plainly); "
              "signing cert present in tree, release signing not yet gated",
              "signing/, src/upgrade/manifest_trust.py"),
)


def validate_matrix(rows: tuple[CompatRow, ...] = MATRIX) -> None:
    """All eight surfaces present, evidence non-empty. Fail-closed."""
    present = {row.surface for row in rows}
    missing = set(CompatSurface) - present
    if missing:
        raise ValueError(f"compat matrix missing surfaces: {sorted(m.value for m in missing)}")
    for row in rows:
        if not row.evidence.strip() or not row.note.strip():
            raise ValueError(f"compat row {row.component!r} lacks note/evidence")


def render_markdown(rows: tuple[CompatRow, ...] = MATRIX) -> str:
    validate_matrix(rows)
    lines = [
        "| Surface | Component | Status | Min version | Note | Evidence |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.surface.value} | {row.component} | {row.status.value} "
            f"| {row.min_version} | {row.note} | {row.evidence} |"
        )
    return "\n".join(lines) + "\n"
