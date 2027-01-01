"""db_only runtime-ALTER columns alignment (route H, 2026-12-31)

26 表登记后续第二轮对账: owner store 连接期 ALTER ADD COLUMN
全量普查 (字面 + 多行拼接 + 动态元组), 5 列既不在 owner
CREATE TABLE 也不在 006+009 链内, 只靠 owner 打开时自愈:
audit_events.link_hash / chain_state.last_link_hash (审计
累积 link 链), conversation_turns.owner_principal / status /
attachments。alembic head 新库与 owner schema 漂移、只读
探针 (link_hash 校验) 在 owner 未打开过的库上直接报错。
本迁移条件补齐 (009 同式): 表存在才加列/索引, 表不存在
no-op 不造空表第二真相。idx_event_type_outcome /
idx_conv_owner 是 owner 索引中链内缺失的两枚, 同批补齐;
uidx_seq 唯一索引不进迁移: 存量重复 seq 时建索引会让
upgrade 整体失败, owner 打开时 fail-closed 建它才是权威
(重复 seq 本就该拒绝打开, 不是迁移该掩盖的)。
tests/test_h_connection_discipline.py 普查守卫防复发:
owner ALTER 列必须全在 006+009+011 链内。

Data safety: upgrade 只加列/索引; downgrade 只删本迁移
五列与两索引 (表存在时)。link_hash 存量 NULL 与 owner
自愈后未回填状态一致, 不回填不改写审计行。
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "011"
down_revision: Union[str, None] = "010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# table -> [(column, type, nullable, server_default)] 与 owner
# ALTER DDL 逐字同义 (status/attachments/owner_principal 的
# NOT NULL DEFAULT 与 owner 补列语句一致)。
_ADDS = {
    "audit_events": [
        ("link_hash", sa.String(), True, None),
    ],
    "chain_state": [
        ("last_link_hash", sa.String(), True, None),
    ],
    "conversation_turns": [
        ("owner_principal", sa.String(), False, ""),
        ("status", sa.String(), False, "completed"),
        ("attachments", sa.String(), False, "[]"),
    ],
}

_INDEXES = [
    ("idx_event_type_outcome", "audit_events",
     ["event_type", "outcome"]),
    ("idx_conv_owner", "conversation_turns",
     ["owner_principal", "turn", "seq"]),
]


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
    for name, table, columns in _INDEXES:
        present = _columns(bind, table)
        if present and all(col in present for col in columns):
            op.create_index(name, table, columns, unique=False,
                            if_not_exists=True)


def downgrade() -> None:
    bind = op.get_bind()
    for name, table, _columns_list in _INDEXES:
        if _columns(bind, table):
            op.drop_index(name, table_name=table, if_exists=True)
    for table, adds in _ADDS.items():
        columns = _columns(bind, table)
        for name, _type, _nullable, _default in reversed(adds):
            if name in columns:
                op.drop_column(table, name)
