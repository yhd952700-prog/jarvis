"""一键导出服务：四类数据 → 开放格式导出包（S3-4 数据可携带补齐）。

与既有模块的定位区别
--------------------
* ``src/backup``：给**本程序恢复**用的归档（可加密、含机器绑定材料
  的处理逻辑），格式是程序私有的。
* ``gateway/data_portability``：账号本人自助的「我的数据」人可读导出
  （会话/记忆/知识库/目标/员工/用量/本人文件），无 Bot 配置全量、
  无台账（任务/审计）、manifest 无逐文件哈希。
* **本模块**：Owner 一键导出**四类**——记忆、文件、Bot 配置、台账
  （任务/用量/审计摘要），全部开放格式（JSON/CSV/Markdown + 原文件），
  附带逐文件 SHA-256 的 manifest；将来导入/迁移按
  ``docs/portable-export-format.md`` 的格式文档读回（导入恢复本身
  属 S3-5 迁移演练范围，本模块只交导出）。

纪律（与备份同源，不重复造轮子）
--------------------------------
* 文件名排除：复用备份的 ``_NEVER_ARCHIVE_BASENAMES``（模型 Key 文件
  永不入包）叠加个人导出的凭据文件名启发式；
* 内容侧再加一道凭据哨兵（见 ``sentinel.py``）：组装后、落盘前全文
  扫描，命中即中止整个导出（fail-closed），不留半成品；
* 原子写：先写同目录暂存目录，全部写完并 fsync 后 ``os.replace``
  成正式目录；ZIP 同理先写 ``.part`` 再改名。任何一步失败清理暂存，
  目标位置不出现半成品。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import shutil
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .sentinel import CredentialSentinelError, assert_clean

#: 导出格式标识与版本。格式文档：docs/portable-export-format.md。
FORMAT_NAME = "jarvis.portable-export"
FORMAT_VERSION = 1

#: 备份侧的 Key 文件排除清单——同一份纪律，禁止在本模块另抄一份漂移。
try:  # pragma: no cover - 导入失败时用同值兜底，保证导出不裸奔
    from src.backup.backup_manager import (
        _NEVER_ARCHIVE_BASENAMES as _BACKUP_NEVER_ARCHIVE,
    )
except Exception:  # noqa: BLE001
    _BACKUP_NEVER_ARCHIVE = frozenset(
        {"model_config.key", "model_registry.sqlite3", "master.key", "master.kek"}
    )

NEVER_EXPORT_BASENAMES = frozenset(_BACKUP_NEVER_ARCHIVE)

#: Bot 配置里按字段名剥离的凭据类字段（剥离发生在扫描之前：配置里
#: 登记「配没配 Key」这类结构字段可以留，值本身永不进导出包）。
_SECRET_FIELD_RE = re.compile(
    r"(?i)(api[_-]?key|secret|password|passwd|credential|token|"
    r"private[_-]?key|_enc$|encryption)"
)


# --------------------------------------------------------------------------- #
# 数据源（可注入：测试用假数据源，生产用默认接线）
# --------------------------------------------------------------------------- #

@dataclass
class ExportSources:
    """四类数据的采集函数集合。每个函数收账号上下文，返回原始行。"""

    memories: Callable[[Any], List[Dict[str, Any]]]
    knowledge: Callable[[Any], List[Dict[str, Any]]]
    files: Callable[[Any], Tuple[List[Dict[str, Any]], Dict[str, Any]]]
    bots: Callable[[Any], List[Dict[str, Any]]]
    tasks: Callable[[Any], List[Dict[str, Any]]]
    usage: Callable[[Any], Dict[str, Any]]
    audit: Callable[[Any], Dict[str, Any]]


def default_sources() -> ExportSources:
    """生产接线：全部复用既有采集器，不新造统计/读取系统。"""
    from src.gateway import data_portability as dp

    def _knowledge(context: Any) -> List[Dict[str, Any]]:
        try:
            docs, _ = dp.export_knowledge(context)
            return docs
        except Exception:  # noqa: BLE001 - 知识库未启用时该类为空，不阻断整包
            return []

    def _bots(context: Any) -> List[Dict[str, Any]]:
        return dp.collect_employees(context)

    def _tasks(_context: Any) -> List[Dict[str, Any]]:
        return collect_task_ledger()

    def _audit(_context: Any) -> Dict[str, Any]:
        return collect_audit_summary()

    return ExportSources(
        memories=lambda ctx: dp.collect_memories(ctx.principal),
        knowledge=_knowledge,
        files=lambda ctx: dp.collect_workspace_files(ctx),
        bots=_bots,
        tasks=_tasks,
        usage=lambda ctx: dp.collect_usage(ctx.principal),
        audit=_audit,
    )


def collect_task_ledger() -> List[Dict[str, Any]]:
    """任务台账：执行/任务两份 journal 按 execution 汇总（只带元数据，

    不带事件 payload 原文——payload 是自由文本，可能夹带任何东西，
    台账摘要只需要可对账的计数与时间线索引）。
    """
    from src.tasks.journal import get_execution_journal, get_task_journal

    rows: List[Dict[str, Any]] = []
    for kind, factory in (("execution", get_execution_journal), ("task", get_task_journal)):
        try:
            journal = factory()
        except Exception:  # noqa: BLE001 - journal 不存在时该类为空
            continue
        for execution_id in journal.executions():
            events = journal.events(execution_id)
            completed = sum(1 for e in events if e.event_type == "task_completed")
            failed = sum(1 for e in events if e.event_type == "task_failed")
            rows.append(
                {
                    "journal": kind,
                    "execution_id": execution_id,
                    "events": len(events),
                    "tasks_completed": completed,
                    "tasks_failed": failed,
                    "task_names": sorted(
                        {e.task_name for e in events if e.task_name}
                    ),
                    "first_event_at": events[0].ts if events else "",
                    "last_event_at": events[-1].ts if events else "",
                    "event_index": [
                        {
                            "seq": e.seq,
                            "event_type": e.event_type,
                            "task_name": e.task_name,
                            "ts": e.ts,
                        }
                        for e in events
                    ],
                }
            )
    return rows


def collect_audit_summary(limit: int = 5000) -> Dict[str, Any]:
    """审计摘要：审计链的计数统计 + 事件索引（只带元数据，不带

    message/details 原文，理由同任务台账）。

    数据源为权威审计链 src.kernels.audit（防篡改哈希链）；src.audit 是
    已废弃兼容层，新代码不得引用（test_audit_single_source_of_truth）。
    索引字段映射：source←scope、user_id←principal_id、status←outcome、
    severity←details.severity（链上事件多无此字段，缺省空串）；
    events_total 取链上真实总数（count_events），非索引截断条数。
    """
    from src.kernels.audit import get_audit_store

    store = get_audit_store()
    stats = store.get_stats()
    events = store.query_events(limit=limit, reverse=True)
    index = [
        {
            "event_id": e.get("event_id"),
            "event_type": str(e.get("event_type")),
            "timestamp": e.get("timestamp"),
            "source": e.get("scope") or "",
            "user_id": e.get("principal_id") or "",
            "severity": (e.get("details") or {}).get("severity", ""),
            "status": e.get("outcome") or "",
        }
        for e in events
    ]
    return {"stats": stats, "events": index, "events_total": store.count_events()}


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #

def _json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def _csv_bytes(header: List[str], rows: List[List[Any]]) -> bytes:
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(header)
    for row in rows:
        writer.writerow([_csv_cell(value) for value in row])
    return stream.getvalue().encode("utf-8")


def _csv_cell(value: Any) -> Any:
    """防 CSV 公式注入（与 data_portability 同口径）。"""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _safe_name(value: Any, fallback: str = "item") -> str:
    name = re.sub(r"[^0-9A-Za-z_\u4e00-\u9fff.-]+", "-", str(value or "").strip())
    return name.strip(".-")[:120] or fallback


def strip_secret_fields(value: Any, path: str = "") -> Tuple[Any, List[str]]:
    """递归剥离 Bot 配置中的凭据类字段，返回 (净化值, 被剥离字段路径)。"""
    stripped: List[str] = []
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for key, item in value.items():
            key_path = f"{path}.{key}" if path else str(key)
            if _SECRET_FIELD_RE.search(str(key)):
                stripped.append(key_path)
                continue
            cleaned, sub = strip_secret_fields(item, key_path)
            out[key] = cleaned
            stripped.extend(sub)
        return out, stripped
    if isinstance(value, list):
        out_list = []
        for index, item in enumerate(value):
            cleaned, sub = strip_secret_fields(item, f"{path}[{index}]")
            out_list.append(cleaned)
            stripped.extend(sub)
        return out_list, stripped
    return value, stripped


@dataclass
class AssembledExport:
    """组装完成的导出：relpath → bytes（已过哨兵）+ manifest。"""

    payloads: Dict[str, bytes] = field(default_factory=dict)
    manifest: Dict[str, Any] = field(default_factory=dict)


def assemble_export(
    context: Any,
    *,
    sources: Optional[ExportSources] = None,
    include_files: bool = True,
) -> AssembledExport:
    """采集四类数据、渲染开放格式、过凭据哨兵、算 manifest。

    任一文件命中哨兵即抛 :class:`CredentialSentinelError`，此时尚未
    写任何文件（组装全在内存），天然无半成品。
    """
    sources = sources or default_sources()
    principal = str(getattr(context, "principal", "") or "")
    exported_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    payloads: Dict[str, bytes] = {}
    categories: Dict[str, Dict[str, Any]] = {}

    def add(category: str, relpath: str, data: bytes) -> None:
        assert_clean(category, relpath, data)
        payloads[relpath] = data

    # ---- 记忆：记忆条目（JSON 可回读 + Markdown 人读）+ 知识库文档 ----
    memories = list(sources.memories(context) or [])
    knowledge = list(sources.knowledge(context) or [])
    add(
        "记忆",
        "memory/memories.json",
        _json_bytes(
            {
                "format": "jarvis.memory.export.v1",
                "principal": principal,
                "entries": memories,
            }
        ),
    )
    md_lines = [f"# 记忆导出（{principal}）", "", f"- 条数：{len(memories)}", ""]
    for entry in memories:
        md_lines.append(f"## {entry.get('created_at') or '时间未知'}")
        md_lines.append(str(entry.get("text") or ""))
        md_lines.append("")
    add("记忆", "memory/memories.md", ("\n".join(md_lines).rstrip() + "\n").encode("utf-8"))
    add(
        "记忆",
        "memory/knowledge.json",
        _json_bytes(
            {
                "format": "jarvis.knowledge.export.v1",
                "principal": principal,
                "documents": knowledge,
            }
        ),
    )
    for index, doc in enumerate(knowledge, start=1):
        name = _safe_name(doc.get("title") or doc.get("document_id"), f"document-{index}")
        body = (
            f"# {doc.get('title') or name}\n\n{doc.get('text') or ''}\n"
        ).encode("utf-8")
        add("记忆", f"memory/knowledge/{index:03d}-{name}.md", body)
    categories["memory"] = {"items": len(memories) + len(knowledge)}

    # ---- 文件：用户文件/知识库产物原文件（按原相对路径） ----
    file_entries: List[Dict[str, Any]] = []
    file_manifest: Dict[str, Any] = {"files": 0, "bytes": 0, "skipped": []}
    if include_files:
        file_entries, file_manifest = sources.files(context)
    kept_files = 0
    excluded_names: List[str] = []
    for entry in file_entries:
        rel = str(entry.get("path") or "").replace("\\", "/").strip("/")
        if not rel:
            continue
        basename = rel.rsplit("/", 1)[-1]
        if basename in NEVER_EXPORT_BASENAMES:
            # 备份排除清单同源纪律：模型 Key 文件永不入导出包。
            excluded_names.append(rel)
            continue
        content = entry.get("content") or b""
        if isinstance(content, str):
            content = content.encode("utf-8")
        add("文件", f"files/{rel}", bytes(content))
        kept_files += 1
    categories["files"] = {"items": kept_files}

    # ---- Bot 配置：员工/Bot 定义，凭据字段先剥离再入包 ----
    raw_bots = list(sources.bots(context) or [])
    bots, stripped_fields = strip_secret_fields(raw_bots)
    add(
        "Bot 配置",
        "bots/bots.json",
        _json_bytes(
            {
                "format": "jarvis.bots.export.v1",
                "principal": principal,
                "bots": bots,
                "secret_fields_stripped": len(stripped_fields),
            }
        ),
    )
    bot_lines = ["# Bot 配置导出", "", f"- Bot 数：{len(bots)}", ""]
    for bot in bots if isinstance(bots, list) else []:
        if isinstance(bot, dict):
            bot_lines.append(
                f"## {bot.get('display_name') or bot.get('name') or '未命名 Bot'}"
            )
            bot_lines.append(f"- 标识：{bot.get('name') or ''}")
            bot_lines.append(f"- 角色：{bot.get('role_description') or '（未填写）'}")
            bot_lines.append(f"- 状态：{bot.get('status') or bot.get('status_label') or ''}")
            caps = bot.get("default_capabilities") or []
            bot_lines.append(
                "- 能力：" + ("、".join(str(c) for c in caps) or "（未设置）")
            )
            bot_lines.append("")
    add("Bot 配置", "bots/bots.md", ("\n".join(bot_lines).rstrip() + "\n").encode("utf-8"))
    categories["bots"] = {"items": len(raw_bots)}

    # ---- 台账：任务（JSON+CSV）/ 用量（JSON+CSV）/ 审计摘要 ----
    tasks = list(sources.tasks(context) or [])
    usage = dict(sources.usage(context) or {})
    audit = dict(sources.audit(context) or {})
    add(
        "台账",
        "ledger/tasks.json",
        _json_bytes({"format": "jarvis.ledger.tasks.v1", "executions": tasks}),
    )
    add(
        "台账",
        "ledger/tasks.csv",
        _csv_bytes(
            ["journal", "execution_id", "events", "tasks_completed", "tasks_failed",
             "first_event_at", "last_event_at"],
            [
                [
                    row.get("journal"), row.get("execution_id"), row.get("events"),
                    row.get("tasks_completed"), row.get("tasks_failed"),
                    row.get("first_event_at"), row.get("last_event_at"),
                ]
                for row in tasks
            ],
        ),
    )
    add("台账", "ledger/usage.json", _json_bytes(usage))
    usage_rows = [
        [
            "按 Key 归属", row.get("key_owner") or "（无归属）", row.get("calls", 0),
            row.get("tokens_in", 0), row.get("tokens_out", 0), row.get("total_tokens", 0),
        ]
        for row in (usage.get("by_key_owner") or [])
    ]
    usage_rows.append(
        [
            "合计", usage.get("principal") or principal, usage.get("calls", 0),
            usage.get("tokens_in", 0), usage.get("tokens_out", 0),
            usage.get("total_tokens", 0),
        ]
    )
    add(
        "台账",
        "ledger/usage.csv",
        _csv_bytes(
            ["类型", "Key 归属", "调用次数", "输入 tokens", "输出 tokens", "总 tokens"],
            usage_rows,
        ),
    )
    add(
        "台账",
        "ledger/audit-summary.json",
        _json_bytes({"format": "jarvis.ledger.audit.v1", **audit}),
    )
    audit_events = audit.get("events") or []
    audit_lines = [
        "# 审计摘要",
        "",
        f"- 事件总数：{audit.get('events_total', len(audit_events))}",
        f"- 本包索引条数：{len(audit_events)}",
        "",
        "| 时间 | 类型 | 来源 | 状态 |",
        "| ---- | ---- | ---- | ---- |",
    ]
    for event in audit_events:
        audit_lines.append(
            "| {ts} | {t} | {s} | {st} |".format(
                ts=event.get("timestamp", ""),
                t=event.get("event_type", ""),
                s=event.get("source", ""),
                st=event.get("status", ""),
            )
        )
    add("台账", "ledger/audit.md", ("\n".join(audit_lines) + "\n").encode("utf-8"))
    categories["ledger"] = {
        "items": len(tasks) + len(audit_events),
        "task_executions": len(tasks),
        "usage_calls": int(usage.get("calls") or 0),
        "audit_events": len(audit_events),
    }

    # ---- README + manifest（manifest 最后算，含逐文件哈希） ----
    readme = "\n".join(
        [
            "# LIUHAO GLOBAL · 贾维斯数据导出包",
            "",
            f"- 导出时间（UTC）：{exported_at}",
            f"- 格式：{FORMAT_NAME} v{FORMAT_VERSION}"
            "（格式说明见 docs/portable-export-format.md）",
            "- 四类数据：memory/（记忆与知识库）、files/（我的文件）、"
            "bots/（Bot 配置）、ledger/（任务/用量/审计台账）。",
            "- 本包不含任何凭据、模型 Key 或令牌：导出前已过凭据扫描，"
            "命中即中止，不会带出。",
            "- manifest.json 是机器可读清单：逐类条数、字节数与逐文件 SHA-256。",
            "",
        ]
    )
    add("说明", "README.md", readme.encode("utf-8"))

    for category, info in categories.items():
        prefix = {
            "memory": "memory/",
            "files": "files/",
            "bots": "bots/",
            "ledger": "ledger/",
        }[category]
        files_meta = [
            {
                "path": path,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            for path, data in sorted(payloads.items())
            if path.startswith(prefix)
        ]
        info["files"] = files_meta
        info["bytes"] = sum(item["bytes"] for item in files_meta)

    manifest = {
        "format": FORMAT_NAME,
        "format_version": FORMAT_VERSION,
        "exported_at": exported_at,
        "principal": principal,
        "categories": categories,
        "totals": {
            "items": sum(info["items"] for info in categories.values()),
            "bytes": sum(len(data) for data in payloads.values()),
            "files": len(payloads),
        },
        "excluded": {
            "never_export_basenames": sorted(NEVER_EXPORT_BASENAMES),
            "excluded_file_paths": excluded_names,
            "bot_secret_fields_stripped": len(stripped_fields),
        },
        "credential_scan": {"performed": True, "scope": "all_files", "hits": 0},
        "privacy": {
            "credentials_or_keys": False,
            "login_tokens": False,
            "absolute_paths": False,
        },
    }
    manifest_bytes = _json_bytes(manifest)
    assert_clean("清单", "manifest.json", manifest_bytes)
    payloads["manifest.json"] = manifest_bytes
    return AssembledExport(payloads=payloads, manifest=manifest)


# --------------------------------------------------------------------------- #
# 落盘（原子写）与 ZIP
# --------------------------------------------------------------------------- #

@dataclass
class ExportResult:
    directory: Path
    zip_path: Path
    manifest: Dict[str, Any]


def _fsync_dir(path: Path) -> None:
    try:
        fd = os.open(str(path), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def build_zip_bytes(assembled: AssembledExport) -> bytes:
    """把组装结果打成 ZIP 字节（网关下载用；内容与落盘包一致）。"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relpath in sorted(assembled.payloads):
            archive.writestr(relpath, assembled.payloads[relpath])
    return buffer.getvalue()


def write_export_package(
    assembled: AssembledExport,
    dest_parent: Path,
    *,
    stamp: Optional[str] = None,
) -> ExportResult:
    """原子落盘：暂存目录写完 → 改名成正式目录；ZIP 先 .part 后改名。

    失败时清理暂存与 .part，``dest_parent`` 下不留半成品。
    """
    dest_parent = Path(dest_parent)
    dest_parent.mkdir(parents=True, exist_ok=True)
    stamp = stamp or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    final_dir = dest_parent / f"jarvis-portable-export-{stamp}"
    final_zip = dest_parent / f"jarvis-portable-export-{stamp}.zip"
    staging = dest_parent / f".staging-{uuid.uuid4().hex[:12]}"
    zip_part = dest_parent / f".{final_zip.name}.part"
    try:
        staging.mkdir(parents=True)
        for relpath in sorted(assembled.payloads):
            target = staging / relpath
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "wb") as handle:
                handle.write(assembled.payloads[relpath])
                handle.flush()
                os.fsync(handle.fileno())
        _fsync_dir(staging)
        os.replace(staging, final_dir)
        with open(zip_part, "wb") as handle:
            handle.write(build_zip_bytes(assembled))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(zip_part, final_zip)
        _fsync_dir(dest_parent)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        # 目录已改名成正式名后 ZIP 步骤失败时，正式目录同样是半成品，
        # 一并清掉：目标位置只许出现完整包，不许出现一半。
        shutil.rmtree(final_dir, ignore_errors=True)
        for leftover in (zip_part, final_zip):
            try:
                leftover.unlink()
            except OSError:
                pass
        raise
    return ExportResult(directory=final_dir, zip_path=final_zip, manifest=assembled.manifest)


def run_export(
    context: Any,
    dest_parent: Path,
    *,
    sources: Optional[ExportSources] = None,
    include_files: bool = True,
    stamp: Optional[str] = None,
) -> ExportResult:
    """一键导出全流程：组装（含哨兵）→ 原子落盘。"""
    assembled = assemble_export(context, sources=sources, include_files=include_files)
    return write_export_package(assembled, dest_parent, stamp=stamp)
