"""db_only owner columns alignment (route H, 2026-12-31)

Revision ID: 009
Revises: 008
Create Date: 2026-12-31

H 26 表登记后续实测: 006 baseline 与 owner store CREATE TABLE
逐列对账, 23 表一致, 3 表 owner 后加列未进 alembic 链
(ai_model_configs credential_ref/owner_principal/last_verified_at,
conversation_turns client_request_id,
memory_entries space_id/legacy_registered_at)。
owner 连接期 ALTER 自愈, 但 alembic head 新库 schema 与 owner
不一致、autogenerate 漂移门看不见。本迁移条件补齐: 表存在才
加列/索引/存量登记, 表不存在 no-op 不造空表第二真相 (008 同式)。
api_key_enc 旧列保留: 凭证迁 vault 由 owner 门控删除, 本迁移不删。

Data safety: upgrade 只加列/索引/登记时间; downgrade 只删本迁移
六列与 idx_memory_space (表存在时)。
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# table -> [(column, type, nullable, server_default)]
_ADDS = {
    "ai_model_configs": [
        ("credential_ref", sa.String(), True, None),
        ("owner_principal", sa.String(), False, ""),
        ("last_verified_at", sa.String(), True, None),
    ],
    "conversation_turns": [
        ("client_request_id", sa.String(), False, ""),
    ],
    "memory_entries": [
        ("space_id", sa.String(), False, ""),
        ("legacy_registered_at", sa.String(), True, None),
    ],
}


def _columns(bind, table: str) -> set:
    inspector = sa.inspect(bind)
    if table not in inspector.get_table_names():
        return set()
    return {col["name"] for col in inspector.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    for table, adds in _ADDS.items():
        columns = _columns(bind, table)
        if not columns:
            continue
        for name, type_, nullable, default in adds:
            if name not in columns:
                op.add_column(
                    table,
                    sa.Column(name, type_, nullable=nullable,
                              server_default=default))
    if _columns(bind, "memory_entries"):
        op.create_index(
            "idx_memory_space", "memory_entries", ["space_id"],
            unique=False, if_not_exists=True)
        # 存量无归属行以迁移时刻登记认领窗口 (owner B-11 同口径)。
        from datetime import datetime, timezone

        bind.execute(sa.text(
            "UPDATE memory_entries SET "
            "legacy_registered_at = :now "
            "WHERE space_id = '' "
            "AND (legacy_registered_at IS NULL "
            "OR legacy_registered_at = '')"),
            {"now": datetime.now(timezone.utc).isoformat()})


def downgrade() -> None:
    bind = op.get_bind()
    if _columns(bind, "memory_entries"):
        op.drop_index("idx_memory_space", table_name="memory_entries",
                      if_exists=True)
    for table, adds in _ADDS.items():
        columns = _columns(bind, table)
        for name, _type, _nullable, _default in reversed(adds):
            if name in columns:
                op.drop_column(table, name)
