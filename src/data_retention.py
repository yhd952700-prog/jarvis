"""四类数据自动清理（R5-24a）。

背景：对话、知识、工作流、简报四类数据此前没有任何自动清理（约
105 MB/年，无上限）。本模块提供按保留期删除过期数据的唯一入口，
由每日作业 ``jarvis.retention.daily``（见 ``src/tasks/local_handlers.py``）
在本地时间 03:30 调用。

保留期是配置，不是写死的口径（R5-24a 的保留期多长待主线裁定）：
环境变量 ``JARVIS_RETENTION_*_DAYS``（默认各 365 天）与
``JARVIS_RETENTION_ENABLED``（默认开）控制；实现读到的配置与实际
删除口径由 ``tests/test_data_retention.py`` 逐项核对（配置与实现一致）。

安全边界（写死，不可配置）：
* 缺文件时跳过，绝不为清理而创建空库（各 Store 都是懒创建）。
* 每类每轮最多删 ``JARVIS_RETENTION_MAX_DELETE``（默认 10000）条，
  删不完留待次日，不一次清空。
* 保留期必须 >= 1 天；0 天或负数直接报 ValueError，绝不全删。
* 企业知识库（knowledge_enterprise.sqlite3）只硬删已经软删
  （status='deleted'）且 deleted_at 过期的文档；**活跃的企业文档是
  人工整理的资料，不是日志，绝不按年龄自动删除**。
* 工作流只删过期运行（runs/steps/approvals），定义/计划/触发器不动。
* 简报 runs.jsonl 里日期解析失败的行一律保留，只删日期明确过期的行。
* 对话 FTS 与正文同一口径清理（沿用 ConversationStore.clear() 的
  ``DELETE FROM conversation_fts WHERE rowid IN (SELECT seq ...)`` 写法）。

注意：备份保留口径是 ``src/backup/auto_backup.py`` 的
``AUTO_BACKUP_RETENTION_DAYS = 7`` / ``AUTO_BACKUP_MAX_BACKUPS = 7``
（7 天/7 份双上限），与本模块的用户数据保留期无关，绝不混用。
（旧注释引用的 ``BackupConfig`` 类不存在，Wave 5 卫生①已订正。）

保留判定（环境配置校验与报错文案、四类 cutoff、简报文件/runs
过期分类）唯一权威是 TypeScript 核心
``sidecar/src/data-retention.ts``（双引擎第十六批 A，Hermes
bounded-memory 保留判定形态）；Python 判定已删除，本模块只做
适配：环境/路径形状提取、SQLite 删除、文件删除与每日排程留
Python 单一真相。sidecar 不可用 fail-closed：每日作业抛错重试，
一条不删，绝不伪造判定。
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.atomic_write import atomic_write_text, exclusive_file_lock
from src.common.retention_value import (
    cutoff_epoch_or_none,
    cutoff_text_or_none,
    index_list_or_none,
    max_delete_or_none,
)

logger = logging.getLogger(__name__)

#: 默认保留期（天）：四类统一 365 天，待主线裁定后改环境变量即可。
DEFAULT_RETENTION_DAYS = 365
#: 每类每轮删除上限（条/文件/行），删不完留待次日。
DEFAULT_MAX_DELETE = 10_000

ENV_ENABLED = "JARVIS_RETENTION_ENABLED"
ENV_CONVERSATION_DAYS = "JARVIS_RETENTION_CONVERSATION_DAYS"
ENV_KNOWLEDGE_DAYS = "JARVIS_RETENTION_KNOWLEDGE_DAYS"
ENV_WORKFLOW_DAYS = "JARVIS_RETENTION_WORKFLOW_DAYS"
ENV_BRIEF_DAYS = "JARVIS_RETENTION_BRIEF_DAYS"
ENV_MAX_DELETE = "JARVIS_RETENTION_MAX_DELETE"

#: 各 Store 认的环境变量（与 Store 本身的解析口径一致）。
CONVERSATION_DB_ENV = "CONVERSATION_DB_PATH"
KNOWLEDGE_DB_ENV = "JARVIS_KNOWLEDGE_DB"
KNOWLEDGE_ENTERPRISE_DB_ENV = "JARVIS_KNOWLEDGE_ENTERPRISE_DB"
WORKFLOW_DB_ENV = "JARVIS_WORKFLOW_DB"
BRIEF_DIR_ENV = "JARVIS_MORNING_BRIEF_DIR"


def _core_call(method, params, client=None, space_id=None):
    """Call the TS retention core; refusal maps to the old error shape.

    ``invalid_settings`` keeps the historical ValueError surface
    (exact message from the core); ``plan_overflow`` keeps the
    historical OverflowError surface of an out-of-range cutoff.
    Transport failure propagates (fail closed, nothing deleted).
    """
    from src.dual_engine.data_retention import (
        DataRetentionRefusalError,
        default_client,
        envelope_space_id,
    )

    core = client if client is not None else default_client()
    try:
        return core.call(method, envelope_space_id(space_id), params)
    except DataRetentionRefusalError as exc:
        if exc.reason == "invalid_settings":
            raise ValueError(str(exc)) from exc
        if exc.reason == "plan_overflow":
            raise OverflowError(str(exc)) from exc
        raise


def retention_settings(client=None, space_id=None) -> dict[str, Any]:
    """读当前环境的保留配置（判定在 TS 核心，环境形状提取在此）。

    Day/cap values cross back as decimal strings (exact int shape);
    converting them here is shape conversion, not judgement.
    Sidecar unavailable raises — the daily job fails and retries,
    nothing is deleted on a fabricated verdict.
    """
    env = {
        name: os.environ.get(name)
        for name in (
            ENV_ENABLED,
            ENV_CONVERSATION_DAYS,
            ENV_KNOWLEDGE_DAYS,
            ENV_WORKFLOW_DAYS,
            ENV_BRIEF_DAYS,
            ENV_MAX_DELETE,
        )
    }
    verdict = _core_call("settings", {"env": env}, client, space_id)
    if not isinstance(verdict, dict) \
            or not isinstance(verdict.get("enabled"), bool):
        raise ValueError("retention settings verdict shape invalid")
    out = {"enabled": verdict["enabled"]}
    for key in ("conversation_days", "knowledge_days", "workflow_days",
                "brief_days", "max_delete"):
        raw = verdict.get(key)
        # Day/cap values cross back as decimal strings; anything
        # else (bool/float/garbage) is a garbled verdict.
        if isinstance(raw, bool) or not isinstance(raw, (int, str)):
            raise ValueError("retention settings verdict shape invalid")
        try:
            out[key] = int(raw)
        except (TypeError, ValueError):
            raise ValueError(
                "retention settings verdict shape invalid") from None
    if max_delete_or_none(out["max_delete"]) is None or any(
            not 1 <= out[k] <= 36500 for k in out if k.endswith("_days")):
        raise ValueError("retention settings verdict shape invalid")
    return out


def _resolve(data_dir: Path, env_var: str, filename: str) -> Path:
    raw = (os.environ.get(env_var) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return Path(data_dir) / filename


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=30)
    # 清理跑在网关写库的同时：等锁 30 秒，不把 database is locked 抛给作业。
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = ? AND type IN ('table', 'virtual')",
        (name,),
    ).fetchone()
    return row is not None


def _in_placeholders(n: int) -> str:
    return ",".join("?" * n)


def _judge_prune(db_path, cutoff, max_delete, *, text_cutoff=False):
    """Shape judgement before any deletion (retention-check).

    ``max_delete=-1`` reached SQLite as ``LIMIT -1`` (unlimited)
    and an infinite cutoff deleted future rows; garbage shapes
    raise ValueError and delete nothing.
    """
    cap = max_delete_or_none(max_delete)
    judged_cutoff = (cutoff_text_or_none(cutoff) if text_cutoff
                     else cutoff_epoch_or_none(cutoff))
    if cap is None or judged_cutoff is None:
        raise ValueError("retention prune shape invalid")
    if not isinstance(db_path, (str, os.PathLike)):
        raise ValueError("retention prune path shape invalid")
    path = Path(db_path)
    if path.exists() and not path.is_file():
        raise ValueError("retention prune path is not a file")
    return path, judged_cutoff, cap


# ------------------------------------------------------------------ #
# 对话：conversation_store.db（created_at REAL epoch 秒）
# ------------------------------------------------------------------ #
def prune_conversations(
    db_path: Path, cutoff_epoch: float, max_delete: int = DEFAULT_MAX_DELETE
) -> Dict[str, Any]:
    """删 created_at 早于 cutoff 的对话轮次（含 FTS；孤儿摘要/标题同清）。"""
    db_path, cutoff_epoch, max_delete = _judge_prune(
        db_path, cutoff_epoch, max_delete)
    if not Path(db_path).exists():
        return {"skipped": True, "turns": 0, "fts": 0, "summaries": 0, "titles": 0}
    conn = _connect(Path(db_path))
    try:
        if not _table_exists(conn, "conversation_turns"):
            return {"skipped": True, "turns": 0, "fts": 0, "summaries": 0, "titles": 0}
        seqs = [
            row[0]
            for row in conn.execute(
                "SELECT seq FROM conversation_turns WHERE created_at < ? "
                "ORDER BY seq LIMIT ?",
                (cutoff_epoch, max_delete),
            ).fetchall()
        ]
        if not seqs:
            return {"skipped": False, "turns": 0, "fts": 0, "summaries": 0, "titles": 0}
        principals = [
            row[0]
            for row in conn.execute(
                f"SELECT DISTINCT principal_id FROM conversation_turns "
                f"WHERE seq IN ({_in_placeholders(len(seqs))})",
                seqs,
            ).fetchall()
        ]
        fts_deleted = 0
        if _table_exists(conn, "conversation_fts"):
            cur = conn.execute(
                f"DELETE FROM conversation_fts WHERE rowid IN "
                f"({_in_placeholders(len(seqs))})",
                seqs,
            )
            fts_deleted = cur.rowcount or 0
        cur = conn.execute(
            f"DELETE FROM conversation_turns WHERE seq IN "
            f"({_in_placeholders(len(seqs))})",
            seqs,
        )
        turns_deleted = cur.rowcount or 0
        summaries_deleted = 0
        titles_deleted = 0
        for principal in principals:
            remaining = conn.execute(
                "SELECT 1 FROM conversation_turns WHERE principal_id = ? LIMIT 1",
                (principal,),
            ).fetchone()
            if remaining is not None:
                continue
            if _table_exists(conn, "conversation_summaries"):
                cur = conn.execute(
                    "DELETE FROM conversation_summaries WHERE principal_id = ?",
                    (principal,),
                )
                summaries_deleted += cur.rowcount or 0
            if _table_exists(conn, "conversation_session_titles"):
                cur = conn.execute(
                    "DELETE FROM conversation_session_titles WHERE principal_id = ?",
                    (principal,),
                )
                titles_deleted += cur.rowcount or 0
            # ChatSession 实体随历史清理（消息全删不留空壳）。
            if _table_exists(conn, "chat_sessions"):
                conn.execute(
                    "DELETE FROM chat_sessions WHERE session_id = ?",
                    (principal,),
                )
        conn.commit()
        return {
            "skipped": False,
            "turns": turns_deleted,
            "fts": fts_deleted,
            "summaries": summaries_deleted,
            "titles": titles_deleted,
        }
    finally:
        conn.close()


# ------------------------------------------------------------------ #
# 知识：knowledge_vectors.sqlite3 + knowledge_enterprise.sqlite3
# ------------------------------------------------------------------ #
def prune_knowledge_vectors(
    db_path: Path, cutoff_text: str, max_delete: int = DEFAULT_MAX_DELETE
) -> Dict[str, Any]:
    """删 updated_at 早于 cutoff 的向量块（含 FTS；无块剩余的文档去哈希行）。

    ``updated_at`` 是 ``datetime('now')`` 文本（UTC ``YYYY-MM-DD HH:MM:SS``），
    字典序比较即时间比较；块被重新索引即刷新 updated_at，不会被误删。
    """
    db_path, cutoff_text, max_delete = _judge_prune(
        db_path, cutoff_text, max_delete, text_cutoff=True)
    if not Path(db_path).exists():
        return {"skipped": True, "chunks": 0, "fts": 0, "hashes": 0}
    conn = _connect(Path(db_path))
    try:
        if not _table_exists(conn, "knowledge_vectors"):
            return {"skipped": True, "chunks": 0, "fts": 0, "hashes": 0}
        doc_ids = [
            row[0]
            for row in conn.execute(
                "SELECT doc_id FROM knowledge_vectors WHERE updated_at < ? "
                "ORDER BY updated_at LIMIT ?",
                (cutoff_text, max_delete),
            ).fetchall()
        ]
        chunks_deleted = 0
        fts_deleted = 0
        if doc_ids:
            if _table_exists(conn, "knowledge_fts"):
                cur = conn.execute(
                    f"DELETE FROM knowledge_fts WHERE chunk_id IN "
                    f"({_in_placeholders(len(doc_ids))})",
                    doc_ids,
                )
                fts_deleted = cur.rowcount or 0
            cur = conn.execute(
                f"DELETE FROM knowledge_vectors WHERE doc_id IN "
                f"({_in_placeholders(len(doc_ids))})",
                doc_ids,
            )
            chunks_deleted = cur.rowcount or 0
        hashes_deleted = 0
        if _table_exists(conn, "knowledge_document_hashes"):
            # 只清已无任何块剩余的文档哈希行（保守方向：前缀命中即保留），
            # 同样受每轮上限约束（retention-check：此前无界全删）。
            orphan_ids = [
                row[0] for row in conn.execute(
                    "SELECT document_id FROM knowledge_document_hashes "
                    "WHERE document_id != '' AND NOT EXISTS ("
                    "  SELECT 1 FROM knowledge_vectors "
                    "  WHERE substr(doc_id, 1, "
                    "length(knowledge_document_hashes.document_id))"
                    "    = knowledge_document_hashes.document_id) "
                    "LIMIT ?",
                    (max_delete,),
                ).fetchall()
            ]
            if orphan_ids:
                cur = conn.execute(
                    "DELETE FROM knowledge_document_hashes "
                    f"WHERE document_id IN ({_in_placeholders(len(orphan_ids))})",
                    orphan_ids,
                )
                hashes_deleted = cur.rowcount or 0
        conn.commit()
        return {
            "skipped": False,
            "chunks": chunks_deleted,
            "fts": fts_deleted,
            "hashes": hashes_deleted,
        }
    finally:
        conn.close()


def _prune_parent_child(db_path, *, main_table: str, main_key: str,
                        select_sql: str, cutoff, max_delete: int,
                        children, result_keys,
                        text_cutoff: bool = False) -> Dict[str, Any]:
    """父子表过期硬删唯一判定（backend-five23）：企业知识与
    工作流 prune 此前近逐字两份——库/主表不存在 skipped、按
    select_sql 取过期父 id（LIMIT max_delete）、子表存在才删
    （缺表跳过）、最后删父表并 commit。表名/SQL/结果键只来自
    内部常量绑定，cutoff 走参数绑定。"""
    db_path, cutoff, max_delete = _judge_prune(
        db_path, cutoff, max_delete, text_cutoff=text_cutoff)
    empty = {"skipped": True, **{k: 0 for k in result_keys}}
    if not Path(db_path).exists():
        return dict(empty)
    conn = _connect(Path(db_path))
    try:
        if not _table_exists(conn, main_table):
            return dict(empty)
        ids = [row[0] for row in conn.execute(
            select_sql, (cutoff, max_delete)).fetchall()]
        counts = {k: 0 for k in result_keys}
        if not ids:
            return {"skipped": False, **counts}
        ph = _in_placeholders(len(ids))
        for table, fk, key in children:
            if _table_exists(conn, table):
                cur = conn.execute(
                    f"DELETE FROM {table} WHERE {fk} IN ({ph})", ids)
                counts[key] = cur.rowcount or 0
        cur = conn.execute(
            f"DELETE FROM {main_table} WHERE {main_key} IN ({ph})", ids)
        counts[result_keys[0]] = cur.rowcount or 0
        conn.commit()
        return {"skipped": False, **counts}
    finally:
        conn.close()


def prune_knowledge_enterprise(
    db_path: Path, cutoff_text: str, max_delete: int = DEFAULT_MAX_DELETE
) -> Dict[str, Any]:
    """硬删已软删且 deleted_at 过期的企业文档（版本 + 分块 + 文档行）。

    活跃文档绝不按年龄删：企业库是人工整理的资料，不是日志。
    """
    return _prune_parent_child(
        db_path, main_table="kb_documents", main_key="id",
        select_sql=("SELECT id FROM kb_documents WHERE status = 'deleted' "
                    "AND deleted_at IS NOT NULL AND deleted_at < ? "
                    "ORDER BY deleted_at LIMIT ?"),
        cutoff=cutoff_text, max_delete=max_delete,
        children=(("kb_document_versions", "document_id", "versions"),
                  ("kb_chunks", "document_id", "chunks")),
        result_keys=("documents", "versions", "chunks"),
        text_cutoff=True)


# ------------------------------------------------------------------ #
# 工作流：jarvis_workflows.db（created_at REAL epoch 秒）
# ------------------------------------------------------------------ #
def prune_workflows(
    db_path: Path, cutoff_epoch: float, max_delete: int = DEFAULT_MAX_DELETE
) -> Dict[str, Any]:
    """删 created_at 早于 cutoff 的运行及其步骤与审批；定义/计划/触发器不动。"""
    return _prune_parent_child(
        db_path, main_table="workflow_runs", main_key="run_id",
        select_sql=("SELECT run_id FROM workflow_runs WHERE created_at < ? "
                    "ORDER BY created_at LIMIT ?"),
        cutoff=cutoff_epoch, max_delete=max_delete,
        children=(("workflow_steps", "run_id", "steps"),
                  ("workflow_approvals", "run_id", "approvals")),
        result_keys=("runs", "steps", "approvals"))


# ------------------------------------------------------------------ #
# 简报：morning_briefs/YYYY-MM-DD.md + runs.jsonl
# ------------------------------------------------------------------ #
def prune_briefs(
    archive_dir: Path,
    cutoff_date: str,
    max_delete: int = DEFAULT_MAX_DELETE,
    client=None,
    space_id=None,
) -> dict[str, Any]:
    """删日期早于 cutoff 的简报 .md；runs.jsonl 只删日期明确过期的行。

    过期分类判定在 TS 核心（``data-retention.ts`` briefs op）：
    文件名 stem 与 runs 行内 ``date`` 原始值在此提取形状，核心判
    哪些过期；解析失败的一律保留（不猜、不删）。删除执行与
    max_delete 成功计数上限在此（删失败不计数、继续下一件，
    与旧口径一致）。核心不可用抛错，一条不删。
    """
    if not isinstance(archive_dir, (str, os.PathLike)) \
            or max_delete_or_none(max_delete) is None \
            or cutoff_text_or_none(cutoff_date) is None \
            or len(str(cutoff_date).strip()) != 10:
        raise ValueError("retention briefs shape invalid")
    root = Path(archive_dir)
    if root.exists() and not root.is_dir():
        raise ValueError("retention briefs path is not a directory")
    if not root.exists():
        return {"skipped": True, "briefs": 0, "runs": 0}
    # runs.jsonl 读全量→过滤→整份覆盖与 dated_archive.record_run
    # 追加共用同一把锁，整段持锁：判定索引基于锁内读到的行，
    # 并发追加要么在读前入账、要么等重写完再追加，绝不被覆盖。
    with exclusive_file_lock(
            f"{root / 'runs.jsonl'}.lock", description="运行记录清理"):
        return _prune_briefs_locked(
            root, cutoff_date, max_delete, client, space_id)


def _prune_briefs_locked(root, cutoff_date, max_delete, client, space_id):
    paths = sorted(root.glob("*.md"))
    runs_path = root / "runs.jsonl"
    lines: List[str] = []
    run_dates: List[Optional[str]] = []
    if runs_path.exists():
        try:
            lines = runs_path.read_text(encoding="utf-8").splitlines(keepends=True)
        except OSError as exc:
            logger.warning("retention: cannot read %s: %s", runs_path, exc)
            lines = []
        for line in lines:
            date_value: Optional[str] = None
            try:
                record = json.loads(line)
                if isinstance(record, dict):
                    raw = record.get("date")
                    if isinstance(raw, str):
                        date_value = raw
            except (json.JSONDecodeError, ValueError, TypeError):
                date_value = None
            run_dates.append(date_value)
    verdict = _core_call(
        "briefs",
        {
            "cutoff_date": cutoff_date,
            "file_stems": [path.stem for path in paths],
            "run_dates": run_dates,
        },
        client,
        space_id,
    )
    # Verdict indexes judged before any deletion: -1 deleted the
    # last (future) file, 99 crashed after earlier deletions.
    if not isinstance(verdict, dict):
        raise ValueError("retention briefs verdict shape invalid")
    file_indexes = index_list_or_none(
        verdict.get("expired_file_indexes"), len(paths))
    run_indexes = index_list_or_none(
        verdict.get("expired_run_indexes"), len(lines))
    if file_indexes is None or run_indexes is None:
        raise ValueError("retention briefs verdict shape invalid")
    briefs_deleted = 0
    for index in file_indexes:
        if briefs_deleted >= max_delete:
            break
        path = paths[index]
        try:
            path.unlink()
        except OSError as exc:
            logger.warning("retention: cannot delete brief %s: %s", path, exc)
            continue
        briefs_deleted += 1
    runs_deleted = 0
    if lines:
        expired = set(run_indexes)
        kept: List[str] = []
        for index, line in enumerate(lines):
            if index in expired and runs_deleted < max_delete:
                runs_deleted += 1
            else:
                kept.append(line)
        if runs_deleted:
            try:
                atomic_write_text(runs_path, "".join(kept))
            except OSError as exc:
                logger.warning("retention: cannot rewrite %s: %s", runs_path, exc)
                runs_deleted = 0
    return {"skipped": False, "briefs": briefs_deleted, "runs": runs_deleted}


# ------------------------------------------------------------------ #
# 总入口
# ------------------------------------------------------------------ #
def prune_all(
    data_dir: Path,
    settings: dict[str, Any] | None = None,
    now: datetime | None = None,
    client=None,
    space_id=None,
) -> dict[str, Any]:
    """按配置清理四类数据；缺文件即跳过该类，返回每类删除计数。

    cutoff 计划判定在 TS 核心（``data-retention.ts`` plan op）：
    当前时刻的 epoch 与墙钟字段在此提取形状，核心判四类 cutoff
    与上限；直接传入的 settings 低于下限（天数/上限 < 1）核心
    拒绝（fail-closed，一条不删——旧 Python 信任 dict 会以
    0 天把 cutoff 定到现在）。核心不可用抛错，每日作业重试。
    """
    if settings is not None and not isinstance(settings, dict):
        raise ValueError("retention settings shape invalid")
    if now is not None and not isinstance(now, datetime):
        raise ValueError("retention now shape invalid")
    if not isinstance(data_dir, (str, os.PathLike)):
        raise ValueError("retention data_dir shape invalid")
    cfg = dict(settings) if settings is not None else retention_settings(
        client=client, space_id=space_id)
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    plan = _core_call(
        "plan",
        {
            "settings": cfg,
            "now_epoch": moment.timestamp(),
            "wall": {
                "year": moment.year,
                "month": moment.month,
                "day": moment.day,
                "hour": moment.hour,
                "minute": moment.minute,
                "second": moment.second,
            },
        },
        client,
        space_id,
    )
    if not isinstance(plan, dict) \
            or not isinstance(plan.get("enabled"), bool) \
            or max_delete_or_none(plan.get("max_delete")) is None \
            or cutoff_epoch_or_none(
                plan.get("conversation_epoch_cutoff")) is None \
            or cutoff_epoch_or_none(
                plan.get("workflow_epoch_cutoff")) is None \
            or cutoff_text_or_none(
                plan.get("knowledge_text_cutoff")) is None \
            or cutoff_text_or_none(plan.get("brief_date_cutoff")) is None:
        raise ValueError("retention plan verdict shape invalid")
    max_delete = int(plan["max_delete"])
    data_root = Path(data_dir)
    conversation = prune_conversations(
        _resolve(data_root, CONVERSATION_DB_ENV, "conversation_store.db"),
        float(plan["conversation_epoch_cutoff"]),
        max_delete,
    )
    vectors = prune_knowledge_vectors(
        _resolve(data_root, KNOWLEDGE_DB_ENV, "knowledge_vectors.sqlite3"),
        str(plan["knowledge_text_cutoff"]),
        max_delete,
    )
    enterprise = prune_knowledge_enterprise(
        _resolve(
            data_root,
            KNOWLEDGE_ENTERPRISE_DB_ENV,
            "knowledge_enterprise.sqlite3",
        ),
        str(plan["knowledge_text_cutoff"]),
        max_delete,
    )
    knowledge = {
        "skipped": bool(vectors.get("skipped") and enterprise.get("skipped")),
        "chunks": int(vectors.get("chunks", 0)),
        "fts": int(vectors.get("fts", 0)),
        "hashes": int(vectors.get("hashes", 0)),
        "enterprise_documents": int(enterprise.get("documents", 0)),
        "enterprise_versions": int(enterprise.get("versions", 0)),
        "enterprise_chunks": int(enterprise.get("chunks", 0)),
    }
    workflow = prune_workflows(
        _resolve(data_root, WORKFLOW_DB_ENV, "jarvis_workflows.db"),
        float(plan["workflow_epoch_cutoff"]),
        max_delete,
    )
    brief_dir = _resolve(data_root, BRIEF_DIR_ENV, "morning_briefs")
    brief = prune_briefs(
        brief_dir,
        str(plan["brief_date_cutoff"]),
        max_delete,
        client=client,
        space_id=space_id,
    )
    return {
        "enabled": bool(plan["enabled"]),
        "conversation": conversation,
        "knowledge": knowledge,
        "workflow": workflow,
        "brief": brief,
    }
