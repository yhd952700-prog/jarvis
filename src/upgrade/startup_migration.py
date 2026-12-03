"""产品启动自动迁移入口（S3-2 D1，补 S3-1 报告遗留第 1 项）。

选点理由
--------
全仓此前无任何应用代码调用 alembic：真实用户升级时，数据目录主库的
``upgrade head`` 没有执行点，只能靠部署/人工。本模块把执行点钉在网关
``lifespan`` 的第一个动作（先于既有数据门禁与一切初始化）：

* 迁移必须在任何存储/内核打开主库之前完成，否则旧形态库会被新代码
  按新形态读写，迁移失败时也无法干净回滚；
* lifespan 是桌面启动器与直接 ``uvicorn`` 两条产品路径的共同必经点，
  ``get_app()`` 构建期则会被测试/工具反复调用，不适合做有副作用的迁移。

口径（全部沿 S3-1 立规 ``docs/UPGRADE-MIGRATION-ROLLBACK.md``，不另立规）：
* 主库定位：与 ``alembic/env.py`` 相同优先级 —— ``DATABASE_URL`` 环境
  变量 > ``src.integrations.orm_models.default_database_url()``（数据根
  下 ``jarvis_ai_os.db``，数据根由 ``JARVIS_DATA_DIR`` 解析，与
  ``src/common/data_paths`` 同一口径）。
* 落后 head 时先备份后迁移：备份用既有 ``BackupManager`` 全量备份数据
  目录（§1 设施，不另造备份系统），落点在数据目录**之外**的同级
  ``backups/pre-upgrade-<旧修订>-<时间戳>/``；另存一份字节级目录快照
  作为回滚源（BackupManager 归档经 VACUUM 快照重组字节，不能保证
  §6 要求的逐文件哈希一致，故回滚源用快照、归档作持久备份件，两者
  同源同刻）。备份可读校验按 §1 四项：清单一致、每个 SQLite
  ``integrity_check=ok``、主库修订与行数与升级前快照一致、
  ``BackupManager.verify_backup`` 通过。任一不过 → 中止，不迁移。
* 迁移只走程序化 alembic API（``alembic.command.upgrade``），不 shell
  外部命令；未版本化旧数据按 §3.1 先 ``stamp 006`` 基线再 upgrade。
* 迁移后按 §4 可自动化子集验收：修订 == head、integrity ok、核心表
  行数不减少、非数据库文件哈希不变。不过 → 按 §5 判失败。
* 失败闭环（§6）：失败现场数据目录改名留存为同级
  ``<数据目录名>.failed-<时间戳>/``，快照整体还原回原位，还原后清单
  与升级前逐项哈希一致才算回滚完成；随后抛
  :class:`StartupMigrationBlocked` 中止启动，消息用人话说明已回滚、
  数据未动、备份与日志在哪。绝不带伤启动、绝不静默跳过。
* 幂等无感：已在 head → 零备份零动作放行；无库/空库（全新安装）→
  走既有初始化路径，不触发备份/回滚；非 SQLite 的 ``DATABASE_URL``
  不在本线范围（产品本地形态只有 SQLite），显式跳过并留痕。
* 并发防双迁：复用既有 ``InstanceLock``（数据目录 ``run/migration.lock``，
  与网关单实例锁不同名、互不干扰）；锁被占用 → 中止本次启动并说明
  另一启动正在迁移，绝不双写。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)

#: 未版本化旧数据对齐的基线修订（规约 §3.1，006 号既定做法）。
BASELINE_REVISION = "006"

#: §4 五类核心表（存在才核对行数）。
CORE_TABLES = (
    "rbac_users",
    "agent_sessions",
    "agent_capabilities",
    "cost_tracking",
    "audit_logs",
    "memory_items",
    "system_configurations",
    "user_preferences",
)


class StartupMigrationBlocked(RuntimeError):
    """启动迁移失败且已回滚（或备份校验不过未迁移）：拒绝启动。"""


@dataclass
class MigrationOutcome:
    action: str  # up_to_date / migrated / fresh_install / skipped_unsupported / unversioned_migrated
    from_revision: Optional[str] = None
    to_revision: Optional[str] = None
    backup_dir: Optional[str] = None
    detail: str = ""
    checks: Dict[str, bool] = field(default_factory=dict)


# ----------------------------------------------------------------------
# 路径与修订读取
# ----------------------------------------------------------------------

def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolve_main_db_path(data_dir: Path) -> Optional[Path]:
    """按 alembic/env.py 同一优先级定位主库文件；非 SQLite 返回 None。"""
    raw = (os.environ.get("DATABASE_URL") or "").strip()
    if raw:
        if not raw.startswith("sqlite:///"):
            return None
        p = raw[len("sqlite:///"):]
        if p in ("", ":memory:"):
            return None
        path = Path(p)
        return path if path.is_absolute() else (Path.cwd() / path).resolve()
    return (data_dir / "jarvis_ai_os.db").resolve()


def _sqlite_query(db: Path, q: str):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return con.execute(q).fetchall()
    finally:
        con.close()


def revision_of(db: Path) -> Optional[str]:
    try:
        rows = _sqlite_query(db, "SELECT version_num FROM alembic_version")
        return rows[0][0] if rows else None
    except sqlite3.Error:
        return None


def tables_of(db: Path) -> set:
    try:
        return {r[0] for r in _sqlite_query(
            db, "SELECT name FROM sqlite_master WHERE type='table'")}
    except sqlite3.Error:
        return set()


def integrity_ok(db: Path) -> bool:
    try:
        return _sqlite_query(db, "PRAGMA integrity_check")[0][0] == "ok"
    except sqlite3.Error:
        return False


def core_row_counts(db: Path) -> Dict[str, int]:
    tables = tables_of(db)
    out = {}
    for t in CORE_TABLES:
        if t in tables:
            try:
                out[t] = _sqlite_query(db, f"SELECT COUNT(*) FROM {t}")[0][0]
            except sqlite3.Error:
                pass
    return out


def manifest(root: Path) -> Dict[str, Dict[str, object]]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h = hashlib.sha256()
            h.update(p.read_bytes())
            out[str(p.relative_to(root))] = {
                "size": p.stat().st_size, "sha256": h.hexdigest()}
    return out


# ----------------------------------------------------------------------
# alembic 程序化调用
# ----------------------------------------------------------------------

def _alembic_config(db: Path):
    from alembic.config import Config

    root = repo_root()
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    cfg.set_main_option("sqlalchemy.url", "sqlite:///" + str(db))
    return cfg


def _head_and_chain(db: Path):
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(_alembic_config(db))
    heads = script.get_heads()
    if len(heads) != 1:
        raise RuntimeError(f"alembic 修订链 head 不唯一：{heads}")
    chain = []
    rev = script.get_revision(heads[0])
    while rev is not None:
        chain.append(rev.revision)
        rev = script.get_revision(rev.down_revision) if rev.down_revision else None
    return heads[0], chain  # chain[0]=head … chain[-1]=链首


def _run_alembic(db: Path, fn, *args) -> None:
    """env.py 以 DATABASE_URL 环境变量为最高优先级，调用期临时钉住。"""
    from alembic import command

    old = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = "sqlite:///" + str(db)
    try:
        fn(_alembic_config(db), *args)
    finally:
        if old is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = old


# ----------------------------------------------------------------------
# 备份 / 校验 / 回滚（规约 §1 / §6）
# ----------------------------------------------------------------------

def _make_backup(data_dir: Path, db: Path, from_rev: str,
                 man_before: dict, counts_before: dict,
                 log: list) -> Path:
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = data_dir.parent / "backups" / f"pre-upgrade-{from_rev}-{ts}"
    backup_dir.mkdir(parents=True, exist_ok=False)

    # 持久备份件：既有 BackupManager 全量备份（§1 指定设施）。
    from ..backup.backup_manager import BackupManager, BackupSource

    mgr = BackupManager(
        backup_dir=backup_dir,
        source_paths={BackupSource.USER_DATA: data_dir},
        exclude_names=frozenset({"run"}),
    )
    meta = mgr.create_backup(description=f"pre-upgrade from {from_rev}")
    if not mgr.verify_backup(meta.backup_id):
        raise RuntimeError("升级前备份校验失败：BackupManager.verify_backup 未通过")
    log.append(f"backup archive ok: {meta.file_path} sha256={meta.checksum}")

    # 回滚源：字节级快照（§6 哈希一致只能由字节快照保证）。
    snapshot = backup_dir / "snapshot"
    shutil.copytree(data_dir, snapshot,
                    ignore=shutil.ignore_patterns("run"))
    (backup_dir / "manifest-before.json").write_text(
        json.dumps(man_before, indent=1, ensure_ascii=False), encoding="utf-8")

    # §1 可读校验（对快照逐项核对）。
    snap_db = snapshot / db.relative_to(data_dir)
    man_snap = manifest(snapshot)
    if {k: v["sha256"] for k, v in man_snap.items()} != \
            {k: v["sha256"] for k, v in man_before.items()}:
        raise RuntimeError("升级前备份校验失败：备份清单与数据目录不一致")
    for rel in man_snap:
        f = snapshot / rel
        if f.suffix == ".db" and not integrity_ok(f):
            raise RuntimeError(f"升级前备份校验失败：{rel} integrity_check 非 ok")
    if revision_of(snap_db) != from_rev:
        raise RuntimeError("升级前备份校验失败：备份主库修订与升级前不一致")
    if core_row_counts(snap_db) != counts_before:
        raise RuntimeError("升级前备份校验失败：备份核心表行数与升级前不一致")
    log.append("backup readability checks ok (manifest/integrity/revision/rows)")
    return backup_dir


def _rollback(data_dir: Path, backup_dir: Path, man_before: dict,
              log: list) -> bool:
    """§6：现场改名留存 → 快照整体还原 → 清单哈希逐项比对。"""
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    parked = data_dir.parent / f"{data_dir.name}.failed-{ts}"
    shutil.move(str(data_dir), str(parked))
    log.append(f"failed data dir parked at {parked}")
    shutil.copytree(backup_dir / "snapshot", data_dir)
    man_after = manifest(data_dir)
    ok = {k: v["sha256"] for k, v in man_after.items()} == \
        {k: v["sha256"] for k, v in man_before.items()}
    log.append(f"rollback manifest identical: {ok}")
    return ok


# ----------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------

def ensure_data_migrated(data_dir: Path) -> MigrationOutcome:
    """启动前把主库升到 head；失败回滚并抛 StartupMigrationBlocked。"""
    data_dir = Path(data_dir).expanduser().resolve()
    db = resolve_main_db_path(data_dir)
    if db is None:
        logger.info("启动迁移跳过：DATABASE_URL 非本地 SQLite，不在本线范围")
        return MigrationOutcome(action="skipped_unsupported")
    if not db.exists():
        return MigrationOutcome(action="fresh_install",
                                detail="主库不存在，走既有初始化路径")
    tables = tables_of(db)
    if not tables - {"sqlite_sequence"}:
        return MigrationOutcome(action="fresh_install",
                                detail="主库为空，走既有初始化路径")

    head, chain = _head_and_chain(db)
    current = revision_of(db)
    unversioned = current is None
    if unversioned:
        current = BASELINE_REVISION  # §3.1：stamp 对齐后按基线起算
    if current == head and not unversioned:
        return MigrationOutcome(action="up_to_date",
                                from_revision=current, to_revision=head)
    if current not in chain:
        raise StartupMigrationBlocked(
            "数据升级已中止：数据目录的数据库版本无法识别"
            f"（当前修订 {current} 不在本程序的迁移链上，目标 {head}），"
            "可能是数据由更新版本写入或已损坏。本次没有修改任何数据。"
            f"数据目录：{data_dir}。请装回与数据匹配的程序版本，"
            "或联系支持并提供数据目录路径。")

    # 并发锁：防双进程同启双迁（复用既有单实例锁设施，独立锁名）。
    from ..common.instance_lock import (
        InstanceGuardUnavailable,
        InstanceLock,
        InstanceLockBusy,
    )

    lock = InstanceLock(data_dir, name="migration")
    try:
        lock.acquire()
    except InstanceLockBusy as exc:
        raise StartupMigrationBlocked(
            "数据升级已中止：另一个贾维斯进程正在对同一份数据执行升级，"
            "为避免两个进程同时写同一份数据，本次启动已退出。"
            "请等另一个进程启动完成后，再重新启动。"
            f"（{exc.describe()}）数据目录：{data_dir}") from exc
    except InstanceGuardUnavailable as exc:
        raise StartupMigrationBlocked(str(exc)) from exc

    log: list = [f"startup migration {current} -> {head} at {data_dir}"]
    backup_dir: Optional[Path] = None
    try:
        man_before = manifest(data_dir)
        # run/ 是锁与运行期元信息，不属于用户数据形态，不入清单比对。
        man_before = {k: v for k, v in man_before.items()
                      if not k.startswith("run/") and not k.startswith("run\\")}
        counts_before = core_row_counts(db)
        backup_dir = _make_backup(data_dir, db, current, man_before,
                                  counts_before, log)
        log_path = backup_dir / "migration.log"

        from alembic import command

        try:
            if unversioned:
                _run_alembic(db, command.stamp, BASELINE_REVISION)
                log.append(f"stamped baseline {BASELINE_REVISION} (unversioned)")
            _run_alembic(db, command.upgrade, "head")
        except Exception as exc:  # noqa: BLE001 - 迁移失败即回滚
            log.append(f"migration FAILED: {exc!r}")
            ok = _rollback(data_dir, backup_dir, man_before, log)
            log_path.write_text("\n".join(log), encoding="utf-8")
            raise StartupMigrationBlocked(
                "数据升级失败，已自动回滚到升级前的状态，你的数据没有被改动，"
                "本次启动已中止。请重新启动试一次；若仍失败，请联系支持并提供"
                f"日志：{log_path}。升级前备份在：{backup_dir}；"
                f"失败现场已留存备查。数据目录：{data_dir}。"
                f"（回滚校验：{'通过，文件与升级前逐项一致' if ok else '未完全一致，请勿再启动并联系支持'}）"
            ) from exc

        # §4 可自动化子集验收。
        checks = {
            "revision_is_head": revision_of(db) == head,
            "integrity_ok": integrity_ok(db),
            "row_counts_preserved": all(
                core_row_counts(db).get(t, -1) >= n
                for t, n in counts_before.items()),
            "non_db_files_unchanged": all(
                manifest(data_dir).get(k, {}).get("sha256") == v["sha256"]
                for k, v in man_before.items() if not k.endswith(".db")),
        }
        log.append(f"post-migration checks: {checks}")
        log_path.write_text("\n".join(log), encoding="utf-8")
        if not all(checks.values()):
            _rollback(data_dir, backup_dir, man_before, log)
            log_path.write_text("\n".join(log), encoding="utf-8")
            raise StartupMigrationBlocked(
                "数据升级后的检查没有通过，已自动回滚到升级前的状态，"
                "你的数据没有被改动，本次启动已中止。"
                f"请联系支持并提供日志：{log_path}。数据目录：{data_dir}。")
        logger.info("启动迁移完成：%s -> %s（备份 %s）", current, head, backup_dir)
        return MigrationOutcome(
            action="unversioned_migrated" if unversioned else "migrated",
            from_revision=current, to_revision=head,
            backup_dir=str(backup_dir), checks=checks)
    finally:
        lock.release()
