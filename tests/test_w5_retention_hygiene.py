"""Wave 5 保留卫生三项：口径单一事实来源，不再并存互相矛盾的数字。

① data_retention 注释不再引用不存在的 BackupConfig；
② BackupRetentionPolicy 默认与自动备份实现口径统一（7 天/7 份双上限）；
③ admin 脚手架已删（backend-five11），未接线的 memory_retention_days=90 不复活。
保留草案仍为内部草案，本测试不构成已发布政策。
"""
from __future__ import annotations

import pathlib


def test_no_backupconfig_reference_in_data_retention():
    text = pathlib.Path("src/data_retention.py").read_text(encoding="utf-8")
    assert "BackupConfig.retention_days" not in text
    assert "AUTO_BACKUP_RETENTION_DAYS" in text


def test_retention_policy_defaults_match_auto_backup():
    from src.backup.auto_backup import (
        AUTO_BACKUP_MAX_BACKUPS,
        AUTO_BACKUP_RETENTION_DAYS,
    )
    from src.backup.backup_manager import BackupRetentionPolicy, RetentionPolicyType

    policy = BackupRetentionPolicy()
    assert policy.policy_type == RetentionPolicyType.BOTH
    assert policy.max_backups == AUTO_BACKUP_MAX_BACKUPS == 7
    assert policy.max_age_days == AUTO_BACKUP_RETENTION_DAYS == 7


def test_admin_scaffold_deleted_no_unwired_memory_retention():
    import importlib.util

    assert importlib.util.find_spec("src.api.admin_api") is None


def test_real_retention_settings_are_the_source():
    from src.data_retention import retention_settings

    settings = retention_settings()
    assert settings["conversation_days"] >= 1
    assert settings["max_delete"] >= 1
