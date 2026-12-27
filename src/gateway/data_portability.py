"""数据可携带性：人可读导出、一键带走、记忆/知识库回导。

为什么单独一层
--------------
``account_backup`` 解决的是"换机整树认领"：口令加密、含身份、**不含任何模型 Key**
（模型配置只带提供方与模型名，换机后到「设置 → 模型与 Key」重新填）、
只能在全新实例导入。普通用户还有另一个更朴素的需求 —— **把我的东西导出成
能直接打开的文件**（Markdown / CSV / JSON），以及把导出的记忆、知识库再
导回来。

本模块只做这件事，边界写死：

* 只导出**令牌主体自己的**数据；根账号也不会因为"能看整棵树"就在这里
  带走成员的会话/记忆/员工/知识库（那是加密备份的职责，并且有二次确认）；
* 不导出任何凭据、模型 Key、密文主密钥、登录令牌、内部绝对路径；
* 会话导出是**对话文本**（带时间），不是数据库行转储；
* 记忆与知识库的导入只写当前账号，按内容去重，不覆盖现场数据；
* 所有导出/导入写审计，只记条数与格式，不记内容。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import os
import uuid
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ..kernels.identity import _accounts, get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)
from .display import UserReadableHTTPException
from functools import partial
from src.common.safe_name import safe_file_name
from src._time import utc_now_iso as _now_iso
from src.common.csv_guard import csv_safe_cell as _csv_cell
from src.common.export_value import (
    clean_export_value,
    judged_content,
    judged_export_count,
    judged_include_files,
    judged_relpath,
)
from src.common.portable_value import (
    clean_bot_config,
    judged_chunk_texts,
    judged_epoch_iso,
    judged_labels,
    judged_mapping_or_empty,
    judged_page,
    judged_rows_or_empty,
    looks_like_credential_name,
    text_or_empty,
)
from src.common.import_value import (
    MAX_KNOWLEDGE_IMPORT_DOCUMENTS,
    MAX_KNOWLEDGE_IMPORT_TEXT,
    judged_created_at,
    judged_import_rows,
    judged_import_text,
    judged_label_or,
    judged_outcome_deduplicated,
    judged_service_enabled,
    judged_tags,
)

logger = logging.getLogger(__name__)

#: 网关启动时自带的种子员工：属于基础设施，不属于"我的数据"。
_SEED_EMPLOYEE_NAME = "jarvis-default"

accounts_router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
owner_router = APIRouter(prefix="/v1/owner", tags=["owner"])
chat_router = APIRouter(prefix="/v1/chat", tags=["chat"])
knowledge_router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])
memory_router = APIRouter(prefix="/v1/memory", tags=["memory"])

#: 单文件与工作区产物的体积上限：个人导出宁可跳过并如实写进清单，也不失败。
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_FILES_BYTES = 64 * 1024 * 1024


def _iso_from_epoch(value: Any) -> str:
    return judged_epoch_iso(value)


_safe_name = partial(safe_file_name, guard_windows_reserved=True)


def _json_bytes(payload: Any) -> bytes:
    # 严格 JSON：敏感键剥离、NaN/容器清洗，绝不写非法 JSON。
    return json.dumps(
        clean_export_value(payload), ensure_ascii=False, indent=2,
        allow_nan=False,
    ).encode("utf-8")


# --------------------------------------------------------------------------- #
# 会话：人可读 Markdown
# --------------------------------------------------------------------------- #

def _conversation_markdown(session_id: str, turns: List[Dict[str, Any]]) -> str:
    turns = judged_rows_or_empty(turns)
    lines = [
        f"# 会话：{text_or_empty(session_id)}",
        "",
        f"- 导出时间（UTC）：{_now_iso()}",
        f"- 消息数：{len(turns)}",
        "",
    ]
    for item in turns:
        role = text_or_empty(item.get("role"))
        label = "我" if role == "user" else "贾维斯"
        stamp = _iso_from_epoch(item.get("created_at"))
        lines.append(f"## {label}" + (f" · {stamp}" if stamp else ""))
        lines.append("")
        lines.append(text_or_empty(item.get("content")))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _load_own_session(session_id: str, principal: str) -> List[Dict[str, Any]]:
    from .chat import _history_principal_candidates

    store = _conversation_store()
    for candidate in _history_principal_candidates(principal, session_id):
        if store.has_rows(candidate):
            return store.load_turns(candidate)
    return []


def _conversation_store():
    from src.ai.conversation_store import get_conversation_store

    return get_conversation_store()


def collect_conversations(context: AccountContext) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """返回 ``([{session_id, markdown}], manifest)``；只含当前账号自己的会话。"""
    from .chat import list_sessions

    try:
        sessions = list_sessions(
            context.principal,
            known_principals=list(context.subtree),
            # E11 §5 导出修复 2：第 1/6 条——无归属旧键会话（jarvis-{session}，
            # 无主体段）不进任何账号的导出包，包括根账号。旧键只进待归属区
            # 处置（unassigned_documents 同口径），绝不按"根可见"带进根包。
            allow_legacy=False,
        )
    except Exception:  # noqa: BLE001 - 列表失败时至少导出空清单，不阻断其它数据
        sessions = []
    files: List[Dict[str, Any]] = []
    total = 0
    for session_id in (
            [x for x in sessions if isinstance(x, str) and x]
            if isinstance(sessions, (list, tuple)) else []):
        # Space 成员门（backend-five23）：会话注册表 space_id/归属
        # 员工绑定甲 Space 且本人已被移出时，会话全文不进导出。
        from .space_guard import (agent_space_member_ok,
                                  entity_space_member_ok)

        is_root = bool(context.is_root or context.standalone)
        try:
            registry = _conversation_store().get_chat_session(
                session_id, owner_principal=context.principal)
        except Exception:  # noqa: BLE001 - 注册表读不到按无绑定旧口径
            registry = None
        registry = judged_mapping_or_empty(registry)
        if registry and not (
                entity_space_member_ok(
                    context.principal, registry.get("space_id"),
                    is_root=is_root)
                and agent_space_member_ok(
                    context.principal, registry.get("agent_id"),
                    is_root=is_root)):
            continue
        turns = _load_own_session(session_id, context.principal)
        if not turns:
            continue
        files.append(
            {
                "session_id": session_id,
                "markdown": _conversation_markdown(session_id, turns),
            }
        )
        total += len(turns)
    return files, {
        "sessions": len(files),
        "messages": total,
        # 本次导出实际使用的旧键口径（E11 §5 第 1/6 条）：无归属旧键会话
        # 不进任何账号的导出包。清单 scope 段据此生成，非写死断言。
        "allow_legacy": False,
    }


def collect_memories(principal: str) -> List[Dict[str, Any]]:
    from .account_memory import _query_entries
    from .space_guard import entity_space_member_ok, principal_is_root

    # Space 成员门（backend-five23）：被移出成员名下甲 Space 记忆
    # 不进个人导出；root/legacy 口径不变。
    is_root = principal_is_root(principal)
    return [
        entry for entry in judged_rows_or_empty(
            _query_entries((principal,), ""))
        if entity_space_member_ok(principal, entry.get("space_id"),
                                  is_root=is_root)
    ]


def _memory_markdown(principal: str, entries: List[Dict[str, Any]]) -> str:
    entries = judged_rows_or_empty(entries)
    lines = [f"# 我的记忆（{text_or_empty(principal)}）", "",
             f"- 导出时间（UTC）：{_now_iso()}",
             f"- 条数：{len(entries)}", ""]
    for entry in entries:
        lines.append(
            f"## {text_or_empty(entry.get('created_at')) or '时间未知'}")
        detail = []
        if text_or_empty(entry.get("source")):
            detail.append(f"来源：{entry['source']}")
        tags = judged_labels(entry.get("tags"))
        if tags:
            detail.append("标签：" + "、".join(tags))
        if detail:
            lines.append(" · ".join(detail))
            lines.append("")
        lines.append(text_or_empty(entry.get("text")))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def collect_employees(context: AccountContext) -> List[Dict[str, Any]]:
    """只保留 ``owner_account_id == 本人`` 的员工（根也看不到成员员工）。"""
    try:
        from .ai_management import AIStateManager, GoalViewer

        viewer = GoalViewer(
            principal=context.principal,
            subtree=(context.principal,),
            is_root=False,
            standalone=context.standalone,
        )
        rows = judged_rows_or_empty(
            AIStateManager().list_all_employees(viewer))
    except Exception:  # noqa: BLE001 - 员工库损坏不应让整包导出失败
        return []
    return [
        row for row in rows
        # E11 §5 导出候选：缺失归属的员工不再默认归调用方（旧 `or context.principal`
        # 兜底已删）。无明确所有者的员工不进任何账号的导出包，改入待归属处置
        # （与记忆 __unassigned__、知识库 unassigned_documents 同口径）；
        # 管理侧的归属解析链（_employee_owner → normalise_owner →
        # default_account_id）本次不动，只改导出过滤。
        # W4M-10：摘要层会把无归属填成默认账号，故还须 owner_explicit 为真，
        # 否则根账号（=默认账号）导出仍会带走无归属员工。
        if text_or_empty(row.get("owner_account_id")) == context.principal
        and row.get("owner_explicit") is True
        # ``jarvis-default`` 是网关自带的种子员工，不是用户数据；放进个人
        # 归档只会让用户以为"我雇了一个默认员工"。
        and text_or_empty(row.get("name")) != _SEED_EMPLOYEE_NAME
    ]


def collect_goals(context: AccountContext) -> List[Dict[str, Any]]:
    """只导出**本人**的目标（根账号在这里也只带自己的，不聚合成员）。"""
    try:
        from .ai_management import AIStateManager, GoalViewer

        viewer = GoalViewer(
            principal=context.principal,
            subtree=(context.principal,),
            is_root=False,
            standalone=context.standalone,
        )
        rows = judged_rows_or_empty(AIStateManager().list_goals(viewer))
    except Exception:  # noqa: BLE001 - 目标库损坏不应让整包导出失败
        return []
    # W4M-10：无归属目标不默认归调用方（旧 `or context.principal` 兜底已删），
    # 也不因摘要层填了默认账号就归根——只导出显式归属为本人的目标；
    # 无归属目标进待归属处置，不进任何账号的导出包。
    return [
        row for row in rows
        if text_or_empty(row.get("owner_account_id")) == context.principal
        and row.get("owner_explicit") is True
    ]


def _employees_markdown(employees: List[Dict[str, Any]]) -> str:
    employees = judged_rows_or_empty(employees)
    lines = [
        "# 我的员工",
        "",
        f"- 导出时间（UTC）：{_now_iso()}",
        f"- 员工数：{len(employees)}",
        "",
    ]
    if not employees:
        lines.append("（当前账号名下没有员工）")
    for row in employees:
        lines += [
            f"## {text_or_empty(row.get('display_name')) or text_or_empty(row.get('name')) or '未命名员工'}",
            "",
            f"- 标识：{text_or_empty(row.get('name'))}",
            f"- 角色：{text_or_empty(row.get('role_description')) or '（未填写）'}",
            f"- 状态：{text_or_empty(row.get('status_label')) or text_or_empty(row.get('status'))}",
            f"- 代理数：{judged_export_count(row.get('agent_count'))}",
            f"- 累计任务：{judged_export_count(judged_mapping_or_empty(row.get('stats')).get('total_tasks_completed'))} 完成 / "
            f"{judged_export_count(judged_mapping_or_empty(row.get('stats')).get('total_tasks_failed'))} 失败",
            f"- 能力：{'、'.join(judged_labels(row.get('default_capabilities'))) or '（未设置）'}",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


def _goals_markdown(goals: List[Dict[str, Any]]) -> str:
    goals = judged_rows_or_empty(goals)
    lines = [
        "# 我的目标",
        "",
        f"- 导出时间（UTC）：{_now_iso()}",
        f"- 目标数：{len(goals)}",
        "",
    ]
    if not goals:
        lines.append("（当前账号名下没有目标）")
    for row in goals:
        lines += [
            f"## {text_or_empty(row.get('natural_language')).strip() or text_or_empty(row.get('goal_id')) or '未命名目标'}",
            "",
            f"- 目标 id：{text_or_empty(row.get('goal_id'))}",
            f"- 状态：{text_or_empty(row.get('state'))}",
            f"- 创建时间：{text_or_empty(row.get('created_at'))}",
            f"- 任务：{judged_export_count(row.get('task_count'))} 个，"
            f"完成 {judged_export_count(row.get('completed_tasks'))}，失败 {judged_export_count(row.get('failed_tasks'))}",
        ]
        if text_or_empty(row.get("error")):
            lines.append(f"- 失败原因：{row['error']}")
        if text_or_empty(row.get("assigned_employee")):
            lines.append(f"- 负责员工：{row['assigned_employee']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def collect_decisions(principal: str) -> List[Dict[str, Any]]:
    """决定规则（E11 导出补齐）：只导本人规则。"""
    try:
        from .account_memory import list_decisions

        return judged_rows_or_empty(list_decisions(principal))
    except Exception:  # noqa: BLE001 - 规则库损坏不应让整包导出失败
        return []


def collect_bots(context: AccountContext) -> List[Dict[str, Any]]:
    """工作台 Bot（E11 导出补齐）：只导本人 Bot 配置，不含凭据/头像二进制。"""
    try:
        from src.workbench.store import get_workbench_store

        bots = get_workbench_store().list_bots([context.principal])
    except Exception:  # noqa: BLE001
        return []
    cleaned: List[Dict[str, Any]] = []
    for bot in judged_rows_or_empty(bots):
        owner = (text_or_empty(bot.get("owner_account_id"))
                 or text_or_empty(bot.get("owner")))
        if owner != context.principal:
            continue
        # Space 成员门（backend-five23，space_guard 单权威）：
        # 被移出成员名下甲 Space Bot 配置不进个人导出。
        from .space_guard import agent_space_member_ok

        if not agent_space_member_ok(
                context.principal, bot.get("id"),
                is_root=bool(context.is_root or context.standalone)):
            continue
        cleaned.append(clean_bot_config(bot))
    return cleaned


def collect_enterprise_knowledge(
    context: AccountContext,
) -> List[Dict[str, Any]]:
    """企业知识库（E11 导出补齐）：只导本人上传的文档全文。

    团队/企业可见的他人文档不借个人导出带走（共享须走 §5 授权）。
    """
    try:
        from src.ai.knowledge import service as enterprise_service
        from src.ai.knowledge.service import Viewer

        viewer = Viewer(
            principal=context.principal,
            subtree=(context.principal,),
            is_root=False,
        )
        documents: List[Dict[str, Any]] = []
        offset = 0
        while True:
            page = enterprise_service.list_documents(
                viewer, limit=200, offset=offset
            )
            rows, total = judged_page(page)
            for row in rows:
                if text_or_empty(row.get("owner_account_id")) != context.principal:
                    continue
                # Space 成员门（backend-five23）：被移出成员名下甲
                # Space 企业文档全文不进个人导出。
                from .space_guard import entity_space_member_ok

                if not entity_space_member_ok(
                        context.principal, row.get("space_id"),
                        is_root=bool(context.is_root
                                     or context.standalone)):
                    continue
                detail = judged_mapping_or_empty(
                    enterprise_service.get_document(
                        viewer, text_or_empty(row.get("id")),
                        include_text=True))
                documents.append({
                    "document_id": text_or_empty(row.get("id")),
                    "title": text_or_empty(row.get("title")),
                    "owner_account_id": context.principal,
                    "visibility": text_or_empty(row.get("visibility")) or None,
                    "category_path": judged_labels(row.get("category_path")),
                    "source_type": text_or_empty(row.get("source_type")),
                    "text": text_or_empty(detail.get("text")),
                })
            offset += len(rows)
            if not rows or offset >= total:
                break
        return documents
    except Exception:  # noqa: BLE001 - 企业库未启用不应让整包导出失败
        return []


def collect_usage(principal: str) -> Dict[str, Any]:
    from .account_usage import usage_summary

    return judged_mapping_or_empty(
        usage_summary(principal, include_callers=False, owners=(principal,)))


def collect_account_settings(principal: str) -> Dict[str, Any]:
    """账号侧真实存在的设置；界面偏好存在浏览器里，这里如实说明。"""
    custody: Dict[str, Any] = {"enabled": False, "updated_at": ""}
    try:
        from .account_memory import _connect

        with _connect() as connection:
            row = connection.execute(
                "SELECT enabled, updated_at FROM account_memory_custody WHERE owner = ?",
                (principal,),
            ).fetchone()
        if row is not None:
            custody = {
                "enabled": row["enabled"] is True or row["enabled"] == 1,
                "updated_at": text_or_empty(row["updated_at"]),
            }
    except Exception:  # noqa: BLE001 - 设置缺失不应阻断导出
        pass
    return {
        "note": "这里只有账号标识与服务端真实保存的设置；主题等界面偏好保存在浏览器 localStorage。",
        "account": {"principal": principal},
        "memory_custody": custody,
    }


def _usage_csv(summary: Dict[str, Any]) -> str:
    summary = judged_mapping_or_empty(summary)
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["类型", "Key 归属", "调用次数", "输入 tokens", "输出 tokens", "总 tokens"])
    for row in judged_rows_or_empty(summary.get("by_key_owner")):
        writer.writerow([
            "按 Key 归属",
            _csv_cell(text_or_empty(row.get("key_owner")) or "（无归属）"),
            judged_export_count(row.get("calls")),
            judged_export_count(row.get("tokens_in")),
            judged_export_count(row.get("tokens_out")),
            judged_export_count(row.get("total_tokens")),
        ])
    writer.writerow([
        "合计",
        _csv_cell(text_or_empty(summary.get("principal"))),
        judged_export_count(summary.get("calls")),
        judged_export_count(summary.get("tokens_in")),
        judged_export_count(summary.get("tokens_out")),
        judged_export_count(summary.get("total_tokens")),
    ])
    return stream.getvalue()


# --------------------------------------------------------------------------- #
# 知识库：导出 / 回导
# --------------------------------------------------------------------------- #

def _knowledge_scope(context: AccountContext):
    """个人导出的知识库范围：所有账号一律只导出令牌主体自己的文档。

    日常读接口（列表/检索/分块）按"知识库是账号自有资产"只给本人；个人
    导出与之一致——根账号也不会因为"能看整棵树"就在这里带走成员的知识库
    （模块 docstring 原文）。``docs/account-hierarchy.md`` 第 21 条的"主账号
    导出核心数据迁移包 = 整棵树"指的是口令加密的 JARVIS 核心数据迁移包（Core Data Migration Package，``account_backup``，
    导出前二次确认），不是本模块的人可读个人导出；旧版这里把 §21 套用到
    个人导出，是误引，根分支已删除。

    无归属历史文档（``include_unowned=False``）不进任何账号的导出包，只进
    ``unassigned_documents`` 待归属区处置。

    单机部署（``standalone``）除外：没有账号树、无其他账号，遗留的无归属
    文档就是该唯一用户的历史，沿用老口径（``include_unowned=True``、
    ``owns_legacy=True``、``unowned_writes=True``）。
    """
    from src.knowledge.documents import KnowledgeScope

    if context.standalone:
        return KnowledgeScope(
            principal=context.principal,
            owners=(context.principal,),
            include_unowned=True,
            owns_legacy=True,
            unowned_writes=True,
        )
    return KnowledgeScope(
        principal=context.principal,
        owners=(context.principal,),
        include_unowned=False,
        owns_legacy=False,
    )


def _strip_owner_prefix(document_id: str, principal: str) -> str:
    from src.knowledge.documents import _owner_token

    raw = str(document_id or "")
    prefix = f"{_owner_token(principal)}--"
    return raw[len(prefix):] if raw.startswith(prefix) else raw


def export_knowledge(
    context: AccountContext, service: Optional[Any] = None
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """把当前账号的文档还原成**文本**（chunk 拼接），可再次 ingest。"""
    from .space_guard import entity_space_member_ok, principal_is_root

    if service is None:
        from src.knowledge.documents import get_knowledge_service

        service = get_knowledge_service()
    scope = _knowledge_scope(context)
    documents: List[Dict[str, Any]] = []
    offset = 0
    while True:
        page = service.list_documents(limit=200, offset=offset, scope=scope)
        rows, total = judged_page(page)
        for row in rows:
            document_id = text_or_empty(row.get("document_id"))
            if not document_id:
                continue
            # Space 成员门（backend-five23）：自有甲 Space 文档在
            # 被移出后不进个人导出；§5 授权共享文档走显式授权口径。
            if not entity_space_member_ok(
                    context.principal, row.get("space_id"),
                    is_root=bool(context.is_root or context.standalone)):
                continue
            texts = judged_chunk_texts(judged_mapping_or_empty(
                service.document_chunks(document_id, scope=scope)
            ).get("chunks"))
            text = "\n\n".join(texts)
            documents.append(
                {
                    "document_id": _strip_owner_prefix(document_id, context.principal),
                    "title": text_or_empty(row.get("title")),
                    "source": text_or_empty(row.get("source")),
                    "chunks": len(texts),
                    "text": text,
                    # §5 第 4 条：保留原始所有者；自有文档授权记录为空。
                    "owner_account_id": context.principal,
                    "authorization": None,
                }
            )
        offset += len(rows)
        if not rows or offset >= total:
            break
    # §5 第 4 条：经原所有者明确授权的共享文档。授权在导出时由服务端
    # 检查（active_grants_for 只返回未撤销、未过期的授权）；逐篇保留
    # 原始所有者、来源与授权记录。无授权的他人文档绝不进入个人导出。
    shared_count = 0
    authorization_sources: List[Dict[str, Any]] = []
    if not context.standalone:
        from src.knowledge.documents import KnowledgeScope

        from .export_authorization import (
            SCOPE_KNOWLEDGE_DOCUMENT,
            active_grants_for,
        )

        seen = {
            (str(d.get("owner_account_id") or ""), str(d.get("document_id") or ""))
            for d in documents
        }
        for grant in judged_rows_or_empty(
                active_grants_for(context.principal)):
            owner = text_or_empty(grant.get("owner"))
            if not owner or owner == context.principal:
                continue
            owner_scope = KnowledgeScope(
                principal=owner, owners=(owner,),
                include_unowned=False, owns_legacy=False,
            )
            wanted = text_or_empty(grant.get("document_id"))
            offset = 0
            grant_docs = 0
            while True:
                page = service.list_documents(
                    limit=200, offset=offset, scope=owner_scope
                )
                rows, total = judged_page(page)
                for row in rows:
                    document_id = text_or_empty(row.get("document_id"))
                    if not document_id:
                        continue
                    bare_id = _strip_owner_prefix(document_id, owner)
                    if (
                        grant.get("scope_type") == SCOPE_KNOWLEDGE_DOCUMENT
                        and wanted not in (document_id, bare_id)
                    ):
                        continue
                    if (owner, bare_id) in seen:
                        continue
                    # Space 成员门（backend-five25）：授权共享不越
                    # Space——space-bound 文档须授权方与被授权方
                    # 导出时同为该 Space 成员（被移出任一方即不进
                    # 包，撤销/过期沿 active_grants_for）；root
                    # 被授权不限域、legacy 文档沿授权口径不变。
                    if not (context.is_root or context.standalone) and not (
                            entity_space_member_ok(
                                context.principal, row.get("space_id"))
                            and entity_space_member_ok(
                                owner, row.get("space_id"),
                                is_root=principal_is_root(owner))):
                        continue
                    texts = judged_chunk_texts(judged_mapping_or_empty(
                        service.document_chunks(
                            document_id, scope=owner_scope)
                    ).get("chunks"))
                    documents.append({
                        "document_id": bare_id,
                        "title": text_or_empty(row.get("title")),
                        "source": text_or_empty(row.get("source")),
                        "chunks": len(texts),
                        "text": "\n\n".join(texts),
                        "owner_account_id": owner,
                        "authorization": {
                            "grant_id": grant.get("grant_id"),
                            "granted_by": owner,
                            "grantee": context.principal,
                            "scope_type": grant.get("scope_type"),
                            "granted_at": grant.get("created_at"),
                            "expires_at": grant.get("expires_at") or None,
                        },
                    })
                    seen.add((owner, bare_id))
                    shared_count += 1
                    grant_docs += 1
                offset += len(rows)
                if not rows or offset >= total:
                    break
            authorization_sources.append({
                "grant_id": grant.get("grant_id"),
                "owner": owner,
                "scope_type": grant.get("scope_type"),
                "document_id": wanted or None,
                "granted_at": grant.get("created_at"),
                "expires_at": grant.get("expires_at") or None,
                "documents_exported": grant_docs,
            })
    # 本次导出实际使用的知识库范围（清单 scope 段据此生成，非写死断言）。
    return documents, {
        "documents": len(documents),
        "owners": list(scope.owners or []),
        "include_unowned": bool(scope.include_unowned),
        "shared_documents": shared_count,
        "authorization_sources": authorization_sources,
    }


def _knowledge_markdown(doc: Dict[str, Any]) -> str:
    doc = judged_mapping_or_empty(doc)
    auth = judged_mapping_or_empty(doc.get("authorization"))
    lines = [
        f"# {text_or_empty(doc.get('title')) or text_or_empty(doc.get('document_id')) or '未命名文档'}",
        "",
        f"- 文档 id：{text_or_empty(doc.get('document_id'))}",
        f"- 来源：{text_or_empty(doc.get('source'))}",
        f"- 原始所有者：{text_or_empty(doc.get('owner_account_id'))}",
        *(
            [f"- 导出授权：{text_or_empty(auth.get('granted_by'))} 于 "
             f"{text_or_empty(auth.get('granted_at'))} 授予"
             f"（授权 id {text_or_empty(auth.get('grant_id'))}）"]
            if auth else []
        ),
        f"- 分块数：{judged_export_count(doc.get('chunks'))}",
        f"- 导出时间（UTC）：{_now_iso()}",
        "",
        text_or_empty(doc.get("text")),
    ]
    return "\n".join(lines).rstrip() + "\n"


class KnowledgeImportRequest(BaseModel):
    documents: List[Dict[str, Any]] = Field(
        default_factory=list, max_length=MAX_KNOWLEDGE_IMPORT_DOCUMENTS)


def import_knowledge(
    context: AccountContext,
    documents: List[Dict[str, Any]],
    service: Optional[Any] = None,
) -> Dict[str, Any]:
    """把导出 JSON 里的文档重新 ingest 到**当前账号**，按内容去重。"""
    from src.knowledge.embedding import EmbeddingUnavailableError

    rows = judged_import_rows(documents)
    if rows is None:
        raise deny(400, "KNOWLEDGE_IMPORT_INVALID", "导入文档格式不对")
    if not rows:
        raise deny(400, "KNOWLEDGE_IMPORT_EMPTY", "没有可导入的文档")
    if len(rows) > MAX_KNOWLEDGE_IMPORT_DOCUMENTS:
        raise deny(400, "KNOWLEDGE_IMPORT_TOO_MANY",
                   f"一次最多导入 {MAX_KNOWLEDGE_IMPORT_DOCUMENTS} 篇文档，请分批")
    documents = rows
    if service is None:
        from src.knowledge.documents import get_knowledge_service

        service = get_knowledge_service()
    status = service.status()
    if not judged_service_enabled(status):
        # 原因由知识库服务给出（如"没有可用的 embedding provider，请启动
        # Ollama…"），是照着做就能恢复的运维文案；安全闸仍会兜住路径/SQL。
        reason = status.get("reason") if isinstance(status, dict) else None
        raise UserReadableHTTPException(
            status_code=503,
            detail=f"{judged_label_or(reason, '知识库不可用')}",
        )
    scope = _knowledge_scope(context)
    imported = 0
    deduplicated = 0
    skipped = 0
    errors: List[str] = []
    for index, doc in enumerate(documents):
        if not isinstance(doc, dict):
            skipped += 1
            continue
        text = judged_import_text(doc.get("text"), MAX_KNOWLEDGE_IMPORT_TEXT)
        if text is None:
            skipped += 1
            continue
        doc_id = judged_label_or(doc.get("document_id"),
                                 f"import-{index + 1}", cap=256)
        try:
            outcome = service.ingest(
                text,
                doc_id=_strip_owner_prefix(doc_id, context.principal),
                metadata={
                    "source": judged_label_or(doc.get("source"), "import",
                                              cap=256),
                    "title": judged_label_or(doc.get("title"), "", cap=512),
                    "imported_from": "jarvis.knowledge.export.v1",
                },
                owner_account_id=scope.write_owner,
            )
        except EmbeddingUnavailableError as exc:
            logger.warning("knowledge import: embedding unavailable: %s", exc)
            # 可操作：等恢复后重试即可，不含内部细节 → 允许原样透传。
            raise UserReadableHTTPException(
                status_code=503, detail="知识库暂时不可用，请稍后重试。"
            ) from exc
        except Exception as exc:  # noqa: BLE001 - 单篇失败不拖垮整批
            logger.warning("knowledge import failed for %s: %s", doc_id, exc)
            errors.append(f"{doc_id}: 导入失败")
            skipped += 1
            continue
        dedup = judged_outcome_deduplicated(outcome)
        if dedup is None:
            errors.append(f"{doc_id}: 导入失败")
            skipped += 1
        elif dedup:
            deduplicated += 1
        else:
            imported += 1
    get_identity_manager().record_event(
        action="knowledge.import",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={
            "submitted": len(documents),
            "imported": imported,
            "deduplicated": deduplicated,
            "skipped": skipped,
            "errors": len(errors),
        },
    )
    return {
        "ok": True,
        "submitted": len(documents),
        "imported": imported,
        "deduplicated": deduplicated,
        "skipped": skipped,
        "errors": errors,
    }


# --------------------------------------------------------------------------- #
# 记忆：回导
# --------------------------------------------------------------------------- #

#: 记忆回导上限（memory-sweep2）：条数/单条正文/标签与写入口同闸
#: 量级。回导是批量恢复，正文上限宽于单条写入口（8000），但绝不
#: 无界——此前任意大 entries/text/tags 可直落库绕过全部写上限。
MAX_MEMORY_IMPORT_ENTRIES = 10000
MAX_MEMORY_IMPORT_TEXT = 100000


class MemoryImportRequest(BaseModel):
    entries: List[Dict[str, Any]] = Field(
        default_factory=list, max_length=MAX_MEMORY_IMPORT_ENTRIES)


def import_memories(context: AccountContext, entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """把导出 JSON 的记忆条目写回**当前账号**；按（正文, 来源, 时间, Space）去重。

    Space 归属随导出保留（memory-system-next）：条目带 ``space_id``
    且导入者是该 Space 成员（或 root）才原样落回该 Space；非成员/
    Space 不存在一律 fail-closed 降为 global_legacy（``space_id=''``）
    并计数 ``space_downgraded``，绝不凭导入文件把记忆种进他人 Space，
    也不静默丢条。旧导出无 ``space_id`` 字段沿 legacy 口径。
    """
    from .account_memory import _connect
    from .space_guard import entity_space_member_ok

    rows = judged_import_rows(entries)
    if rows is None:
        raise deny(400, "MEMORY_IMPORT_INVALID", "导入记忆格式不对")
    if not rows:
        raise deny(400, "MEMORY_IMPORT_EMPTY", "没有可导入的记忆")
    entries = rows
    if len(entries) > MAX_MEMORY_IMPORT_ENTRIES:
        raise deny(400, "MEMORY_IMPORT_TOO_MANY",
                   f"一次最多导入 {MAX_MEMORY_IMPORT_ENTRIES} 条记忆，请分批")
    imported = 0
    skipped = 0
    space_downgraded = 0
    with _connect() as connection:
        for row in entries:
            if not isinstance(row, dict):
                skipped += 1
                continue
            text = judged_import_text(row.get("text"), MAX_MEMORY_IMPORT_TEXT)
            if text is None:
                skipped += 1
                continue
            source = judged_label_or(row.get("source"), "import", cap=64)
            created_at = judged_created_at(row.get("created_at")) or _now_iso()
            claimed_space = judged_label_or(row.get("space_id"), "", cap=128)
            space_id = claimed_space
            if claimed_space and not entity_space_member_ok(
                    context.principal, claimed_space,
                    is_root=context.is_root):
                space_id = ""
                space_downgraded += 1
            existing = connection.execute(
                "SELECT 1 FROM account_memory_entries "
                "WHERE owner = ? AND text = ? AND source = ? AND created_at = ? "
                "AND space_id = ? LIMIT 1",
                (context.principal, text, source, created_at, space_id),
            ).fetchone()
            if existing is not None:
                skipped += 1
                continue
            tags = judged_tags(row.get("tags"))
            connection.execute(
                "INSERT INTO account_memory_entries "
                "(id, owner, text, source, tags, created_at, space_id,"
                " legacy_registered_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    context.principal,
                    text,
                    source,
                    json.dumps(tags, ensure_ascii=False),
                    created_at,
                    space_id,
                    _now_iso() if not space_id else None,
                ),
            )
            imported += 1
        connection.commit()
    get_identity_manager().record_event(
        action="memory.import",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"submitted": len(entries), "imported": imported,
                 "skipped": skipped, "space_downgraded": space_downgraded},
    )
    return {"ok": True, "submitted": len(entries), "imported": imported,
            "skipped": skipped, "space_downgraded": space_downgraded}


# --------------------------------------------------------------------------- #
# 工作区产物（只带自己名下的文件）
# --------------------------------------------------------------------------- #

def collect_workspace_files(context: AccountContext) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    from src.ai.workspace import workspace_root
    from .ai_management import AIStateManager

    root = workspace_root()
    manager = AIStateManager()
    index = manager.artifact_owner_index()
    # 产物 Space 门（backend-five24）：引用 goal 指派 space-bound
    # 员工时被移出成员不带走；root 本人导出不限域。
    goal_index = {} if context.is_root else manager.artifact_goal_index()
    entries: List[Dict[str, Any]] = []
    skipped: List[str] = []
    # 跳过原因与 skipped 同步记录（路径 + 原因），供清单如实说明；他人的
    # 文件不进此表（见下文注释）。skipped 保留纯路径列表以兼容旧清单。
    skipped_reasons: List[Dict[str, str]] = []
    protected: List[str] = []
    total = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name for name in dirnames
            if name not in (".git", "__pycache__", "node_modules")
        ]
        dirnames[:] = [
            name for name in dirnames
            if not os.path.islink(os.path.join(dirpath, name))
        ]
        for name in filenames:
            absolute = os.path.join(dirpath, name)
            if os.path.islink(absolute):
                # 符号链接可指向工作区外凭据文件，绝不跟随带走。
                rel_link = str(os.path.relpath(absolute, root)).replace(
                    "\\", "/").strip("/")
                skipped.append(rel_link)
                skipped_reasons.append(
                    {"path": rel_link, "reason": "symlink"})
                continue
            rel = str(os.path.relpath(absolute, root)).replace("\\", "/").strip("/")
            if _looks_like_credential(name):
                # 人可读导出不含任何凭据：哪怕文件落在用户产物目录里也跳过。
                protected.append(rel)
                skipped_reasons.append({"path": rel, "reason": "credential-like-name"})
                continue
            owners = set(index.get(rel, set()))
            # 公共文件和他人的产物一律不带走（个人导出的是"我的数据"）。
            # 注意：他人的文件只静默跳过，路径绝不记进清单（不泄露无权访问
            # 的数据内容，E11 §5 第 8 条）。
            if context.principal not in owners:
                continue
            if not context.is_root:
                from .space_guard import artifact_goals_space_member_ok

                if not artifact_goals_space_member_ok(
                        context.principal, goal_index.get(rel)):
                    continue
            try:
                stat = os.stat(absolute)
            except OSError:
                skipped.append(rel)
                skipped_reasons.append({"path": rel, "reason": "stat-error"})
                continue
            if stat.st_size > MAX_FILE_BYTES:
                skipped.append(rel)
                skipped_reasons.append({"path": rel, "reason": "oversize-single-file"})
                continue
            if total + stat.st_size > MAX_FILES_BYTES:
                skipped.append(rel)
                skipped_reasons.append({"path": rel, "reason": "total-cap"})
                continue
            try:
                with open(absolute, "rb") as handle:
                    raw = handle.read()
            except OSError:
                skipped.append(rel)
                skipped_reasons.append({"path": rel, "reason": "read-error"})
                continue
            entries.append({"path": rel, "size": len(raw), "content": raw})
            total += len(raw)
    return entries, {
        "files": len(entries),
        "bytes": total,
        "skipped": skipped,
        "skipped_credentials": protected,
        "skipped_reasons": skipped_reasons,
    }


def _looks_like_credential(name: str) -> bool:
    """按文件名识别凭据：人可读导出绝不带 Key、口令或恢复码。"""
    return looks_like_credential_name(name)


# --------------------------------------------------------------------------- #
# 个人数据导出 ZIP
# --------------------------------------------------------------------------- #

class ExportAllRequest(BaseModel):
    include_files: bool = Field(True, description="是否带上自己名下的工作区产物")


def _export_contains_foreign_data(
    context: AccountContext,
    memories: List[Dict[str, Any]],
    goals: List[Dict[str, Any]],
    employees: List[Dict[str, Any]],
    knowledge: List[Dict[str, Any]],
) -> bool:
    """按本次实际导出内容判定包内是否含他人账号数据（清单 tripwire）。

    不是写死断言：逐项复核已导出 payload 的归属字段——记忆/目标/员工的
    owner 字段必须等于令牌主体；知识库文档 id 不得带有子树内其他账号的
    owner 前缀（_strip_owner_prefix 只剥调用方自己的前缀，他人前缀会残留）。
    任一命中即返回 True，清单就不再宣称"不含他人数据"。会话无法从 payload
    复核归属（Markdown 无 owner 字段），其口径由 scope 段的
    conversations_allow_legacy（本次实际传参）佐证。
    """
    from src.knowledge.documents import _owner_token

    own = text_or_empty(context.principal)
    for entry in judged_rows_or_empty(memories):
        owner = entry.get("owner")
        if owner not in (None, "") and text_or_empty(owner) != own:
            return True
    # W4M-10 tripwire 联动：目标/员工只要不是"显式归属为本人"就触发——
    # 无归属行（空 owner 或 owner_explicit 非真）混进包里，清单就不再
    # 宣称"不含他人/无归属数据"。
    for row in judged_rows_or_empty(goals):
        if text_or_empty(row.get("owner_account_id")) != own or row.get("owner_explicit") is not True:
            return True
    for row in judged_rows_or_empty(employees):
        if text_or_empty(row.get("owner_account_id")) != own or row.get("owner_explicit") is not True:
            return True
    subtree = context.subtree if isinstance(
        context.subtree, (list, tuple)) else ()
    foreign_prefixes = tuple(
        f"{_owner_token(p)}--" for p in subtree
        if isinstance(p, str) and p != own
    )
    for doc in judged_rows_or_empty(knowledge):
        doc_id = text_or_empty(doc.get("document_id"))
        if any(doc_id.startswith(prefix) for prefix in foreign_prefixes):
            return True
        # §5 第 4 条：他人文档只有带有效授权记录（授权方=原始所有者、
        # 被授权方=本人）才不算"他人数据混入"；无授权即 tripwire。
        doc_owner = text_or_empty(doc.get("owner_account_id"))
        if doc_owner and doc_owner != own:
            auth = judged_mapping_or_empty(doc.get("authorization"))
            if not (
                text_or_empty(auth.get("grant_id"))
                and text_or_empty(auth.get("granted_by")) == doc_owner
                and text_or_empty(auth.get("grantee")) == own
            ):
                return True
    return False


def build_export_archive(
    context: AccountContext,
    *,
    include_files: bool = True,
    knowledge_service: Optional[Any] = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """组装 ZIP，返回 ``(bytes, manifest)``。所有成员按账号过滤并如实计数。"""
    include_files = judged_include_files(include_files)
    principal = text_or_empty(context.principal)
    conversations, conversation_manifest = collect_conversations(context)
    memories = collect_memories(principal)
    goals = collect_goals(context)
    employees = collect_employees(context)
    decisions = collect_decisions(principal)
    bots = collect_bots(context)
    enterprise_knowledge = collect_enterprise_knowledge(context)
    archived_goals = sum(
        1 for g in judged_rows_or_empty(goals) if g.get("archived") is True)
    usage = judged_mapping_or_empty(collect_usage(principal))
    knowledge: List[Dict[str, Any]] = []
    knowledge_status = "ok"
    # 知识库不可用时 scope 未取到，记 None（清单 scope 段如实写"本次未取到"）。
    knowledge_manifest: Dict[str, Any] = {
        "documents": 0, "owners": None, "include_unowned": None,
    }
    try:
        knowledge, knowledge_manifest = export_knowledge(context, service=knowledge_service)
    except Exception:  # noqa: BLE001 - 知识库未启用/向量库不可用时不阻断整包
        knowledge_status = "unavailable"
    files, file_manifest = (
        collect_workspace_files(context) if include_files else ([], {
            "files": 0, "bytes": 0, "skipped": [],
            "skipped_credentials": [], "skipped_reasons": [],
        })
    )
    # 清单按本次实际内容生成（E11 §5 第 8 条）：other_accounts_data 与
    # sqlite_files 由已导出 payload 实测，不是写死断言。
    other_accounts_data = _export_contains_foreign_data(
        context, memories, goals, employees, knowledge
    )
    sqlite_files = any(
        text_or_empty(entry.get("path")).lower().endswith(
            (".sqlite", ".sqlite3", ".db"))
        for entry in judged_rows_or_empty(files)
    )
    not_included = []
    if other_accounts_data:
        not_included.append(
            "本次导出含有他人账号数据（见 privacy.other_accounts_data），"
            "不在排除清单内"
        )
    else:
        not_included.append("别人的会话、记忆、目标、员工、知识库与文件")
    not_included.append("模型 Key、登录令牌、恢复码与任何凭据（连疑似凭据的产物文件也会被跳过）")
    if sqlite_files:
        not_included.append(
            "本机安装路径（数据库文件除外：工作区产物中含数据库文件，见 files/ 清单）"
        )
    else:
        not_included.append("本机安装路径与内部数据库文件（.sqlite/.db）")
    if not include_files:
        not_included.append("工作区产物（本次导出未选择包含，include_files=false）")

    # §5 第 8 条余项：逐项排除记录（类别/原因/计数）。计数只给不泄露
    # 无权内容的类别：凭据/超限等本机跳过项给实数；他人数据与无归属
    # 内容不枚举、不计数（count=null），只写排除原因，避免清单反成
    # 探知他人数据规模的通道。授权来源取本次实际生效的授权记录。
    exclusions: List[Dict[str, Any]] = [
        {
            "category": "other_accounts",
            "reason": "他人账号的会话/记忆/目标/员工/知识库/文件不进个人导出；"
                      "共享知识库仅在原所有者明确授权时按授权记录纳入",
            "count": None,
        },
        {
            "category": "unassigned",
            "reason": "无明确所有者的内容进待归属处置，不进任何账号的导出包",
            "count": None,
        },
        {
            "category": "credentials",
            "reason": "模型 Key/登录令牌/恢复码与疑似凭据文件一律排除",
            "count": len(file_manifest.get("skipped_credentials") or []),
        },
    ]
    _skip_reason_counts: Dict[str, int] = {}
    for item in file_manifest.get("skipped_reasons") or []:
        reason = str(item.get("reason") or "unknown")
        if reason == "credential-like-name":
            continue
        _skip_reason_counts[reason] = _skip_reason_counts.get(reason, 0) + 1
    for reason, count in sorted(_skip_reason_counts.items()):
        exclusions.append({
            "category": "workspace_files", "reason": reason, "count": count,
        })
    if not include_files:
        exclusions.append({
            "category": "workspace_files",
            "reason": "include_files=false（本次导出未选择包含工作区产物）",
            "count": None,
        })
    if knowledge_status != "ok":
        exclusions.append({
            "category": "knowledge",
            "reason": "知识库本次不可用，未包含",
            "count": None,
        })
    authorization_sources = knowledge_manifest.get("authorization_sources") or []

    manifest = {
        "format": "jarvis.personal-data.export.v1",
        "exported_at": _now_iso(),
        "principal": principal,
        "privacy": {
            "other_accounts_data": other_accounts_data,
            "credentials_or_keys": False,
            "recovery_codes": False,
            "absolute_paths": False,
            "login_tokens": False,
            "sqlite_files": sqlite_files,
        },
        # 本次导出实际使用的范围参数（取自各收集器本次返回的 manifest，
        # 非写死断言）；knowledge_* 为 None 表示知识库本次不可用、未取到。
        "scope": {
            "principal": principal,
            "knowledge_owners": knowledge_manifest.get("owners"),
            "knowledge_include_unowned": knowledge_manifest.get("include_unowned"),
            "conversations_allow_legacy": conversation_manifest.get("allow_legacy"),
            "include_files": bool(include_files),
        },
        "contents": {
            "conversations": conversation_manifest,
            "memories": len(memories),
            "goals": len(goals),
            "archived_goals": archived_goals,
            "employees": len(employees),
            "decisions": len(decisions),
            "bots": len(bots),
            "enterprise_knowledge": len(enterprise_knowledge),
            "knowledge": len(knowledge),
            "knowledge_status": knowledge_status,
            "usage_calls": judged_export_count(usage.get("calls")),
            "files": {**file_manifest, "include_files": bool(include_files)},
        },
        # 明确双向边界：只有记忆与知识库能导回；其余是人可读归档。
        "import_supported": {
            "memories": {"endpoint": "POST /v1/memory/import", "format": "json"},
            "knowledge": {"endpoint": "POST /v1/knowledge/import", "format": "json"},
        },
        "read_only_archive": [
            "conversations",
            "goals",
            "employees",
            "usage",
            "settings",
            "files",
        ],
        "migration_hint": (
            "想把核心数据迁移到另一台机器（会话、目标、员工等清单列明类别）请用 JARVIS 核心数据迁移包（Core Data Migration Package）："
            "python -m src.cli backup create --encrypt --password \"你的口令\"；"
            "模型 Key 不随包，换机后重新填写；13 类 store 整类与表级漏项为 V1.0 有记录例外、不随包迁移（见核心数据迁移包 manifest 披露）。这个 ZIP 只用于阅读与回导记忆/知识库。"
        ),
        "included_categories": ["conversations", "memories", "goals", "employees", "decisions", "bots", "enterprise_knowledge", "knowledge", "usage"] + (["workspace_files"] if include_files else []),
        "excluded_categories": [e["category"] for e in exclusions],
        "exclusion_reasons": exclusions,
        "data_ownership": {"principal": principal, "ownership_zh": "仅导出人本人拥有的数据；共享知识库仅按原所有者明确授权记录纳入。", "ownership_en": "Only data owned by the exporter; shared knowledge only under the original owner's explicit authorization record."},
        "authorization_scope": {"authorization_sources": authorization_sources, "authorization_zh": "个人导出只导本人；组织级管理员导出为独立功能，不与个人导出混合。", "authorization_en": "Personal export covers the exporter only; organization-admin export is a separate feature."},
        "version_compatibility": {"format": "jarvis.personal-data.export.v1", "compatibility_zh": "记忆与知识库可回导；其余为人可读归档。跨机核心数据迁移请用 JARVIS 核心数据迁移包并保持两端同版本。", "compatibility_en": "Memories and knowledge can be re-imported; the rest is a human-readable archive. Use the Core Data Migration Package with the same version on both ends."},
        "not_included": not_included,
        # §5 第 4/8 条：本次实际生效的共享授权来源与逐项排除记录。
        "authorization_sources": authorization_sources,
        "exclusions": exclusions,
    }

    readme = "\n".join([
        "# 我的数据导出",
        "",
        f"- 账号：{principal}",
        f"- 导出时间（UTC）：{manifest['exported_at']}",
        "- 本目录是人可读归档：直接双击 Markdown 就能看，不需要任何程序。",
        "",
        "> **想把核心数据迁移到另一台机器？请用 JARVIS 核心数据迁移包（Core Data Migration Package），而不是这个 ZIP。**",
        ">",
        "> 这个 ZIP 只用于阅读与回导记忆/知识库；会话、目标、员工清单、模型 Key",
        "> 不会随它迁移。模型 Key 不随迁移包，换机后重新填写；13 类 store 整类与表级漏项为 V1.0 有记录例外、不随包迁移。核心数据迁移请执行：",
        ">",
        "> `python -m src.cli backup create --encrypt --password \"你的口令\"`",
        ">",
        "> 然后把生成的加密备份文件拷到新机器导入（图形界面：系统设置 → 备份与迁移）。",
        "",
        "## 包含什么",
        "",
        f"- 会话：{conversation_manifest['sessions']} 个，共 {conversation_manifest['messages']} 条消息"
        "（conversations/*.md，每段对话带时间）",
        f"- 记忆：{len(memories)} 条（memories.md / memories.json）",
        f"- 目标：{len(goals)} 个（goals.md / goals.json）",
        f"- 员工：{len(employees)} 个（employees.md / employees.json，只含你自己的）",
        f"- 知识库：{len(knowledge)} 篇"
        + ("（knowledge/*.md 供阅读；knowledge.json 可回导）"
           if knowledge_status == "ok" else "（知识库不可用，本次未包含）"),
        "- 用量：usage.csv / usage.json（按 Key 归属汇总）",
        f"- 工作区产物：{file_manifest['files']} 个（files/ 目录，只含归属你的文件）"
        + ("（本次未选择包含）" if not include_files else ""),
        "- 每个文件是什么：见 INDEX.md（索引页）。",
        "",
        "## 不包含什么",
        "",
        # 与 manifest not_included 同一来源渲染，不再各写一套（旧版两处
        # 写死且措辞不一，是清单写假话的温床）。
        *[
            "- " + item + ("。" if i == len(not_included) - 1 else "；")
            for i, item in enumerate(not_included)
        ],
        "",
        "## 能不能导回来：只有两项可以",
        "",
        "| 数据 | 能否导回 | 怎么做 |",
        "| ---- | -------- | ------ |",
        "| 记忆 | 可以 | 把 memories.json 提交到 `POST /v1/memory/import` |",
        "| 知识库 | 可以 | 把 knowledge.json 提交到 `POST /v1/knowledge/import`（需已配置向量化模型） |",
        "| 会话 | 只读归档 | 给人读的 Markdown；核心数据迁移请用 JARVIS 核心数据迁移包（见页首） |",
        "| 目标 | 只读归档 | 同上：命令行 `backup create --encrypt` |",
        "| 员工清单 | 只读归档 | 同上（在新机上重新雇佣即可，不必手工搬） |",
        "| 工作区文件 | 只读归档 | 需要时自己拷回工作区 |",
        "",
        "重复导入不会产生副本：记忆按（正文/来源/时间）去重，知识库按内容哈希去重。",
        "",
    ])

    index_lines = [
        "# 索引",
        "",
        "本页说明目录里每一份文件是什么。Markdown 供人阅读，JSON 供程序或以后导入使用。",
        "",
        "| 文件 | 是什么 |",
        "| ---- | ------ |",
        "| README.md | 这份导出的说明：包含什么、不包含什么、哪些能导回 |",
        "| INDEX.md | 本页：文件清单与用途 |",
        "| manifest.json | 机器可读清单：条数、隐私边界、回导支持范围 |",
        f"| memories.md | 我的记忆，人可读（{len(memories)} 条） |",
        f"| memories.json | 我的记忆，可回导（{len(memories)} 条） |",
        f"| goals.md | 我的目标（{len(goals)} 个） |",
        f"| goals.json | 我的目标，机器可读（{len(goals)} 个） |",
        f"| employees.md | 我的员工清单（{len(employees)} 个） |",
        f"| employees.json | 员工实体明细（{len(employees)} 个），只读归档 |",
        "| usage.csv | 用量汇总（Excel 可直接打开） |",
        "| usage.json | 用量汇总，机器可读 |",
        "| settings.json | 账号侧真实保存的设置（界面偏好存在浏览器里） |",
    ]
    if conversations:
        index_lines.append(
            f"| conversations/index.json | 会话清单（{conversation_manifest['sessions']} 个） |"
        )
        for number, item in enumerate(conversations, start=1):
            name = _safe_name(item["session_id"], f"session-{number}")
            index_lines.append(
                f"| conversations/{number:03d}-{name}.md | 会话「{text_or_empty(item.get('session_id'))}」完整对话 |"
            )
    if knowledge:
        index_lines.append(f"| knowledge.json | 知识库文档全文，可回导（{len(knowledge)} 篇） |")
        for number, doc in enumerate(knowledge, start=1):
            name = _safe_name(doc.get("title") or doc.get("document_id"), f"document-{number}")
            index_lines.append(
                f"| knowledge/{number:03d}-{name}.md | 知识库文档「{doc.get('title') or name}」 |"
            )
    if file_manifest["files"]:
        index_lines.append(
            f"| files/ | 你名下的工作区产物（{file_manifest['files']} 个，按原相对路径存放） |"
        )
    index_lines.append("")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.md", readme.encode("utf-8"))
        archive.writestr("INDEX.md", "\n".join(index_lines).encode("utf-8"))
        archive.writestr("manifest.json", _json_bytes(manifest))
        for index, item in enumerate(conversations, start=1):
            name = _safe_name(item["session_id"], f"session-{index}")
            archive.writestr(
                f"conversations/{index:03d}-{name}.md",
                item["markdown"].encode("utf-8"),
            )
        archive.writestr(
            "conversations/index.json",
            _json_bytes([{"session_id": item["session_id"]} for item in conversations]),
        )
        archive.writestr(
            "memories.json",
            _json_bytes({"format": "jarvis.memory.export.v1", "principal": principal, "entries": memories}),
        )
        archive.writestr("memories.md", _memory_markdown(principal, memories).encode("utf-8"))
        archive.writestr(
            "goals.json",
            _json_bytes({"format": "jarvis.goals.export.v1", "principal": principal, "goals": goals}),
        )
        archive.writestr("goals.md", _goals_markdown(goals).encode("utf-8"))
        archive.writestr("employees.json", _json_bytes({"employees": employees}))
        archive.writestr(
            "decisions.json",
            _json_bytes({"format": "jarvis.decisions.export.v1",
                         "principal": principal, "decisions": decisions}),
        )
        archive.writestr(
            "bots.json",
            _json_bytes({"format": "jarvis.bots.export.v1",
                         "principal": principal, "bots": bots}),
        )
        archive.writestr(
            "enterprise-knowledge.json",
            _json_bytes({"format": "jarvis.enterprise-knowledge.export.v1",
                         "principal": principal,
                         "documents": enterprise_knowledge}),
        )
        archive.writestr("employees.md", _employees_markdown(employees).encode("utf-8"))
        archive.writestr(
            "knowledge.json",
            _json_bytes({"format": "jarvis.knowledge.export.v1", "principal": principal, "documents": knowledge}),
        )
        for index, doc in enumerate(knowledge, start=1):
            name = _safe_name(doc.get("title") or doc.get("document_id"), f"document-{index}")
            archive.writestr(f"knowledge/{index:03d}-{name}.md", _knowledge_markdown(doc).encode("utf-8"))
        archive.writestr("usage.csv", _usage_csv(usage).encode("utf-8"))
        archive.writestr("usage.json", _json_bytes(usage))
        archive.writestr(
            "settings.json",
            _json_bytes(collect_account_settings(principal)),
        )
        for entry in judged_rows_or_empty(files):
            archive.writestr(
                f"files/{judged_relpath(entry.get('path'))}",
                judged_content(entry.get("content")))
    get_identity_manager().record_event(
        action="account.data.export",
        actor=principal,
        target=principal,
        outcome="allowed",
        details={
            "format": "zip",
            "conversations": conversation_manifest["messages"],
            "memories": len(memories),
            "goals": len(goals),
            "archived_goals": archived_goals,
            "employees": len(employees),
            "decisions": len(decisions),
            "bots": len(bots),
            "enterprise_knowledge": len(enterprise_knowledge),
            "knowledge": len(knowledge),
            "files": file_manifest["files"],
            "skipped_credentials": len(file_manifest.get("skipped_credentials") or []),
            "include_files": bool(include_files),
        },
    )
    return buffer.getvalue(), manifest


def _filename(principal: str) -> str:
    # 路径不含账号名：HTTP 头必须是 latin-1 可编码，且导出文件名会被用户
    # 保存在磁盘上——用时间戳 + 去标识短哈希即可区分，不写用户名。
    digest = hashlib.sha256(str(principal or "").encode("utf-8")).hexdigest()[:6]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"jarvis-my-data-{stamp}-{digest}.zip"


# --------------------------------------------------------------------------- #
# HTTP 面
# --------------------------------------------------------------------------- #

@owner_router.post("/export/all")
@accounts_router.post("/export/all")
def export_all(
    payload: Optional[ExportAllRequest] = None,
    context: AccountContext = Depends(require_account_principal),
) -> Response:
    """导出「我的数据」人可读归档：普通人可直接打开的 ZIP（明文，仅自己）。"""
    request = payload or ExportAllRequest()
    content, manifest = build_export_archive(
        context, include_files=bool(request.include_files)
    )
    return Response(
        content=content,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{_filename(context.principal)}"',
            "X-Jarvis-Contents": json.dumps(manifest["contents"], ensure_ascii=False),
        },
    )


class ChatExportRequest(BaseModel):
    session_id: Optional[str] = Field(None, max_length=128)
    format: str = Field("md", description="md 或 json")


@chat_router.post("/export")
def export_chat(
    payload: ChatExportRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """导出会话为**对话文本**；不传 session_id 时导出自己的全部会话。"""
    fmt = str(payload.format or "md").strip().lower()
    if fmt not in ("md", "json"):
        raise deny(400, "ACCOUNT_FORMAT_INVALID", "导出格式无效")
    if payload.session_id:
        turns = _load_own_session(payload.session_id, context.principal)
        if not turns:
            raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
        files = [(payload.session_id, turns)]
    else:
        files, _ = collect_conversations(context)
        files = [
            (item["session_id"], _load_own_session(item["session_id"], context.principal))
            for item in files
        ]
    get_identity_manager().record_event(
        action="chat.export",
        actor=context.principal,
        target=context.principal,
        outcome="allowed",
        details={"sessions": len(files), "format": fmt},
    )
    if fmt == "json":
        return {
            "exported_at": _now_iso(),
            "sessions": [
                {"session_id": session_id, "turns": turns}
                for session_id, turns in files
            ],
            "filename": "conversations.json",
        }
    combined = "\n\n---\n\n".join(
        _conversation_markdown(session_id, turns) for session_id, turns in files
    )
    return {
        "content": combined or "# 暂无会话\n",
        "filename": "conversations.md",
        "sessions": len(files),
        "messages": sum(len(turns) for _, turns in files),
    }


@knowledge_router.post("/export")
def export_knowledge_endpoint(
    # R6 Fix-A (R6-2, C-0592): shared-corpus export, not own data --
    # a viewer gets 403 (the per-owner import next door already gates).
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """导出自己的知识库为可回导 JSON（另附纯文本正文）。"""
    documents, manifest = export_knowledge(context)
    return {
        "format": "jarvis.knowledge.export.v1",
        "exported_at": _now_iso(),
        "documents": documents,
        "count": manifest["documents"],
        "filename": "knowledge.json",
    }


@knowledge_router.post("/import")
def import_knowledge_endpoint(
    payload: KnowledgeImportRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return import_knowledge(context, payload.documents)


@memory_router.post("/import")
def import_memory_endpoint(
    payload: MemoryImportRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    return import_memories(context, payload.entries)


__all__ = [
    "accounts_router",
    "chat_router",
    "knowledge_router",
    "memory_router",
    "build_export_archive",
    "collect_conversations",
    "collect_employees",
    "collect_memories",
    "collect_account_settings",
    "collect_goals",
    "collect_usage",
    "collect_workspace_files",
    "export_knowledge",
    "import_knowledge",
    "import_memories",
]
