"""Versioned migration inventory + destructive-migration authorization gate.

Hughes 2026-12-18 upgrade-system directive (line B): every Schema / API /
config / credential migration is registered with its version span before it
ships; destructive migrations need explicit authorization; wipe-and-rebuild
is forbidden; irreversible migrations must declare a forward-fix path (never
assume downward rollback -- recovery is forward-fix or backup-restore).

This module is the registry and the gate. It does not run migrations:
``startup_migration`` / alembic remain the executors, ``backups`` remains the
pre-upgrade snapshot mechanism. The gate is fail-closed: an unregistered,
unauthorized-destructive, wipe-style, or forward-fix-less irreversible
migration raises :class:`MigrationGateError` before anything executes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class MigrationGateError(RuntimeError):
    """A migration was refused by the registry gate (fail-closed)."""


class MigrationKind(str, Enum):
    SCHEMA = "schema"
    API = "api"
    CONFIG = "config"
    CREDENTIAL = "credential"


@dataclass(frozen=True)
class MigrationEntry:
    """One registered migration. ``forward_fix`` is mandatory when the
    migration is irreversible; ``destructive`` entries additionally require
    an authorization token at execution time (Hughes-reserved decision)."""

    migration_id: str
    kind: MigrationKind
    from_version: str
    to_version: str
    summary: str
    destructive: bool = False
    reversible: bool = True
    forward_fix: str = ""
    wipe_rebuild: bool = False

    def validate(self) -> None:
        if not self.migration_id or not self.summary:
            raise MigrationGateError("migration entry needs id and summary")
        if self.wipe_rebuild:
            raise MigrationGateError(
                f"{self.migration_id}: wipe-and-rebuild is forbidden; "
                "migrate in place with backup + validation"
            )
        if not self.reversible and not self.forward_fix.strip():
            raise MigrationGateError(
                f"{self.migration_id}: irreversible migration must declare "
                "a forward-fix path (downward rollback is never assumed)"
            )
        if self.destructive and self.reversible and not self.forward_fix.strip():
            raise MigrationGateError(
                f"{self.migration_id}: destructive migration must declare "
                "its recovery path (forward-fix or backup-restore)"
            )


#: Registered migrations that exist in the tree today (evidence-based:
#: alembic/versions 001-008, dataversion DATA_SCHEMA_VERSION=2,
#: compat COMPONENT_MIN_BUILD=0.1.2, keyformat DPAPI wrap, audit HMAC).
REGISTRY: tuple[MigrationEntry, ...] = (
    MigrationEntry("alembic-001-008", MigrationKind.SCHEMA, "0.1.0", "1.0.0",
                   "Alembic chain 001..008 (app tables, workflow steps, "
                   "runtime baseline, task due date, usage space "
                   "columns); upgrade head only"),
    MigrationEntry("data-schema-marker-v2", MigrationKind.SCHEMA, "0.1.0", "0.1.2",
                   "data-schema.json marker v2; older code refuses newer data "
                   "unless --allow-data-downgrade is explicit",
                   reversible=False,
                   forward_fix="marker only increases; recovery is "
                               "backup-restore of the pre-upgrade snapshot"),
    MigrationEntry("credential-dpapi-wrap", MigrationKind.CREDENTIAL, "0.1.1", "0.1.2",
                   "integrity.key / model_config.key / app.env secrets wrapped "
                   "(JARVIS-DPAPI-1:); legacy plaintext read would silently fail",
                   destructive=True, reversible=False,
                   forward_fix="compat.downgrade unwraps for legacy builds; "
                               "otherwise restore pre-upgrade backup"),
    MigrationEntry("audit-hmac-chain", MigrationKind.SCHEMA, "0.1.1", "0.1.2",
                   "audit chain alg hmac-sha256; old verifier fails loudly",
                   reversible=False,
                   forward_fix="new verifier reads both algs; never rewrite "
                               "history, append-only forward-fix"),
    MigrationEntry("vector-dim-fingerprint", MigrationKind.SCHEMA, "0.1.1", "0.1.2",
                   "knowledge vector index carries dimension fingerprint; "
                   "silent truncation in old code is refused by compat check",
                   destructive=True, reversible=False,
                   forward_fix="rebuild index from source documents under the "
                               "new dimension; source data is never wiped"),
    MigrationEntry("api-deprecation-register", MigrationKind.API, "1.0.0", "2.0.0",
                   "196 candidate APIs under deprecation observation, none "
                   "deleted (API-DEPRECATION-REGISTER); removal is a future "
                   "MAJOR with its own registered entry",
                   destructive=False),
    MigrationEntry("config-program-data-split", MigrationKind.CONFIG, "1.0.0", "2.0.0",
                   "program/data separation: user data never lives in the "
                   "installer-overwritten directory",
                   reversible=False,
                   forward_fix="data-dir migration copies, verifies hashes, "
                               "keeps the old dir until health check passes"),
)


def registry_index() -> dict[str, MigrationEntry]:
    index: dict[str, MigrationEntry] = {}
    for entry in REGISTRY:
        entry.validate()
        if entry.migration_id in index:
            raise MigrationGateError(f"duplicate migration id {entry.migration_id}")
        index[entry.migration_id] = entry
    return index


def authorize_migration(migration_id: str, *, authorization: str = "") -> MigrationEntry:
    """Gate checked before executing a migration. Fail-closed.

    Destructive migrations require a non-empty authorization reference
    (Hughes decision record); everything else must at least be registered.
    """
    entry = registry_index().get(migration_id)
    if entry is None:
        raise MigrationGateError(
            f"unregistered migration {migration_id!r}: register it in "
            "migration_registry.REGISTRY before shipping"
        )
    if entry.destructive and not authorization.strip():
        raise MigrationGateError(
            f"{migration_id}: destructive migration requires explicit "
            "authorization (Hughes-reserved); refused"
        )
    return entry


def pre_upgrade_requirements(migration_id: str) -> tuple[str, ...]:
    """Mandatory pre-upgrade sequence for a registered migration."""
    entry = authorize_migration(migration_id, authorization="check-only") \
        if registry_index()[migration_id].destructive else authorize_migration(migration_id)
    steps = [
        "auto-backup data dir (backups.backup_data) before touching anything",
        "verify backup (backups.verify_backup: manifest + sqlite integrity)",
        "restore drill on a copy (scripts/upgrade_drill.py) must pass",
        "apply migration in place; never wipe-and-rebuild",
        "post-migration validation + health check before commit",
    ]
    if not entry.reversible:
        steps.append(f"irreversible: forward-fix path = {entry.forward_fix}")
    return tuple(steps)
