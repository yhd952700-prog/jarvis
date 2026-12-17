"""Hughes 裁定锁定：保留默认值定版（2026-12-17 05:52 PST）。

Hughes「1跟2按建议定掉」确认：claim 30 天/10000、审计 180 天、
回填备份 90 天/5 份。数值与裁定前工程默认一致，本测试防日后
无裁定擅改默认值（env 覆盖仍允许，不在此锁定）。
"""

from src.permission_center.store import (
    DEFAULT_AUDIT_RETENTION_DAYS,
    DEFAULT_CLAIM_RETENTION_DAYS,
    DEFAULT_CLAIM_RETENTION_MAX_ROWS,
)
from src.workbench.agent_identity import (
    DEFAULT_BACKFILL_BACKUP_MAX_COUNT,
    DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS,
)


def test_hughes_confirmed_retention_defaults():
    assert DEFAULT_CLAIM_RETENTION_DAYS == 30.0
    assert DEFAULT_CLAIM_RETENTION_MAX_ROWS == 10000
    assert DEFAULT_AUDIT_RETENTION_DAYS == 180.0
    assert DEFAULT_BACKFILL_BACKUP_RETENTION_DAYS == 90.0
    assert DEFAULT_BACKFILL_BACKUP_MAX_COUNT == 5
