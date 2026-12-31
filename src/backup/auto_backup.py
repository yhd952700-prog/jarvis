"""每日自动备份（6-7 备份自动化）。

每天本地时间 03:00 由本地排程器调用一次（``src/tasks/local_handlers.py``
的 ``jarvis.backup.daily`` 任务），备份范围是本机数据目录：

* ``config/``（配置）、``data/``（记忆与会话数据）、数据目录本身
  （用户数据）、``knowledge/``（知识库，存在时才纳入）；
* 保留最近 7 天（条数与天数双重上限，先到先删）；
* 归档经 age 加密（先 gzip 再加密，与 ``BackupManager`` 一致；旧 LHBAK 归档只读解密）。

加密思路：

* 归档密钥是每台机器首次备份时随机生成的 32 字节，存在数据目录下的
  ``backup.key`` 里，文件本身经 ``wrap_machine_bound`` 包过 ——
  Windows 上是 DPAPI（绑定本机 + 本用户），Linux 上是
  ``JARVIS-RAW-1:`` base64（仅开发环境，约等于明文，别当真凭据用）。
* 密钥文件与 ``backups/`` 目录本身被排除在备份源之外：密钥不进包，
  备份也不套备份。
* 换机器打不开旧归档：DPAPI 密钥只认原机原用户，``backup.key`` 拷过去
  也解不开；模型 Key 跟机器主密钥绑定，同样要重填。跨机器迁移走
  口令式账号导出（``src/backup/account_backup.py``），不要直接拷数据目录。
* 同机恢复时归档内的 DPAPI 密文原样有效：备份前机器绑定材料先被还原
  成原始材料入包（``extract_machine_bound_material``），恢复时按标记
  用本机 DPAPI 重包（``restore_machine_bound_material``）。
* 备份与数据在同一块磁盘上：磁盘坏了会一起丢，这不是异地备份；重要
  数据请另外把 ``backups/auto/`` 拷到别的盘或 U 盘。
"""

from __future__ import annotations

import logging
import os
import secrets
from datetime import datetime
from pathlib import Path

from src.backup.backup_manager import (
    BackupManager,
    BackupMetadata,
    BackupSource,
    BackupStatus,
    BackupRetentionPolicy,
    RetentionPolicyType,
)
from src.common.pressure_value import judged_pressure_decision
from src.common.backup_value import (
    clean_backup_metadata, judged_backup_id, judged_backup_path,
    judged_flag, judged_size,
    judged_text_or_empty, judged_timestamp,
)
from src.security.encryption import (
    MachineBoundKeyError,
    unwrap_machine_bound,
    wrap_machine_bound,
)

logger = logging.getLogger(__name__)

#: 归档密钥文件名（在数据目录顶层，不进备份包）。
BACKUP_KEY_FILENAME = "backup.key"
#: 归档密钥的 DPAPI 熵：只用于备份密钥，与模型/会话密钥的熵互不通用。
BACKUP_KEY_DPAPI_PURPOSE = b"jarvis-backup-v1"
#: 自动备份每天跑一次的本地时间（小时）。
AUTO_BACKUP_HOUR = 3
#: 留存：最近 7 天（条数与天数双重上限）。
AUTO_BACKUP_RETENTION_DAYS = 7
AUTO_BACKUP_MAX_BACKUPS = 7
#: 自动备份归档的存放位置（在数据目录下）。
AUTO_BACKUP_SUBDIR = "auto"
#: 恢复前快照的存放位置（在数据目录下，与自动备份分开：恢复时找
#: “最近一份自动备份”不会把它当成备份，自动备份的 7 天留存也不会
#: 把它清掉；快照只留最近 3 份，够回到恢复前的样子就行）。
PRE_RESTORE_SUBDIR = "pre-restore"
#: 恢复前快照留存：最近 3 份（条数与天数双重上限，先到先删）。
PRE_RESTORE_MAX_BACKUPS = 3
PRE_RESTORE_RETENTION_DAYS = 30

# 备份源里顶层要跳过的名字：备份目录本身与归档密钥文件。
AUTO_BACKUP_EXCLUDE_NAMES = frozenset({"backups", BACKUP_KEY_FILENAME})


def format_backup_time(timestamp: float) -> str:
    """把备份的 epoch 时间戳翻成本机本地时间（``YYYY-MM-DD HH:MM``）。

    前端只认字符串时间戳：直接把 float epoch 交给它会显示成“还没备份过”。
    转不成时返回空串，不编一个时间。
    """
    judged = judged_timestamp(timestamp)
    if judged is None:
        return ""
    try:
        return datetime.fromtimestamp(judged).strftime("%Y-%m-%d %H:%M")
    except (ValueError, OSError, OverflowError):
        return ""


def _judged_data_dir(value: object) -> Path:
    """数据目录入口判定（backup-check 20261227）：容器/空串/NUL
    绝不崩 TypeError、绝不读成 cwd 误备当前目录；已存在且不是
    目录同样 fail-closed 人话拒绝，不回吐原文。"""
    judged = judged_backup_path(value)
    if judged is None:
        raise ValueError("数据目录格式不对。")
    if judged.exists() and not judged.is_dir():
        raise ValueError("数据目录不是目录，无法备份或恢复。")
    return judged


def auto_backup_source_paths(data_dir: Path) -> dict:
    """每日自动备份与恢复共用的源映射：恢复必须写回当初备走的位置。

    以前恢复端只拿 ``backup_dir`` 建 manager，不带源映射也不带密钥，
    导致恢复要么解不开归档、要么一个文件都写不回去还报成功。
    """
    data_dir = _judged_data_dir(data_dir)
    source_paths = {
        BackupSource.CONFIG: data_dir / "config",
        BackupSource.MEMORY_DATA: data_dir / "data",
        BackupSource.USER_DATA: data_dir,
    }
    knowledge_dir = data_dir / "knowledge"
    if knowledge_dir.is_dir():
        source_paths[BackupSource.KNOWLEDGE_BASE] = knowledge_dir
    return source_paths


def _read_backup_key(data_dir: Path) -> bytes:
    """读出现有归档密钥；缺失或解不开时抛中文 ``ValueError``（不新建）。

    恢复路只能读不能建：密钥不在了，旧归档本来就打不开，新建一把
    只会留下一个解不开任何旧备份的空密钥文件。
    """
    data_dir = _judged_data_dir(data_dir)
    key_path = data_dir / BACKUP_KEY_FILENAME
    if key_path.exists() and not key_path.is_file():
        raise ValueError(
            "备份密钥位置不对（backup.key 不是文件），旧备份打不开；"
            "请检查数据目录，不要直接拷数据目录跨机迁移。"
        )
    if not key_path.exists():
        raise ValueError(
            "备份密钥不在了（数据目录里没有 backup.key），旧备份打不开；"
            "恢复前也没法给当前数据备一份，所以这次没敢动手。"
        )
    try:
        from src.common.atomic_write import read_bounded_bytes

        raw = read_bounded_bytes(key_path, 1024 * 1024)
    except OSError as exc:
        raise ValueError("备份密钥读不出来，旧备份打不开；请检查数据目录权限。") from exc
    try:
        plain, _mode = unwrap_machine_bound(
            raw, purpose=BACKUP_KEY_DPAPI_PURPOSE
        )
    except ValueError as exc:
        raise ValueError(
            "备份密钥文件已损坏，旧备份打不开；跨机器迁移请走口令式账号导出。"
        ) from exc
    except MachineBoundKeyError as exc:
        raise ValueError(
            f"备份密钥 {key_path} 无法在本机解开（可能换了机器或用户），"
            "旧归档无法再打开；删掉该文件后会生成新密钥，但旧备份随之作废。"
            "跨机器迁移请走口令式账号导出，不要直接拷数据目录。"
        ) from exc
    if len(plain) != 32:
        raise ValueError(
            f"备份密钥 {key_path} 长度不对（{len(plain)} 字节，应为 32 字节），"
            "请删掉该文件后重新备份，会生成新密钥（旧备份随之作废）。"
        )
    return plain


def load_backup_key(data_dir: Path | str) -> bytes:
    """恢复/校验用的归档密钥：只读现有的，缺失或解不开就抛人话。"""
    return _read_backup_key(_judged_data_dir(data_dir))


def _load_or_create_backup_key(data_dir: Path) -> bytes:
    """读出归档密钥；首次备份时随机生成 32 字节并经机器绑定后存盘。

    密钥文件损坏、长度不对、或本机解不开时抛 ``ValueError``（中文），
    本次备份直接失败，不写无密钥的明文归档。
    """
    data_dir = _judged_data_dir(data_dir)
    key_path = data_dir / BACKUP_KEY_FILENAME
    if key_path.exists():
        return _read_backup_key(data_dir)

    key = secrets.token_bytes(32)
    wrapped = wrap_machine_bound(key, purpose=BACKUP_KEY_DPAPI_PURPOSE)
    data_dir.mkdir(parents=True, exist_ok=True)
    from src.common.atomic_write import atomic_write_bytes

    # temp-check: predictable .tmp followed planted symlinks;
    # atomic authority creates the key file 0600.
    atomic_write_bytes(key_path, wrapped)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass  # Windows 上没有 Unix 权限位，DPAPI 本身就是保护
    logger.info("已生成新的备份密钥：%s", key_path)
    return key


class AutoBackupDeferred(RuntimeError):
    """资源压力过高，本次自动备份被资源管家推迟（S3-1 资源让路）。

    不是备份失败：排程器捕获后改排下一次并记一条 deferred 审计，
    不要记死信。手动备份入口传 ``respect_resource_pressure=False``
    豁免——机主当场要备，不让路。
    """


def _judged_backup_decision(value) -> str:
    """Shadow defer/slow folds (steward-check: exact compare let
    a fullwidth defer run the backup); garbage keeps the
    documented backup-priority run."""
    return judged_pressure_decision(value, default="run")


def _resource_throttle_decision() -> str:
    """问资源管家：重活（备份）现在能不能跑。管家坏了不拦备份。"""
    # 磁盘压力优雅降级（FULLMARKS Phase 2）：监视器已置降级时，每日自动
    # 备份本次推迟（AutoBackupDeferred），不写任何归档——配额耗尽时再启
    # 动一次大归档写只会加重压力。管家查不到磁盘态，这里先问监视器。
    try:
        from src.common.disk_pressure import disk_degraded

        if disk_degraded():
            logger.warning(
                "磁盘压力降级中，每日自动备份推迟本次（不写归档）"
            )
            return "defer"
    except Exception:  # noqa: BLE001 - 监视器异常时交给管家裁决
        logger.warning("磁盘压力状态不可读，交由资源管家裁决", exc_info=True)
    try:
        from src.ai.resource_steward import throttle_decision

        return throttle_decision("heavy")
    except Exception:  # noqa: BLE001 - 管家异常时按 run 处理，备份优先
        logger.warning("资源管家不可用，本次自动备份照常执行", exc_info=True)
        return "run"


def run_daily_auto_backup(
    data_dir: Path | str,
    *,
    description: str = "每日自动备份（本地时间 03:00）",
    respect_resource_pressure: bool = True,
) -> BackupMetadata:
    """跑一次每日自动备份，返回备份元数据。

    只写 ``<数据目录>/backups/auto/``，不动其它位置；失败时抛异常，
    由排程器记死信（不静默吞掉）。

    资源让路（S3-1）：``respect_resource_pressure`` 为真（排程自动备份
    的默认）时先问资源管家——defer 抛 ``AutoBackupDeferred`` 推迟
    本次（不写任何归档）；slow 时把 gzip 压缩等级从 6 降到 1，用
    更大的归档换更低的 CPU 占用。手动备份入口显式传 False 豁免。
    """
    data_dir = _judged_data_dir(data_dir)
    compression_level = 6
    # 只有真 True 才让路；"false" 假值串不推迟机主的手动备份
    if judged_flag(respect_resource_pressure):
        decision = _judged_backup_decision(
            _resource_throttle_decision())
        if decision == "defer":
            logger.warning(
                "本机资源压力过高，每日自动备份推迟本次（资源让路）"
            )
            raise AutoBackupDeferred(
                "本机资源压力过高，本次自动备份已推迟，等压力缓解后由排程再跑。"
            )
        if decision == "slow":
            compression_level = 1
            logger.info(
                "本机资源压力偏高，自动备份降速：gzip 压缩等级 6 -> 1"
            )
    key = _load_or_create_backup_key(data_dir)

    manager = BackupManager(
        backup_dir=data_dir / "backups" / AUTO_BACKUP_SUBDIR,
        source_paths=auto_backup_source_paths(data_dir),
        retention_policy=BackupRetentionPolicy(
            policy_type=RetentionPolicyType.BOTH,
            max_backups=AUTO_BACKUP_MAX_BACKUPS,
            max_age_days=AUTO_BACKUP_RETENTION_DAYS,
        ),
        encryption_enabled=True,
        encryption_key=key,
        exclude_names=AUTO_BACKUP_EXCLUDE_NAMES,
        compression_level=compression_level,
    )
    meta = manager.create_backup(description=description)
    logger.info(
        "每日自动备份完成：%s（%s，%s）",
        meta.backup_id,
        meta.size_human,
        meta.file_path,
    )
    return meta


def run_pre_restore_snapshot(
    data_dir: Path | str, *, description: str = "恢复前快照（自动）"
) -> BackupMetadata:
    """恢复前给当前数据备一份，写进 ``<数据目录>/backups/pre-restore/``。

    恢复是大事：动手前先有这份快照，恢复失败或恢复完发现不对，都能
    用它回到恢复前的样子。快照与自动备份同款加密、同款源；密钥用新建
    也行（快照是新写的归档，不靠旧密钥解），只留最近 3 份；写不出来
    就抛异常，调用方必须先停手、不能硬恢复。
    """
    data_dir = _judged_data_dir(data_dir)
    key = _load_or_create_backup_key(data_dir)

    manager = BackupManager(
        backup_dir=data_dir / "backups" / PRE_RESTORE_SUBDIR,
        source_paths=auto_backup_source_paths(data_dir),
        retention_policy=BackupRetentionPolicy(
            policy_type=RetentionPolicyType.BOTH,
            max_backups=PRE_RESTORE_MAX_BACKUPS,
            max_age_days=PRE_RESTORE_RETENTION_DAYS,
        ),
        encryption_enabled=True,
        encryption_key=key,
        exclude_names=AUTO_BACKUP_EXCLUDE_NAMES,
    )
    meta = manager.create_backup(description=description)
    logger.info(
        "恢复前快照完成：%s（%s，%s）",
        meta.backup_id,
        meta.size_human,
        meta.file_path,
    )
    return meta


def _backup_item(meta: BackupMetadata) -> dict:
    """备份列表里一项的真实字段：时间给 epoch 与本地时间文本两份，
    前端按文本显示，epoch 留给以后排序/判断用，不编假时间。"""
    encrypted = judged_flag(meta.encrypted)
    metadata = clean_backup_metadata(meta.metadata)
    status = meta.status.value if isinstance(meta.status, BackupStatus) else "failed"
    return {
        "backup_id": meta.backup_id if isinstance(meta.backup_id, str) else "",
        "timestamp": judged_timestamp(meta.timestamp) or 0.0,
        "timestamp_text": format_backup_time(meta.timestamp),
        "size_bytes": judged_size(meta.size_bytes) or 0,
        "encrypted": encrypted,
        "encryption_format": metadata.get(
            "encryption_format", "legacy-lhbak" if encrypted else "plain"),
        "description": judged_text_or_empty(meta.description),
        "status": status,
    }


def list_local_backups(data_dir: Path | str) -> dict:
    """本机备份文件清单：自动备份 + 恢复前快照，各按时间倒序。

    只列已完成/已校验的；进行中或失败的残次不列出来当“能恢复的备份”。
    校验会把内存态 status 改成 VERIFIED，重启后 sidecar 仍是 COMPLETED，
    两者都算“能恢复”。
    """
    data_dir = _judged_data_dir(data_dir)
    usable = (BackupStatus.COMPLETED, BackupStatus.VERIFIED)
    auto = BackupManager(backup_dir=data_dir / "backups" / AUTO_BACKUP_SUBDIR)
    snapshots = BackupManager(backup_dir=data_dir / "backups" / PRE_RESTORE_SUBDIR)
    return {
        "backups": [
            _backup_item(meta)
            for meta in auto.list_backups()
            if meta.status in usable
        ],
        "snapshots": [
            _backup_item(meta)
            for meta in snapshots.list_backups()
            if meta.status in usable
        ],
    }


def _incremental_engine_status() -> dict:
    try:
        from src.backup.restic_engine import incremental_engine_status

        return incremental_engine_status()
    except Exception:  # noqa: BLE001 - 状态面不拖垮备份状态
        return {"engine": "restic", "selected": True, "binary_available": None}


def auto_backup_status(data_dir: Path | str) -> dict:
    """自动备份的当前状态（给诊断/文档用，不含任何密钥材料）。

    返回最近一次备份的 ID、时间、大小与是否加密；从来没备过时
    ``latest`` 为 ``None``，不编一个假的。
    """
    data_dir = _judged_data_dir(data_dir)
    manager = BackupManager(backup_dir=data_dir / "backups" / AUTO_BACKUP_SUBDIR)
    latest = manager.latest_backup()
    return {
        "backup_dir": str(data_dir / "backups" / AUTO_BACKUP_SUBDIR),
        "key_exists": (data_dir / BACKUP_KEY_FILENAME).is_file(),
        "encryption_format": "age",
        "legacy_format_readonly": "LHBAK1/LHBAK2",
        "incremental_engine": _incremental_engine_status(),
        "backup_count": len(manager.list_backups()),
        "latest": None
        if latest is None
        else {
            "backup_id": latest.backup_id if isinstance(latest.backup_id, str) else "",
            "timestamp": judged_timestamp(latest.timestamp) or 0.0,
            "timestamp_text": format_backup_time(latest.timestamp),
            "size_bytes": judged_size(latest.size_bytes) or 0,
            "encrypted": judged_flag(latest.encrypted),
            "file_path": latest.file_path if isinstance(latest.file_path, str) else None,
        },
    }


def run_temp_restore_drill(data_dir: Path | str) -> dict:
    """恢复演练：把最近一份自动备份真恢复到临时目录并逐项对账。

    只写临时目录（演练完即删），不动真实数据。没有备份/解不开
    如实返回 ok=False。drill-check 20261227：verify/success
    只有恰为 True 才算过（"false" 真值曾假报演练通过），
    backup_id/计数判定后才回吐，钥匙与恢复错误中性文案
    不回吐原文，落盘对账不跟符号链接数外部文件。
    """
    import tempfile

    data_dir = _judged_data_dir(data_dir)
    manager = BackupManager(backup_dir=data_dir / "backups" / AUTO_BACKUP_SUBDIR)
    usable = (BackupStatus.COMPLETED, BackupStatus.VERIFIED)
    latest = None
    try:
        rows = manager.list_backups()
    except Exception:
        rows = None
    if type(rows) is list:
        for row in rows[:10000]:
            try:
                status = row.status
            except Exception:
                continue
            # drill-check-b: exact enum only; an evil-eq status
            # impersonated a usable backup via tuple membership.
            if type(status) is BackupStatus and status in usable:
                latest = row
                break
    if latest is None:
        return {"ok": False, "backup_id": None,
                "message": "没有可演练的备份：先跑一次自动备份。"}
    try:
        backup_id = judged_backup_id(latest.backup_id)
        encrypted = judged_flag(latest.encrypted)
        metadata = latest.metadata
    except Exception:
        backup_id, encrypted, metadata = None, False, None
    if backup_id is None:
        return {"ok": False, "backup_id": None,
                "message": "演练备份记录不完整：备份编号不对，备份不可信。"}
    try:
        key = load_backup_key(data_dir) if encrypted else None
    except Exception:
        return {"ok": False, "backup_id": backup_id,
                "message": "演练钥匙读取失败：钥匙文件不对或已损坏。"}
    restore_manager = BackupManager(
        backup_dir=data_dir / "backups" / AUTO_BACKUP_SUBDIR,
        source_paths=auto_backup_source_paths(data_dir),
        encryption_enabled=encrypted,
        encryption_key=key,
        exclude_names=AUTO_BACKUP_EXCLUDE_NAMES,
    )
    try:
        verified = restore_manager.verify_backup(backup_id)
    except Exception:
        verified = None
    if verified is not True:
        return {"ok": False, "backup_id": backup_id,
                "message": "演练校验没通过：备份文件不完整或解不开（钥匙不对/已损坏）。"}
    with tempfile.TemporaryDirectory(prefix="jarvis_restore_drill_") as tmp:
        try:
            result = restore_manager.restore_backup(
                backup_id, target_dir=Path(tmp))
            success = result.success
            total_files = result.total_files_restored
            total_bytes = result.total_bytes_restored
        except Exception:
            success, total_files, total_bytes = None, None, None
        if success is not True:
            return {"ok": False, "backup_id": backup_id,
                    "message": "演练恢复失败：备份恢复没跑通，备份不可信。"}
        if type(total_files) is not int or type(total_bytes) is not int:
            total_files = total_bytes = None
        else:
            total_files = judged_size(total_files)
            total_bytes = judged_size(total_bytes)
        disk_files = 0
        disk_bytes = 0
        try:
            # drill-check-b: stop as soon as disk counts exceed the
            # reported totals; a restored tree far larger than the
            # report must not be walked without bound.
            scanned = 0
            for path in Path(tmp).rglob("*"):
                scanned += 1
                if scanned > 1000000:
                    disk_files = disk_bytes = -1
                    break
                if path.is_symlink() or not path.is_file():
                    continue
                disk_files += 1
                disk_bytes += path.stat().st_size
                if total_files is not None \
                        and disk_files > total_files:
                    break
                if total_bytes is not None \
                        and disk_bytes > total_bytes:
                    break
        except OSError:
            disk_files = disk_bytes = -1
        ok = (total_files is not None and total_bytes is not None
              and total_files > 0
              and disk_files == total_files
              and disk_bytes == total_bytes)
        fmt = clean_backup_metadata(metadata).get("encryption_format")
        if type(fmt) is not str or not fmt:
            fmt = "legacy-lhbak" if encrypted else "plain"
        return {
            "ok": bool(ok),
            "backup_id": backup_id,
            "encryption_format": fmt,
            "restored_files": total_files,
            "restored_bytes": total_bytes,
            "disk_files": disk_files if disk_files >= 0 else None,
            "disk_bytes": disk_bytes if disk_bytes >= 0 else None,
            "message": (
                f"恢复演练通过：恢复到临时目录 {total_files} 个文件、"
                f"{total_bytes} 字节，与落盘逐项对账一致。"
                if ok else
                "恢复演练对账不一致：报告与临时目录落盘不符，备份不可信。"),
        }
