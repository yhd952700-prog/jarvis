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

from .sentinel import assert_clean
from src.common.export_value import (
    clean_export_value,
    judged_content,
    judged_export_count,
    judged_files_pair,
    judged_include_files,
    judged_mapping,
    judged_payloads,
    judged_principal,
    judged_relpath,
    judged_rows,
    judged_stamp,
    text_or_empty,
)
from src.common.memory_value import judged_limit, judged_str_list
from src.common.safe_name import safe_file_name as _safe_name
from src.common.csv_guard import csv_safe_cell as _csv_cell
from src.common.atomic_write import fsync_directory as _fsync_dir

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
    r"private[_-]?key|_enc$|encryption|cookie|authorization|session|bearer)"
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
    events = store.query_events(limit=judged_limit(limit, default=5000, cap=100000), reverse=True)
    index = []
    for e in events if isinstance(events, (list, tuple)) else []:
        if not isinstance(e, dict):
            continue
        details = e.get("details") if isinstance(e.get("details"), dict) else {}
        index.append(
            {
                "event_id": text_or_empty(e.get("event_id")) or None,
                "event_type": text_or_empty(e.get("event_type")),
                "timestamp": e.get("timestamp") if isinstance(e.get("timestamp"), (int, float, str)) else None,
                "source": text_or_empty(e.get("scope")),
                "user_id": text_or_empty(e.get("principal_id")),
                "severity": text_or_empty(details.get("severity")),
                "status": text_or_empty(e.get("outcome")),
            }
        )
    return {
        "stats": clean_export_value(stats) if isinstance(stats, dict) else {},
        "events": index,
        "events_total": judged_export_count(store.count_events()),
    }


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #

def _json_bytes(payload: Any) -> bytes:
    # 严格 JSON：NaN/Infinity 与非 JSON 形状判错，绝不 default=str
    # 把容器 repr 骑行进导出包（入包数据已由 export_value 清洗）。
    return json.dumps(
        payload, ensure_ascii=False, indent=2, allow_nan=False
    ).encode("utf-8")


def _csv_bytes(header: List[str], rows: List[List[Any]]) -> bytes:
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(header)
    for row in rows:
        writer.writerow([_csv_cell(value) for value in row])
    return stream.getvalue().encode("utf-8")


def strip_secret_fields(
    value: Any, path: str = "", _depth: int = 0
) -> Tuple[Any, List[str]]:
    """递归剥离 Bot 配置中的凭据类字段，返回 (净化值, 被剥离字段路径)。

    tuple 同 list 递归（旧实现 tuple 内凭据原样骑行）；超深读 None。
    """
    stripped: List[str] = []
    if _depth > 8:
        return None, stripped
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for key, item in value.items():
            key_path = f"{path}.{key}" if path else str(key)
            if _SECRET_FIELD_RE.search(str(key)):
                stripped.append(key_path)
                continue
            cleaned, sub = strip_secret_fields(item, key_path, _depth + 1)
            out[key] = cleaned
            stripped.extend(sub)
        return out, stripped
    if isinstance(value, (list, tuple)):
        out_list = []
        for index, item in enumerate(value):
            cleaned, sub = strip_secret_fields(item, f"{path}[{index}]", _depth + 1)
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
    principal = judged_principal(getattr(context, "principal", ""))
    exported_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    payloads: Dict[str, bytes] = {}
    categories: Dict[str, Dict[str, Any]] = {}

    def add(category: str, relpath: str, data: bytes) -> None:
        assert_clean(category, relpath, data)
        payloads[relpath] = data

    def scan_raw(category: str, relpath: str, value: Any) -> None:
        # clean_export_value strips secret-shaped text before the
        # payload scan, which silently emptied a memory/knowledge/
        # ledger field carrying a credential instead of aborting
        # fail-closed as the sentinel contract promises. Scan the
        # raw source strings/keys first (bot credential *fields*
        # are stripped by strip_secret_fields before this scan).
        texts: List[str] = []
        stack = [value]
        seen = 0
        while stack and seen < 200000:
            item = stack.pop()
            seen += 1
            if type(item) is str:
                texts.append(item)
            elif type(item) in (bytes, bytearray):
                texts.append(bytes(item).decode("latin-1"))
            elif type(item) is dict:
                for k, v in list(dict.items(item))[:10000]:
                    if type(k) is str:
                        texts.append(k)
                    stack.append(v)
            elif type(item) in (list, tuple):
                stack.extend(item[:10000])
        assert_clean(category, relpath,
                     "\n".join(texts).encode("utf-8", "surrogatepass"))

    # ---- 记忆：记忆条目（JSON 可回读 + Markdown 人读）+ 知识库文档 ----
    raw_memories = sources.memories(context)
    raw_knowledge = sources.knowledge(context)
    scan_raw("记忆", "memory/memories.json", raw_memories)
    scan_raw("记忆", "memory/knowledge.json", raw_knowledge)
    memories = judged_rows(raw_memories, "memories")
    knowledge = judged_rows(raw_knowledge, "knowledge")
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
        md_lines.append(f"## {text_or_empty(entry.get('created_at')) or '时间未知'}")
        md_lines.append(text_or_empty(entry.get("text")))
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
        name = _safe_name(
            text_or_empty(doc.get("title")) or text_or_empty(doc.get("document_id")),
            f"document-{index}",
        )
        body = (
            f"# {text_or_empty(doc.get('title')) or name}\n\n{text_or_empty(doc.get('text'))}\n"
        ).encode("utf-8")
        add("记忆", f"memory/knowledge/{index:03d}-{name}.md", body)
    categories["memory"] = {"items": len(memories) + len(knowledge)}

    # ---- 文件：用户文件/知识库产物原文件（按原相对路径） ----
    file_entries: List[Dict[str, Any]] = []
    file_manifest: Dict[str, Any] = {"files": 0, "bytes": 0, "skipped": []}
    if judged_include_files(include_files):
        file_entries, file_manifest = judged_files_pair(sources.files(context))
    kept_files = 0
    excluded_names: List[str] = []
    seen_paths = set()
    for entry in file_entries:
        raw_path = entry.get("path")
        if raw_path is None or (isinstance(raw_path, str) and not raw_path.strip()):
            continue
        rel = judged_relpath(raw_path)
        basename = rel.rsplit("/", 1)[-1]
        if basename in NEVER_EXPORT_BASENAMES:
            # 备份排除清单同源纪律：模型 Key 文件永不入导出包。
            excluded_names.append(rel)
            continue
        if rel in seen_paths:
            raise ValueError("导出文件路径重复")
        seen_paths.add(rel)
        add("文件", f"files/{rel}", judged_content(entry.get("content")))
        kept_files += 1
    categories["files"] = {"items": kept_files}

    # ---- Bot 配置：员工/Bot 定义，凭据字段先剥离再入包 ----
    raw_bots = judged_rows(sources.bots(context), "bots", clean=False)
    bots, stripped_fields = strip_secret_fields(raw_bots)
    scan_raw("Bot 配置", "bots/bots.json", bots)
    bots = clean_export_value(bots)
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
                f"## {text_or_empty(bot.get('display_name')) or text_or_empty(bot.get('name')) or '未命名 Bot'}"
            )
            bot_lines.append(f"- 标识：{text_or_empty(bot.get('name'))}")
            bot_lines.append(
                f"- 角色：{text_or_empty(bot.get('role_description')) or '（未填写）'}"
            )
            bot_lines.append(
                f"- 状态：{text_or_empty(bot.get('status')) or text_or_empty(bot.get('status_label'))}"
            )
            caps = judged_str_list(bot.get("default_capabilities"))
            bot_lines.append(
                "- 能力：" + ("、".join(caps) or "（未设置）")
            )
            bot_lines.append("")
    add("Bot 配置", "bots/bots.md", ("\n".join(bot_lines).rstrip() + "\n").encode("utf-8"))
    categories["bots"] = {"items": len(raw_bots)}

    # ---- 台账：任务（JSON+CSV）/ 用量（JSON+CSV）/ 审计摘要 ----
    raw_tasks = sources.tasks(context)
    raw_usage = sources.usage(context)
    raw_audit = sources.audit(context)
    scan_raw("台账", "ledger/tasks.json", raw_tasks)
    scan_raw("台账", "ledger/usage.json", raw_usage)
    scan_raw("台账", "ledger/audit-summary.json", raw_audit)
    tasks = judged_rows(raw_tasks, "tasks")
    usage = judged_mapping(raw_usage, "usage")
    audit = judged_mapping(raw_audit, "audit")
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
                    text_or_empty(row.get("journal")),
                    text_or_empty(row.get("execution_id")),
                    judged_export_count(row.get("events")),
                    judged_export_count(row.get("tasks_completed")),
                    judged_export_count(row.get("tasks_failed")),
                    text_or_empty(row.get("first_event_at")),
                    text_or_empty(row.get("last_event_at")),
                ]
                for row in tasks
            ],
        ),
    )
    add("台账", "ledger/usage.json", _json_bytes(usage))
    usage_rows = [
        [
            "按 Key 归属", text_or_empty(row.get("key_owner")) or "（无归属）",
            judged_export_count(row.get("calls")),
            judged_export_count(row.get("tokens_in")),
            judged_export_count(row.get("tokens_out")),
            judged_export_count(row.get("total_tokens")),
        ]
        for row in judged_rows(usage.get("by_key_owner"), "usage.by_key_owner")
    ]
    usage_rows.append(
        [
            "合计", text_or_empty(usage.get("principal")) or principal,
            judged_export_count(usage.get("calls")),
            judged_export_count(usage.get("tokens_in")),
            judged_export_count(usage.get("tokens_out")),
            judged_export_count(usage.get("total_tokens")),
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
    audit_events = judged_rows(audit.get("events"), "audit.events")
    audit_lines = [
        "# 审计摘要",
        "",
        f"- 事件总数：{judged_export_count(audit.get('events_total')) or len(audit_events)}",
        f"- 本包索引条数：{len(audit_events)}",
        "",
        "| 时间 | 类型 | 来源 | 状态 |",
        "| ---- | ---- | ---- | ---- |",
    ]
    for event in audit_events:
        ts = event.get("timestamp")
        audit_lines.append(
            "| {ts} | {t} | {s} | {st} |".format(
                ts=ts if isinstance(ts, (int, float, str)) and not isinstance(ts, bool) else "",
                t=text_or_empty(event.get("event_type")),
                s=text_or_empty(event.get("source")),
                st=text_or_empty(event.get("status")),
            )
        )
    add("台账", "ledger/audit.md", ("\n".join(audit_lines) + "\n").encode("utf-8"))
    categories["ledger"] = {
        "items": len(tasks) + len(audit_events),
        "task_executions": len(tasks),
        "usage_calls": judged_export_count(usage.get("calls")),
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


def build_zip_bytes(assembled: AssembledExport) -> bytes:
    """把组装结果打成 ZIP 字节（网关下载用；内容与落盘包一致）。"""
    payloads = judged_payloads(assembled.payloads)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relpath in sorted(payloads):
            archive.writestr(relpath, payloads[relpath])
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
    if not isinstance(dest_parent, (str, os.PathLike)):
        raise ValueError("导出目标目录形状无效")
    payloads = judged_payloads(assembled.payloads)
    manifest = judged_mapping(assembled.manifest, "manifest")
    dest_parent = Path(dest_parent)
    dest_parent.mkdir(parents=True, exist_ok=True)
    stamp = judged_stamp(stamp) or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    final_dir = dest_parent / f"jarvis-portable-export-{stamp}"
    final_zip = dest_parent / f"jarvis-portable-export-{stamp}.zip"
    if final_dir.exists() or final_zip.exists():
        # 已有导出绝不覆盖、绝不在失败清理时被删（旧实现 rmtree
        # final_dir 会把先前完整包一并清掉）。
        raise FileExistsError("导出目标已存在")
    staging = dest_parent / f".staging-{uuid.uuid4().hex[:12]}"
    zip_part = dest_parent / f".{final_zip.name}.{uuid.uuid4().hex[:12]}.part"
    created_dir = False
    created_zip = False
    try:
        staging.mkdir(parents=True)
        for relpath in sorted(payloads):
            target = staging / relpath
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "wb") as handle:
                handle.write(payloads[relpath])
                handle.flush()
                os.fsync(handle.fileno())
        _fsync_dir(staging)
        os.replace(staging, final_dir)
        created_dir = True
        with open(zip_part, "wb") as handle:
            handle.write(build_zip_bytes(assembled))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(zip_part, final_zip)
        created_zip = True
        _fsync_dir(dest_parent)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        # 只清本轮创建的半成品；先前存在的包上面已拒绝，永不触碰。
        if created_dir:
            shutil.rmtree(final_dir, ignore_errors=True)
        for leftover in (zip_part, final_zip if created_zip else None):
            if leftover is None:
                continue
            try:
                leftover.unlink()
            except OSError:
                pass
        raise
    return ExportResult(directory=final_dir, zip_path=final_zip, manifest=manifest)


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
