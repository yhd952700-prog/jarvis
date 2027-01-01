"""FK ondelete consistency + FK-column indexes (route H, 2026-12-31)

Fresh-DB audit at 009 (73 tables, 20 FKs): CASCADE 11 / NO ACTION 8 /
SET NULL 1. Policy the schema already follows almost everywhere:
NOT NULL owned-child FK -> CASCADE; nullable reference -> NO ACTION
(audit/retention) or SET NULL. Two NOT NULL exceptions broke it:
plugin_execution_history.plugin_id (5 sibling plugin_id FKs CASCADE,
history alone blocked plugin deletion) and
workflow_step_executions.workflow_execution_id (owned steps blocked
deleting their execution log). Both become CASCADE. Documented
retention exceptions stay NO ACTION: audit_logs.user_id and
workflow_execution_logs.workflow_definition_id (history must not
vanish with the parent). Also adds leading indexes for the 4 FK
columns that had none (parent delete / join full scan).
Space surface at 009: memory_entries is the only space_id table in
the alembic schema and idx_memory_space already leads with space_id;
account_usage_events is runtime-created (008 conditional), unchanged.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CASCADE = [
    ("plugin_execution_history", "plugin_id", "plugins.id"),
    ("workflow_step_executions", "workflow_execution_id",
     "workflow_execution_logs.id"),
]
_INDEXES = [
    ("ix_api_keys_rotated_from", "api_keys", ["rotated_from"]),
    ("ix_deployment_releases_config_id", "deployment_releases", ["config_id"]),
    ("ix_deployments_config_snapshot_id", "deployments",
     ["config_snapshot_id"]),
    ("ix_plugin_configurations_category_id", "plugin_configurations",
     ["category_id"]),
]


def _set_ondelete(table: str, column: str, target: str, ondelete) -> None:
    """Set FK ondelete on both tracks (database-55676139 dual-track).

    SQLite cannot alter FKs (alembic batch alter_column silently keeps
    unnamed FKs -- verified by direct run, FK stayed NO ACTION), so it
    rebuilds the table preserving rows and indexes. PostgreSQL alters
    the named constraint in place. Before this split the sqlite_master
    query ran unconditionally and `alembic upgrade head` died on the
    Actions PostgreSQL service container (run 53089157813:
    relation "sqlite_master" does not exist at 009 -> 010).
    """
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        parent, _, pcol = target.partition(".")
        for fk in sa.inspect(bind).get_foreign_keys(table):
            if fk["constrained_columns"] != [column]:
                continue
            current = (fk.get("options") or {}).get("ondelete")
            if (current or None) == ondelete:
                return
            if not fk.get("name"):
                raise RuntimeError(
                    f"unnamed FK for {table}.{column} on "
                    f"{bind.dialect.name}; cannot alter ondelete")
            op.drop_constraint(fk["name"], table, type_="foreignkey")
            op.create_foreign_key(
                fk["name"], table, parent, [column], [pcol],
                ondelete=ondelete)
            return
        return
    row = bind.execute(sa.text(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=:t"),
        {"t": table}).fetchone()
    if row is None:
        return
    parent, _, pcol = target.partition(".")
    clause = f"FOREIGN KEY({column}) REFERENCES {parent} ({pcol})"
    new_clause = clause + (f" ON DELETE {ondelete}" if ondelete else "")
    sql = row[0]
    if new_clause in sql:
        return
    if clause + " ON DELETE CASCADE" in sql:
        sql = sql.replace(clause + " ON DELETE CASCADE", new_clause)
    elif clause in sql:
        sql = sql.replace(clause, new_clause)
    else:
        raise RuntimeError(f"FK clause not found for {table}.{column}")
    indexes = bind.execute(sa.text(
        "SELECT sql FROM sqlite_master WHERE type='index' "
        "AND tbl_name=:t AND sql IS NOT NULL"), {"t": table}).fetchall()
    cols = [c["name"] for c in sa.inspect(bind).get_columns(table)]
    tmp = f"{table}__010_new"
    bind.execute(sa.text("PRAGMA foreign_keys=OFF"))
    bind.execute(sa.text(sql.replace(
        f"CREATE TABLE {table}", f"CREATE TABLE {tmp}", 1).replace(
        f'CREATE TABLE "{table}"', f'CREATE TABLE "{tmp}"', 1)))
    collist = ", ".join(cols)
    bind.execute(sa.text(
        f"INSERT INTO {tmp} ({collist}) SELECT {collist} FROM {table}"))
    bind.execute(sa.text(f"DROP TABLE {table}"))
    bind.execute(sa.text(f"ALTER TABLE {tmp} RENAME TO {table}"))
    for (ix_sql,) in indexes:
        bind.execute(sa.text(ix_sql))
    bind.execute(sa.text("PRAGMA foreign_keys=ON"))


def upgrade() -> None:
    for table, column, target in _CASCADE:
        _set_ondelete(table, column, target, "CASCADE")
    bind = op.get_bind()
    existing = {ix["name"] for t in {i[1] for i in _INDEXES}
                for ix in sa.inspect(bind).get_indexes(t)}
    for name, table, cols in _INDEXES:
        if name not in existing:
            op.create_index(name, table, cols, unique=False)


def downgrade() -> None:
    for name, table, _cols in _INDEXES:
        op.drop_index(name, table_name=table)
    for table, column, target in _CASCADE:
        _set_ondelete(table, column, target, None)
