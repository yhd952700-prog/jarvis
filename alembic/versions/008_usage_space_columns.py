"""account_usage_events space columns (core-fusion batch2 B)

Revision ID: 008
Revises: 007
Create Date: 2026-12-19

用量账本补 Space 归属：space_id（'' = global_legacy 归属未定）+
legacy_registered_at（认领登记时刻，30 天窗口）。账本是独立
sqlite（src/gateway/account_usage.py，连接期幂等补列+登记，
归属迁移走 migrate_usage_to_space 备份/对账/回滚）；本迁移为
版本化登记：目标库存在 account_usage_events 表时加列+索引+
存量登记，表不存在时条件 no-op，绝不在主库造空表第二真相。

Data safety: upgrade 只加列/索引/登记时间，不删不改用量；
downgrade 只删两列（表存在时）。
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(bind) -> set:
    inspector = sa.inspect(bind)
    if "account_usage_events" not in inspector.get_table_names():
        return set()
    return {col["name"] for col in inspector.get_columns(
        "account_usage_events")}


def upgrade() -> None:
    bind = op.get_bind()
    columns = _columns(bind)
    if not columns:
        return
    if "space_id" not in columns:
        op.add_column(
            "account_usage_events",
            sa.Column("space_id", sa.String(), nullable=False,
                      server_default=""))
    if "legacy_registered_at" not in columns:
        op.add_column(
            "account_usage_events",
            sa.Column("legacy_registered_at", sa.String(), nullable=True))
    op.create_index(
        "idx_usage_space", "account_usage_events", ["space_id"],
        unique=False, if_not_exists=True)
    # 存量无归属行以迁移时刻登记认领窗口（不追溯逾期）。
    from datetime import datetime, timezone

    bind.execute(sa.text(
        "UPDATE account_usage_events SET space_id = '', "
        "legacy_registered_at = :now "
        "WHERE (space_id = '' OR space_id IS NULL) "
        "AND (legacy_registered_at IS NULL "
        "OR legacy_registered_at = '')"),
        {"now": datetime.now(timezone.utc).isoformat()})


def downgrade() -> None:
    bind = op.get_bind()
    columns = _columns(bind)
    if not columns:
        return
    op.drop_index("idx_usage_space", table_name="account_usage_events",
                  if_exists=True)
    if "legacy_registered_at" in columns:
        op.drop_column("account_usage_events", "legacy_registered_at")
    if "space_id" in columns:
        op.drop_column("account_usage_events", "space_id")
