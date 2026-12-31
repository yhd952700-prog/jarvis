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

from src.common.compat_value import (
    judged_optional_field,
    judged_required_field,
    markdown_cell,
)
from src.common.version_value import judged_version_text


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

    def __post_init__(self) -> None:
        self._judge()

    def _judge(self) -> None:
        # 直构判定（compat-check）：枚举只认枚举或精确值，文本容器
        # 绝不 repr 骑行进矩阵/渲染。compat-b：evil 枚举、垃圾
        # min_version、篡改后渲染重判定。
        for attr, enum in (("surface", CompatSurface),
                           ("status", CompatStatus)):
            value = getattr(self, attr)
            if type(value) is enum:
                continue
            if type(value) is not str:
                raise ValueError("兼容矩阵行枚举形状无效")
            try:
                object.__setattr__(self, attr, enum(value))
            except ValueError:
                raise ValueError("兼容矩阵行枚举形状无效") from None
        for attr in ("component", "note", "evidence"):
            judge = (judged_optional_field if attr in ("note", "evidence")
                     else judged_required_field)
            judged = judge(getattr(self, attr))
            if judged is None:
                raise ValueError("兼容矩阵行文本字段形状无效")
            object.__setattr__(self, attr, judged)
        min_version = judged_version_text(self.min_version)
        if min_version is None:
            raise ValueError("兼容矩阵行 min_version 形状无效")
        object.__setattr__(self, "min_version", min_version)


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
    CompatRow(CompatSurface.DB, "SQLite + alembic 001-009, data-schema v2",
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
    """All eight surfaces present, evidence non-empty. Fail-closed.

    Judgement sole authority is the TS core
    ``sidecar/src/compat-matrix.ts`` (IPC ``compat.matrix``,
    global_legacy bucket, forty-eighth batch A); this adapter
    passes typed facts only (surface value + note/evidence
    empty booleans) and refills the exact message locally.
    Core unavailable raises fail-closed, never a fabricated
    valid matrix."""
    if type(rows) not in (list, tuple) or not 1 <= len(rows) <= 1000 \
            or any(type(row) is not CompatRow for row in rows):
        raise ValueError("compat matrix rows shape invalid")
    for row in rows:
        row._judge()
    from src.dual_engine import compat_matrix as contract

    result = contract.default_client().call(
        "validate", contract.GLOBAL_SPACE, {
            "rows": [
                {
                    "surface": row.surface.value,
                    "note_empty": not row.note.strip(),
                    "evidence_empty": not row.evidence.strip(),
                }
                for row in rows
            ],
        })
    if type(result) is not dict:
        raise ValueError("compat matrix verdict shape invalid")
    if result.get("valid") is True:
        return
    if result.get("kind") == "missing":
        raw_missing = result.get("missing")
        missing = [m for m in raw_missing
                   if type(m) is str][:16] \
            if type(raw_missing) is list else []
        raise ValueError(f"compat matrix missing surfaces: {missing}")
    index = result.get("index")
    if type(index) is not int or not 0 <= index < len(rows):
        raise ValueError("compat matrix verdict shape invalid")
    row = rows[index]
    raise ValueError(f"compat row {row.component!r} lacks note/evidence")


def render_markdown(rows: tuple[CompatRow, ...] = MATRIX) -> str:
    validate_matrix(rows)
    lines = [
        "| Surface | Component | Status | Min version | Note | Evidence |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.surface.value} | {markdown_cell(row.component)} "
            f"| {row.status.value} | {markdown_cell(row.min_version)} "
            f"| {markdown_cell(row.note)} | {markdown_cell(row.evidence)} |"
        )
    return "\n".join(lines) + "\n"
