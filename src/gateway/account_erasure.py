"""账号数据删除（被遗忘权）：按令牌主体隔离的整账号擦除。

E11（Wave 3）：导出（``data_portability.py``）的另一面 —— 用户有权要求
删掉自己的全部数据。本模块只做这件事，边界写死：

* 只删**令牌主体自己**的数据：会话、记忆、决定规则、知识库、员工、目标
  （含目标归档分片）。别人的数据一行不动；根账号在这里也不聚合、不删成员数据；
* Space 绑定数据另须本人仍是该 Space 成员（backend-five24）：被移出
  成员擦除自己数据时不连带销毁甲 Space 的会话/记忆/决定/知识/目标，
  成员在位与 root/legacy 擦除口径不变；判定收敛 space_guard 单权威；
* 种子员工 ``jarvis-default`` 是基础设施，不是用户数据，不删；
* 不删三类东西，并如实在响应与正式声明里写明原因：用量账本（计费与审计
  记录，不含对话内容）、审计事件（只记动作与条数，不记内容）、工作区
  产物文件（用户成果，误删不可逆，用户在“文件”页自行删除）；
* 不注销登录身份：删数据后账号仍可登录、空账号可继续使用；注销账号是
  另一流程（见正式声明 ``docs/compliance/data-ownership-statement.md``）。
* ``dry_run=true`` 只计数、不删除，供前端“先看会删掉什么”预览。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictBool

from ..kernels.identity import get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_write_account_principal,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
owner_router = APIRouter(prefix="/v1/owner", tags=["owner"])

_SEED_EMPLOYEE_NAME = "jarvis-default"


def _erase_conversations(context: AccountContext, *, dry_run: bool) -> int:
    from .chat import _session_space_id, delete_session, list_sessions
    from .space_guard import entity_space_member_ok

    principal = context.principal
    sessions = [
        session_id
        for session_id in list_sessions(
            principal, known_principals=[principal], allow_legacy=False
        )
        if entity_space_member_ok(
            principal,
            _session_space_id(session_id, principal),
            is_root=context.is_root,
        )
    ]
    if dry_run:
        return len(sessions)
    removed = 0
    for session_id in sessions:
        try:
            if delete_session(session_id, principal):
                removed += 1
        except Exception:  # noqa: BLE001 - 单个会话删失败不阻断其余删除
            logger.warning(
                "account erasure: delete session %s failed", session_id,
                exc_info=True,
            )
    # ChatSession 实体残留清理：标题-only/归档空会话不在消息列表
    # 里，实体行（带标题）属个人数据，随账号一并擦除。
    try:
        from .chat import get_conversation_store

        purge = getattr(
            get_conversation_store(), "delete_chat_sessions_for_owner", None
        )
        if callable(purge):
            from .space_guard import viewer_visible_space_ids

            store = get_conversation_store()
            try:
                store.backfill_chat_session_space_ids()
            except Exception:  # noqa: BLE001 - 回填失败按行内 space_id 过滤
                pass
            purge(
                principal,
                visible_space_ids=viewer_visible_space_ids(context),
            )
    except Exception:  # noqa: BLE001 - 实体清理失败不阻断其余删除
        logger.warning(
            "account erasure: purge chat sessions failed", exc_info=True
        )
    return removed


def _erase_owner_table(
    table: str, context: AccountContext, *, dry_run: bool
) -> int:
    """按 owner 擦表唯一判定（backend-five23）：记忆/决定两表此前
    逐字复制 count+dry_run+delete+commit；表名只来自内部常量。
    Space 绑定行另须本人仍是成员（backend-five24）：可见 Space
    清单收敛 space_guard.viewer_visible_space_ids 单权威，root/
    legacy 不限域（None），无 Space 行照删。"""
    from .account_memory import _connect
    from .space_guard import viewer_visible_space_ids

    principal = context.principal
    visible = viewer_visible_space_ids(context)
    clause = "owner = ?"
    params: List[Any] = [principal]
    if visible is not None:
        if visible:
            marks = ",".join("?" for _ in visible)
            clause += f" AND (space_id = '' OR space_id IN ({marks}))"
            params.extend(visible)
        else:
            clause += " AND space_id = ''"
    with _connect() as connection:
        row = connection.execute(
            f"SELECT COUNT(*) FROM {table} WHERE {clause}",
            params,
        ).fetchone()
        count = int(row[0]) if row else 0
        if dry_run:
            return count
        connection.execute(
            f"DELETE FROM {table} WHERE {clause}",
            params,
        )
        connection.commit()
    return count


def _erase_memories(context: AccountContext, *, dry_run: bool) -> int:
    return _erase_owner_table(
        "account_memory_entries", context, dry_run=dry_run)


def _erase_decisions(context: AccountContext, *, dry_run: bool) -> int:
    """决定规则随账号删除一并清除：它是个人数据，不是基础设施。"""
    return _erase_owner_table(
        "account_memory_decisions", context, dry_run=dry_run)


def _erase_knowledge(
    context: AccountContext, *, dry_run: bool, service: Optional[Any] = None
) -> int:
    principal = context.principal
    from src.knowledge.documents import KnowledgeScope, get_knowledge_service

    if service is None:
        service = get_knowledge_service()
    # 只删自己的文档：无归属历史与别人的文档一律不在范围（与
    # data_portability 的成员口径一致；主账号也不在这里删成员文档）。
    scope = KnowledgeScope(
        principal=principal,
        owners=(principal,),
        include_unowned=False,
        owns_legacy=False,
    )
    document_ids: List[str] = []
    offset = 0
    while True:
        page = service.list_documents(limit=200, offset=offset, scope=scope)
        rows = page.get("documents") or []
        total = int(page.get("total") or 0)
        for row in rows:
            document_id = str(row.get("document_id") or "")
            if not document_id:
                continue
            # Space 绑定文档被移出成员不连带销毁（backend-five24）。
            from .space_guard import entity_space_member_ok

            if entity_space_member_ok(
                principal, row.get("space_id"), is_root=context.is_root
            ):
                document_ids.append(document_id)
        offset += len(rows)
        if not rows or offset >= total:
            break
    if dry_run:
        return len(document_ids)
    removed = 0
    for document_id in document_ids:
        try:
            if service.delete_document(document_id, scope=scope).get("deleted"):
                removed += 1
        except Exception:  # noqa: BLE001 - 单篇删失败不阻断其余删除
            logger.warning(
                "account erasure: delete knowledge %s failed", document_id,
                exc_info=True,
            )
    return removed


def _erase_employees(context: AccountContext, *, dry_run: bool) -> int:
    from .ai_management import AIStateManager, GoalViewer

    manager = AIStateManager()
    viewer = GoalViewer(
        principal=context.principal,
        subtree=(context.principal,),
        is_root=False,
        standalone=context.standalone,
    )
    rows = manager.list_all_employees(viewer)
    # W4M-10：无归属员工不默认归调用方（旧 `or context.principal` 兜底已删），
    # 摘要层填的默认账号也不算显式归属——擦除绝不误删无归属行，
    # 无归属员工留在待归属处置。
    names = [
        str(row.get("name") or "")
        for row in rows
        if str(row.get("owner_account_id") or "") == context.principal
        and row.get("owner_explicit") is True
        and str(row.get("name") or "") != _SEED_EMPLOYEE_NAME
        and str(row.get("name") or "")
    ]
    if dry_run:
        return len(names)
    removed = 0
    for name in names:
        try:
            if manager.remove_employee(name, viewer):
                removed += 1
        except ValueError:
            # 种子员工受硬保护（remove_employee 抛错）：不是用户数据，跳过。
            continue
        except Exception:  # noqa: BLE001 - 单个员工删失败不阻断其余删除
            logger.warning(
                "account erasure: remove employee %s failed", name, exc_info=True
            )
    return removed


def _erase_goals(context: AccountContext, *, dry_run: bool) -> Dict[str, int]:
    from .ai_management import AIStateManager

    return AIStateManager().delete_owned_goals(context.principal, dry_run=dry_run)


def erase_my_data(
    context: AccountContext,
    *,
    dry_run: bool = False,
    knowledge_service: Optional[Any] = None,
) -> Dict[str, Any]:
    """删除令牌主体自己的全部个人数据，返回分项计数与保留说明。"""
    principal = context.principal
    conversations = _erase_conversations(context, dry_run=dry_run)
    memories = _erase_memories(context, dry_run=dry_run)
    decisions = _erase_decisions(context, dry_run=dry_run)
    knowledge = _erase_knowledge(
        context, dry_run=dry_run, service=knowledge_service
    )
    employees = _erase_employees(context, dry_run=dry_run)
    goals = _erase_goals(context, dry_run=dry_run)
    deleted = {
        "conversations": conversations,
        "memories": memories,
        "decisions": decisions,
        "knowledge_documents": knowledge,
        "employees": employees,
        "goals": int(goals.get("goals") or 0),
        "archived_goals": int(goals.get("archived_goals") or 0),
    }
    get_identity_manager().record_event(
        action="account.data.erase",
        actor=principal,
        target=principal,
        outcome="allowed",
        details={"dry_run": bool(dry_run), **deleted},
    )
    retained = {
        "usage_ledger": "用量账本保留（计费与审计记录，不含对话内容）。",
        "audit_events": "审计事件保留（只记动作与条数，不记内容）。",
        "workspace_files": (
            "工作区产物文件保留（你的工作成果，误删不可逆；"
            "请在“文件”页自行删除）。"
        ),
        "space_bound": (
            "你已不在其中的 Space 绑定数据保留（属该 Space，"
            "不随个人擦除销毁）。"
        ),
        "account_identity": (
            "登录身份保留：删数据后账号仍可登录，空账号可继续使用；"
            "注销账号请走账号管理流程。"
        ),
        "exported_backups": (
            "此前导出的账号备份文件不在本机擦除范围内，无法回收；"
            "如需彻底删除请自行销毁备份文件。"
        ),
    }
    result: Dict[str, Any] = {
        "ok": True,
        "principal": principal,
        "dry_run": bool(dry_run),
        "deleted": deleted,
        "retained": retained,
    }
    if not dry_run:
        # 删除证明（后端建议 D 分片 B）：删后逐项复核残留，
        # 回执入审计单账本；残留全 0 才宣称不可恢复。
        # 回执签发失败如实报错字段，不冒充已证明。
        try:
            residual = {
                "conversations": _erase_conversations(context, dry_run=True),
                "memories": _erase_memories(context, dry_run=True),
                "decisions": _erase_decisions(context, dry_run=True),
                "knowledge_documents": _erase_knowledge(
                    context, dry_run=True, service=knowledge_service),
                "employees": _erase_employees(context, dry_run=True),
            }
            goals_residual = _erase_goals(context, dry_run=True)
            residual["goals"] = int(goals_residual.get("goals") or 0)
            residual["archived_goals"] = int(
                goals_residual.get("archived_goals") or 0)
            from src.reliability.deletion_proof import issue_deletion_proof

            result["deletion_proof"] = issue_deletion_proof(
                source="account_erasure",
                actor=principal,
                principal=principal,
                counts=deleted,
                retained=retained,
                residual=residual,
            )
        except Exception as exc:  # noqa: BLE001 - 删除已执行，回执失败如实标
            logger.warning(
                "account erasure: deletion proof failed", exc_info=True)
            result["deletion_proof"] = None
            result["deletion_proof_error"] = type(exc).__name__
    return result


class DeleteMyDataRequest(BaseModel):
    confirm: StrictBool = Field(
        False, description="必须显式传 true 才执行删除；dry_run 预览也建议传 true"
    )
    dry_run: StrictBool = Field(False, description="只计数、不删除")


@owner_router.post("/delete-my-data")
@router.post("/delete-my-data")
def delete_my_data(
    payload: DeleteMyDataRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """删除我（令牌主体）的全部个人数据。删前请先用 dry_run 预览计数。"""
    if not payload.confirm:
        raise deny(
            400,
            "ACCOUNT_ERASE_CONFIRM_REQUIRED",
            "删除全部个人数据是不可逆操作，请显式确认（confirm: true）。"
            "想先看会删掉什么，请用 dry_run: true 预览。",
        )
    return erase_my_data(context, dry_run=bool(payload.dry_run))


__all__ = ["erase_my_data", "owner_router", "router"]
