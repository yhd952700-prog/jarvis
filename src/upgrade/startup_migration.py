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
* 缺 ``[migrations]`` extra（alembic 未装）诚实降级：alembic 是可选
  依赖，只在真需迁移时才需要。缺失时静态解析 ``alembic/versions``
  的修订链定 head（不执行迁移脚本）：已在 head → WARNING 留痕后
  正常启动（不冒充迁移成功）；落后/未版本化/链解析不出 → 抛
  :class:`StartupMigrationBlocked` 人话报错并给安装提示，数据未动、
  不建备份、绝不带伤启动。绝不裸抛 ``ModuleNotFoundError``。
"""

from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import shutil
import sqlite3
from dataclasses import dataclass, field

from src.common.atomic_write import atomic_write_text, read_bounded_text
from src.common.data_paths import repo_root
from src.common.sqlite_connection import connect_sqlite_readonly
from src.common.migration_value import (
    outcome_action, outcome_checks, path_or_none, revision_or_none,
    sqlite_url_for_path, sqlite_url_refused)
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

    def __post_init__(self):
        self.action = outcome_action(self.action)
        self.from_revision = revision_or_none(self.from_revision)
        self.to_revision = revision_or_none(self.to_revision)
        self.backup_dir = path_or_none(self.backup_dir)
        self.detail = self.detail if isinstance(self.detail, str) else ""
        self.checks = outcome_checks(self.checks)


# ----------------------------------------------------------------------
# 路径与修订读取
# ----------------------------------------------------------------------


def resolve_main_db_path(data_dir: Path) -> Optional[Path]:
    """按 alembic/env.py 同一优先级定位主库文件；非 SQLite 返回 None。"""
    # Only OWS padding is stripped: a shadow-blank (NBSP) prefix
    # silently read as a local SQLite URL, an uppercase scheme
    # silently skipped migration as "unsupported", and a fragment
    # rode into the filename (migration-check-d).
    raw = (os.environ.get("DATABASE_URL") or "").strip(" \t")
    if raw:
        # Judgement delegates to migration_value: a query such as
        # ?mode=ro was silently discarded and the read-only URL
        # would be written (alembic-check).
        if sqlite_url_refused(raw) \
                or not raw.lower().startswith("sqlite:///"):
            return None
        p = raw[len("sqlite:///"):]
        path = Path(p)
        return path if path.is_absolute() else (Path.cwd() / path).resolve()
    judged = path_or_none(data_dir)
    if judged is None:
        return None
    return (Path(judged) / "jarvis_ai_os.db").resolve()


def _sqlite_query(db: Path, q: str):
    # Readonly entry quotes the path: an unquoted ?/# in a DB
    # filename opened a different (new empty) file than the one named.
    con = connect_sqlite_readonly(db)
    try:
        return con.execute(q).fetchall()
    finally:
        con.close()


def revision_of(db: Path) -> Optional[str]:
    if path_or_none(db) is None:
        return None
    try:
        rows = _sqlite_query(db, "SELECT version_num FROM alembic_version")
        if len(rows) != 1:
            return None
        return revision_or_none(rows[0][0])
    except sqlite3.Error:
        return None


def _tables_or_none(db: Path) -> Optional[set]:
    """Table names, or None when the file cannot be read as SQLite.

    A corrupt main DB read as an empty table set and startup
    proceeded as ``fresh_install`` wounded (alembic-check);
    unreadable must never read as empty.
    """
    if path_or_none(db) is None:
        return None
    try:
        return {r[0] for r in _sqlite_query(
            db, "SELECT name FROM sqlite_master WHERE type='table'")
            if type(r[0]) is str}
    except sqlite3.Error:
        return None


def tables_of(db: Path) -> set:
    return _tables_or_none(db) or set()


def _version_object_kind(db: Path) -> Optional[str]:
    """sqlite_master kind of the alembic_version object, if any.

    Only a real table is a version table: a view posing as one
    read a revision and alembic would then collide creating the
    table (alembic-check).
    """
    try:
        rows = _sqlite_query(
            db, "SELECT type FROM sqlite_master "
                "WHERE lower(name) = 'alembic_version'")
    except sqlite3.Error:
        return "unreadable"
    if not rows:
        return None
    if len(rows) != 1:
        return "ambiguous"
    return rows[0][0] if type(rows[0][0]) is str else "ambiguous"


def integrity_ok(db: Path) -> bool:
    try:
        rows = _sqlite_query(db, "PRAGMA integrity_check")
        return bool(rows) and rows[0][0] == "ok"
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


def _is_db_file_group(rel: str) -> bool:
    """SQLite 主库及其 WAL/journal 旁文件同属数据库文件组。

    WAL 模式旧库迁移时 ``.db-wal``/``.db-shm`` 必然随迁移变化
    （checkpoint/重建），把它们当「非 DB 文件」逐字节比对会让
    post-migration 检查恒假、整单回滚（CI wal_unversioned 红）。
    """
    lower = rel.lower()
    if lower.endswith((".db", ".sqlite", ".sqlite3")):
        return True
    for suffix in ("-wal", "-shm", "-journal"):
        if lower.endswith(suffix) and lower[: -len(suffix)].endswith(
                (".db", ".sqlite", ".sqlite3")):
            return True
    return False


def manifest(root: Path) -> Dict[str, Dict[str, object]]:
    judged = path_or_none(root)
    if judged is None:
        raise ValueError("manifest root must be a path")
    root = Path(judged)
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            continue
        if p.is_file():
            with open(p, "rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            out[str(p.relative_to(root))] = {
                "size": p.stat().st_size, "sha256": digest}
    return out


# ----------------------------------------------------------------------
# alembic 程序化调用
# ----------------------------------------------------------------------

def _alembic_config(db: Path):
    from alembic.config import Config

    root = repo_root()
    cfg = Config(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "alembic"))
    # Quoted write URL: ?/#/% in the data path must name the same
    # file revision_of checked, never a query/fragment neighbour.
    url = sqlite_url_for_path(str(db))
    if url is None:
        raise RuntimeError("alembic target path is not judgeable")
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def _head_and_chain(db: Path):
    # 连 command 一起探：只探 script/config 时，command 子模块损坏会在
    # 备份之后才裸抛；提前探，缺失一律在动数据之前被降级路径接住。
    # 用 import_module 而非 from-import：repo 根 alembic/ 命名空间包会
    # 让 from-import 抛普通 ImportError，import_module 抛
    # ModuleNotFoundError（name=alembic.command），降级路径只接后者。
    import importlib

    importlib.import_module("alembic.command")
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(_alembic_config(db))
    heads = script.get_heads()
    if len(heads) != 1 or revision_or_none(heads[0]) is None:
        raise RuntimeError(f"alembic 修订链 head 不唯一：{heads}")
    chain = []
    rev = script.get_revision(heads[0])
    while rev is not None:
        if revision_or_none(rev.revision) is None \
                or rev.revision in chain:
            raise RuntimeError("alembic 修订链形态无法判定")
        chain.append(rev.revision)
        down = rev.down_revision
        if down is None:
            break
        # A merge (tuple) or shadow down_revision is not a linear
        # chain this entry can judge; never crash or guess.
        if revision_or_none(down) is None:
            raise RuntimeError("alembic 修订链形态无法判定")
        rev = script.get_revision(down)
    return heads[0], chain  # chain[0]=head … chain[-1]=链首


def _static_head_and_chain(versions_dir: Optional[Path] = None):
    """无 alembic 时静态解析修订链：只读 ``revision``/``down_revision``
    字面量（ast，不执行迁移脚本）。解析不出唯一线性链返回 None，
    调用方按 fail-closed 处理，绝不猜 head。"""
    versions = versions_dir or (repo_root() / "alembic" / "versions")
    down_of: Dict[str, Optional[str]] = {}
    try:
        files = sorted(f for f in versions.glob("*.py")
                       if f.name != "__init__.py")
    except OSError:
        return None
    if not files or len(files) > 10000:
        return None
    for f in files:
        try:
            if f.is_symlink() or f.stat().st_size > 1024 * 1024:
                return None
            tree = ast.parse(read_bounded_text(f, 1024 * 1024))
        except (OSError, SyntaxError, UnicodeDecodeError):
            return None
        rev = down = _sentinel = object()
        seen_targets = set()
        for node in tree.body:
            target = None
            value = None
            if isinstance(node, ast.AnnAssign) and isinstance(
                    node.target, ast.Name):
                target, value = node.target.id, node.value
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                target, value = node.targets[0].id, node.value
            if target not in ("revision", "down_revision",
                              "branch_labels", "depends_on") \
                    or value is None:
                continue
            # Duplicate assignment last-wins and a non-None
            # depends_on/branch_labels were silently ignored, so
            # the static chain guessed a head alembic would not
            # use (alembic-check). Neither shape is guessed.
            if target in seen_targets:
                return None
            seen_targets.add(target)
            try:
                literal = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                return None
            if target in ("branch_labels", "depends_on"):
                if literal is not None:
                    return None
            elif target == "revision":
                rev = literal
            else:
                down = literal
        if revision_or_none(rev) is None or rev in down_of:
            return None
        if down is _sentinel or not (down is None
                                     or revision_or_none(down) is not None):
            return None  # 缺声明/分支合并（tuple）等形态不猜
        down_of[rev] = down
    referenced = {d for d in down_of.values() if d is not None}
    heads = [r for r in down_of if r not in referenced]
    if len(heads) != 1:
        return None
    chain = []
    seen = set()
    cur: Optional[str] = heads[0]
    while cur is not None:
        if cur in seen or cur not in down_of:
            return None
        seen.add(cur)
        chain.append(cur)
        cur = down_of[cur]
    if len(chain) != len(down_of):
        return None  # 有游离修订，链不完整
    return heads[0], chain


def _run_alembic(db: Path, fn, *args) -> None:
    """env.py 以 DATABASE_URL 环境变量为最高优先级，调用期临时钉住。"""

    url = sqlite_url_for_path(str(db))
    if url is None:
        raise RuntimeError("alembic target path is not judgeable")
    old = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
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
                 log: list, snap_revision: Optional[str] = ...) -> Path:  # type: ignore[assignment]
    # snap_revision: revision the snapshot DB must read back as.
    # Unversioned legacy data has no alembic_version at all, so the
    # snapshot must read None -- comparing it to the 006 baseline it
    # will be stamped with made every unversioned upgrade fail the
    # backup check before migrating (old-data compat, 2026-12-31).
    if snap_revision is ...:
        snap_revision = from_rev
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
    atomic_write_text(
        backup_dir / "manifest-before.json",
        json.dumps(man_before, indent=1, ensure_ascii=False))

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
    if revision_of(snap_db) != snap_revision:
        raise RuntimeError("升级前备份校验失败：备份主库修订与升级前不一致")
    if core_row_counts(snap_db) != counts_before:
        raise RuntimeError("升级前备份校验失败：备份核心表行数与升级前不一致")
    log.append("backup readability checks ok (manifest/integrity/revision/rows)")
    return backup_dir


def _rollback(data_dir: Path, backup_dir: Path, man_before: dict,
              log: list) -> bool:
    """§6：现场改名留存 → 快照整体还原 → 清单哈希逐项比对。"""
    if not (backup_dir / "snapshot").is_dir():
        log.append("rollback aborted: snapshot missing, data untouched")
        return False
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

def _reconcile_legacy_orm_schema(db: Path, log: list) -> bool:
    """Old-data reconciliation for unversioned legacy DBs.

    Stamping 006 assumes the 001-006 schema, but a legacy DB created
    by an older build may predate tables/columns added in 003-005;
    stamp+upgrade then claimed head with those ORM tables missing
    (verified 2026-12-31: 003-shape DB missing 37 head tables).
    Additive only: create missing ORM tables (checkfirst) and add
    missing nullable/defaulted ORM columns. Existing rows/columns
    are never altered or dropped. Returns True when every ORM
    table/column is present afterwards; a NOT NULL column without
    a literal default cannot be added safely and reports False so
    the caller rolls back instead of claiming a complete schema.
    """
    from sqlalchemy import create_engine, inspect

    from ..integrations.orm_models import Base

    url = sqlite_url_for_path(str(db))
    if url is None:
        return False
    from src.common.sqlite_connection import sqlalchemy_sqlite_engine_kwargs
    engine = create_engine(
        url, **sqlalchemy_sqlite_engine_kwargs(url))
    try:
        before = set(inspect(engine).get_table_names())
        Base.metadata.create_all(engine, checkfirst=True)
        created = sorted(set(Base.metadata.tables) - before)
        if created:
            log.append(f"legacy reconcile created ORM tables: {created}")
        added, unaddable = [], []
        insp = inspect(engine)
        with engine.begin() as conn:
            for table in Base.metadata.sorted_tables:
                have = {c["name"] for c in insp.get_columns(table.name)}
                for col in table.columns:
                    if col.name in have:
                        continue
                    default = getattr(col.default, "arg", None)
                    if col.nullable:
                        ddl_default = ""
                    elif isinstance(default, bool):
                        ddl_default = f" DEFAULT {int(default)}"
                    elif isinstance(default, (int, float)):
                        ddl_default = f" DEFAULT {default!r}"
                    elif isinstance(default, str):
                        ddl_default = " DEFAULT '" + default.replace(
                            "'", "''") + "'"
                    else:
                        unaddable.append(f"{table.name}.{col.name}")
                        continue
                    coltype = col.type.compile(dialect=engine.dialect)
                    conn.exec_driver_sql(
                        f'ALTER TABLE "{table.name}" ADD COLUMN '
                        f'"{col.name}" {coltype}{ddl_default}')
                    added.append(f"{table.name}.{col.name}")
        if added:
            log.append(f"legacy reconcile added ORM columns: {added}")
        if unaddable:
            log.append(f"legacy reconcile unaddable columns: {unaddable}")
            return False
        insp = inspect(engine)
        return all(
            {c.name for c in t.columns}
            <= {c["name"] for c in insp.get_columns(t.name)}
            for t in Base.metadata.sorted_tables)
    finally:
        engine.dispose()


def ensure_data_migrated(data_dir: Path) -> MigrationOutcome:
    """启动前把主库升到 head；失败回滚并抛 StartupMigrationBlocked。"""
    judged_dir = path_or_none(data_dir)
    if judged_dir is None:
        raise StartupMigrationBlocked(
            "数据升级已中止：数据目录无效，本次没有修改任何数据。")
    data_dir = Path(judged_dir).expanduser().resolve()
    db = resolve_main_db_path(data_dir)
    if db is None:
        # A malformed sqlite DATABASE_URL is not "unsupported":
        # skipping would start wounded on an old schema, and a
        # discarded ?mode=ro would be written (alembic-check).
        raw_url = os.environ.get("DATABASE_URL") or ""
        if raw_url.strip(" \t") and sqlite_url_refused(raw_url):
            raise StartupMigrationBlocked(
                "数据升级已中止：DATABASE_URL 不是可判定的本地 "
                "SQLite 文件地址，本次没有修改任何数据。"
                f"数据目录：{data_dir}。请修正 DATABASE_URL 后重试，"
                "不要删除或手动改动数据目录。")
        logger.info("启动迁移跳过：DATABASE_URL 非本地 SQLite，不在本线范围")
        return MigrationOutcome(action="skipped_unsupported")
    if not db.exists():
        return MigrationOutcome(action="fresh_install",
                                detail="主库不存在，走既有初始化路径")
    if not db.is_file():
        raise StartupMigrationBlocked(
            "数据升级已中止：主库路径不是普通文件，无法确认现有"
            "数据形态，为避免带伤启动，本次启动已退出。"
            f"本次没有修改任何数据。数据目录：{data_dir}。")
    tables = _tables_or_none(db)
    if tables is None:
        raise StartupMigrationBlocked(
            "数据升级已中止：主库无法按 SQLite 读取（可能已损坏），"
            "为避免带伤启动或覆盖现有数据，本次启动已退出。"
            f"本次没有修改任何数据。数据目录：{data_dir}。"
            "请从备份恢复或联系支持，不要删除数据目录。")
    if not tables - {"sqlite_sequence"}:
        return MigrationOutcome(action="fresh_install",
                                detail="主库为空，走既有初始化路径")
    if not integrity_ok(db):
        raise StartupMigrationBlocked(
            "数据升级已中止：主库完整性检查未通过（可能已损坏），"
            "为避免带伤启动，本次启动已退出。"
            f"本次没有修改任何数据。数据目录：{data_dir}。"
            "请从备份恢复或联系支持，不要删除数据目录。")

    # alembic 是 [migrations] 可选 extra：缺失时不裸抛。先静态定链，
    # 已在 head 降级放行（留痕），真需迁移才诚实报错中止（见模块头）。
    alembic_missing: Optional[ModuleNotFoundError] = None
    try:
        head, chain = _head_and_chain(db)
    except ModuleNotFoundError as exc:
        alembic_missing = exc
        static = _static_head_and_chain()
        if static is None:
            raise StartupMigrationBlocked(
                "数据升级已中止：本机缺少数据库迁移组件（alembic，"
                "[migrations] extra 未安装），且无法确认现有数据是否"
                "已是最新形态，为避免带伤启动，本次启动已退出。"
                "本次没有修改任何数据，也没有做备份。"
                f"数据目录：{data_dir}。请安装迁移组件后重试"
                "（开发/源码环境：pip install -e \".[migrations]\"；"
                "安装版请重装或修复为含迁移组件的完整版本），"
                "不要删除或手动改动数据目录。"
            ) from exc
        head, chain = static
    except Exception as exc:  # broken chain/config: fail closed
        raise StartupMigrationBlocked(
            "数据升级已中止：迁移链无法判定，为避免带伤启动，"
            "本次启动已退出。本次没有修改任何数据。"
            f"数据目录：{data_dir}。请重装或修复为完整版本后重试。"
        ) from exc
    current = revision_of(db)
    version_kind = _version_object_kind(db)
    # Only a DB with no alembic_version object at all is
    # unversioned legacy data. A garbage/multi-row/empty version
    # table (or a view posing as one) read as unversioned and
    # would be stamped 006, destroying its version state
    # (alembic-check).
    if version_kind is not None and version_kind != "table":
        raise StartupMigrationBlocked(
            "数据升级已中止：主库的版本记录形态无法判定，"
            "为避免覆盖现有版本状态，本次启动已退出。"
            f"本次没有修改任何数据。数据目录：{data_dir}。"
            "请从备份恢复或联系支持，不要删除数据目录。")
    if version_kind == "table" and current is None:
        raise StartupMigrationBlocked(
            "数据升级已中止：主库的版本记录无法识别（可能已"
            "损坏或由更新版本写入），为避免覆盖现有版本状态，"
            "本次启动已退出。本次没有修改任何数据。"
            f"数据目录：{data_dir}。请装回与数据匹配的程序版本，"
            "或从备份恢复，不要删除数据目录。")
    unversioned = current is None
    if unversioned:
        current = BASELINE_REVISION  # §3.1：stamp 对齐后按基线起算
    if current == head and not unversioned:
        if alembic_missing is not None:
            logger.warning(
                "启动迁移降级：迁移组件 alembic 未安装（%s），但数据"
                "已在最新修订 %s、无需迁移，正常启动；下次需要升级"
                "数据前请先安装 [migrations] extra"
                "（pip install -e \".[migrations]\"）。",
                alembic_missing.name or "alembic", head)
            return MigrationOutcome(
                action="up_to_date", from_revision=current,
                to_revision=head,
                detail="alembic 未安装，静态核对已在 head，未执行迁移")
        return MigrationOutcome(action="up_to_date",
                                from_revision=current, to_revision=head)
    if current not in chain:
        raise StartupMigrationBlocked(
            "数据升级已中止：数据目录的数据库版本无法识别"
            f"（当前修订 {current} 不在本程序的迁移链上，目标 {head}），"
            "可能是数据由更新版本写入或已损坏。本次没有修改任何数据。"
            f"数据目录：{data_dir}。请装回与数据匹配的程序版本，"
            "或联系支持并提供数据目录路径。")
    if alembic_missing is not None:
        raise StartupMigrationBlocked(
            "数据升级已中止：你的数据需要从修订 "
            f"{'未版本化（按基线 ' + current + ' 起算）' if unversioned else current} "
            f"升级到 {head}，但本机缺少数据库迁移组件（alembic，"
            "[migrations] extra 未安装），无法执行升级；为避免用新程序"
            "直接读写旧形态数据，本次启动已退出。本次没有修改任何"
            "数据，也没有做备份，数据仍是升级前的原样。"
            f"数据目录：{data_dir}。请安装迁移组件后重新启动，程序会"
            "自动先备份再升级（开发/源码环境："
            "pip install -e \".[migrations]\"；安装版请重装或修复为"
            "含迁移组件的完整版本），不要删除或手动改动数据目录。"
        ) from alembic_missing
    # Backup/rollback cover the data directory only. An external
    # DATABASE_URL database crashed backup on relative_to and
    # could never be rolled back (alembic-check); migrating it
    # is refused before any write. Already-at-head external
    # databases returned above and keep working.
    try:
        db.resolve().relative_to(data_dir)
    except ValueError:
        raise StartupMigrationBlocked(
            "数据升级已中止：主库不在数据目录内，升级前备份与"
            "失败回滚无法覆盖它，为避免无法回滚的升级，本次"
            "启动已退出。本次没有修改任何数据。"
            f"数据目录：{data_dir}。请把主库放回数据目录，"
            "或先手动备份后用迁移工具升级。")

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
        try:
            backup_dir = _make_backup(
                data_dir, db, current, man_before, counts_before, log,
                snap_revision=None if unversioned else current)
        except Exception as exc:  # backup failed: never migrate
            raise StartupMigrationBlocked(
                "数据升级已中止：升级前备份或备份校验没有通过，"
                "为避免无法回滚的升级，本次启动已退出。"
                f"本次没有修改你的数据。数据目录：{data_dir}。"
                "请检查磁盘空间后重新启动。") from exc
        log_path = backup_dir / "migration.log"

        try:
            from alembic import command

            if unversioned:
                _run_alembic(db, command.stamp, BASELINE_REVISION)
                log.append(f"stamped baseline {BASELINE_REVISION} (unversioned)")
            _run_alembic(db, command.upgrade, "head")
            orm_complete = True
            if unversioned:
                orm_complete = _reconcile_legacy_orm_schema(db, log)
        except Exception as exc:  # noqa: BLE001 - 迁移失败即回滚
            log.append(f"migration FAILED: {exc!r}")
            ok = _rollback(data_dir, backup_dir, man_before, log)
            atomic_write_text(log_path, "\n".join(log))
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
            "legacy_orm_schema_complete": orm_complete,
            "non_db_files_unchanged": all(
                manifest(data_dir).get(k, {}).get("sha256") == v["sha256"]
                for k, v in man_before.items()
                if not _is_db_file_group(k)),
        }
        log.append(f"post-migration checks: {checks}")
        atomic_write_text(log_path, "\n".join(log))
        if not all(checks.values()):
            _rollback(data_dir, backup_dir, man_before, log)
            atomic_write_text(log_path, "\n".join(log))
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
