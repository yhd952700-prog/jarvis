"""组织级管理员导出 + 共享授权端点 + 待归属区（E11 §5 第 4/6/7 条）。

与个人导出完全分开（第 7 条）：
* 独立端点 ``POST /v1/accounts/org-export``，不复用个人导出路径；
* 专门权限 ``account:org_export``（默认不授予成员，根隐式持有，
  可由主账号显式授予）；无权限一律 403 中性文案；
* 授权流程：必须显式 confirm + 填写导出理由（reason），理由与范围
  写审计；适用范围写死为子树内各账号的**知识库/员工/目标**（显式
  归属），不含会话/记忆/文件/凭据——私人内容不因组织导出被带走；
* 每项保留原始所有者；无归属内容不进组织包，进待归属区处置；
* manifest 含授权来源（组织权限+理由+操作者）与逐项排除记录。

共享授权端点（第 4 条）：原所有者授予/撤销/查看知识库导出授权。
待归属区（第 6 条 + 员工旧归属兜底裁定）：管理侧读可见性保留
默认账号兜底（老数据可读），但导出/擦除只认显式归属（W4M-10）；
无归属目标/员工由根账号在此查看并人工认领（写入显式归属），
认领写审计。非根账号一律中性 404，不泄露待归属区存在。
"""
from __future__ import annotations

import io
import json
import logging
import zipfile
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ..kernels.identity import _accounts, get_identity_manager
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)
from .export_authorization import (
    GRANT_SCOPES,
    create_grant,
    list_grants,
    revoke_grant,
)
from src._time import utc_now_iso as _now_iso

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
knowledge_router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])


# --------------------------------------------------------------------------- #
# 共享知识库导出授权（原所有者授予）
# --------------------------------------------------------------------------- #

class ExportGrantRequest(BaseModel):
    grantee: str = Field(..., min_length=1, max_length=200)
    scope_type: str = Field("knowledge_all", description="knowledge_all 或 knowledge_document")
    document_id: str = Field("", max_length=500)
    expires_in_days: Optional[int] = Field(None, ge=1, le=3650)
    note: str = Field("", max_length=500)


@knowledge_router.post("/export-grants")
def create_export_grant(
    payload: ExportGrantRequest,
    # 自助权利：只读成员也能授予/撤销自己知识库的导出授权（服务端核归属）。
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """原所有者授予他人导出自己知识库的权限（服务端核实归属）。"""
    if payload.scope_type not in GRANT_SCOPES:
        raise deny(400, "EXPORT_GRANT_SCOPE_INVALID", "授权范围无效")
    # 被授权方必须是本账号树内的真实账号（不给不存在的主体发授权）。
    manager = get_identity_manager()
    if manager.get_account(payload.grantee) is None and not context.standalone:
        raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    if payload.scope_type == "knowledge_document":
        # 单篇授权：服务端核实该文档确属授权方本人。
        from src.knowledge.documents import KnowledgeScope, get_knowledge_service

        from .data_portability import _strip_owner_prefix

        service = get_knowledge_service()
        scope = KnowledgeScope(
            principal=context.principal, owners=(context.principal,),
            include_unowned=False, owns_legacy=False,
        )
        found = False
        offset = 0
        while not found:
            page = service.list_documents(limit=200, offset=offset, scope=scope)
            rows = page.get("documents") or []
            total = int(page.get("total") or 0)
            for row in rows:
                doc_id = str(row.get("document_id") or "")
                if payload.document_id in (
                    doc_id, _strip_owner_prefix(doc_id, context.principal)
                ):
                    found = True
                    break
            offset += len(rows)
            if not rows or offset >= total:
                break
        if not found:
            raise deny(
                404, _accounts.CODE_SUBTREE_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
    try:
        grant = create_grant(
            owner=context.principal,
            grantee=payload.grantee,
            scope_type=payload.scope_type,
            document_id=payload.document_id,
            expires_in_days=payload.expires_in_days,
            note=payload.note,
        )
    except ValueError as exc:
        raise deny(400, "EXPORT_GRANT_INVALID", str(exc)) from exc
    return {"ok": True, "grant": grant}


@knowledge_router.get("/export-grants")
def list_export_grants(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return list_grants(context.principal)


@knowledge_router.delete("/export-grants/{grant_id}")
def revoke_export_grant(
    grant_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    if not revoke_grant(owner=context.principal, grant_id=grant_id):
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    return {"ok": True, "revoked": grant_id}


# --------------------------------------------------------------------------- #
# 组织级管理员导出（独立端点/专门权限/授权流程/审计/范围）
# --------------------------------------------------------------------------- #

class OrgExportRequest(BaseModel):
    confirm: bool = Field(False, description="必须显式传 true")
    reason: str = Field("", max_length=500, description="导出理由，写审计")
    accounts: List[str] = Field(
        default_factory=list,
        description="限定账号（须在自己子树内）；空=子树全部",
    )


def build_org_export_archive(
    context: AccountContext,
    *,
    reason: str,
    accounts: Optional[List[str]] = None,
    knowledge_service: Optional[Any] = None,
) -> tuple[bytes, Dict[str, Any]]:
    """组装组织导出 ZIP。调用方须先核权限；本函数再核范围。"""
    from src.knowledge.documents import KnowledgeScope, get_knowledge_service

    from .ai_management import AIStateManager, GoalViewer
    from .data_portability import _json_bytes, _safe_name, _strip_owner_prefix

    subtree = [str(p) for p in context.subtree]
    requested = [str(a).strip() for a in (accounts or []) if str(a).strip()]
    targets = requested or subtree
    outside = [a for a in targets if a not in subtree]
    if outside:
        raise deny(
            403, "ORG_EXPORT_SCOPE_DENIED",
            "组织导出范围超出你的管理范围",
        )
    service = knowledge_service or get_knowledge_service()
    manager = AIStateManager()
    # Space 成员门（十九批）：逐账号收集只定归属范围，是否进包另
    # 过导出者本人的 membership（space_guard 单权威）——org_export
    # 权限不等于 Space membership，祖先非成员/被移出成员不得借
    # 目标账号合成 viewer 带走 Space 内容；root/standalone 不回退。
    from .space_guard import (agent_name_space_member_ok,
                              agent_space_member_ok,
                              entity_space_member_ok,
                              goal_space_member_ok)

    _exporter_root = bool(context.is_root or context.standalone)

    def _employee_ok(row: Dict[str, Any]) -> bool:
        employee_id = str(row.get("employee_id") or "").strip()
        if employee_id:
            return agent_space_member_ok(
                context.principal, employee_id, is_root=_exporter_root)
        return agent_name_space_member_ok(
            context.principal, row.get("name"), is_root=_exporter_root)

    def _goal_ok(row: Dict[str, Any]) -> bool:
        return goal_space_member_ok(
            context.principal, row, is_root=_exporter_root,
            employee_id_for_agent=getattr(
                manager, "_employee_id_for_agent", None),
            employee_name_for_agent=getattr(
                manager, "_employee_name_for_agent", None))
    per_account: Dict[str, Any] = {}
    knowledge_docs: List[Dict[str, Any]] = []
    for account in targets:
        scope = KnowledgeScope(
            principal=account, owners=(account,),
            include_unowned=False, owns_legacy=False,
        )
        docs: List[Dict[str, Any]] = []
        try:
            offset = 0
            while True:
                page = service.list_documents(limit=200, offset=offset, scope=scope)
                rows = page.get("documents") or []
                total = int(page.get("total") or 0)
                for row in rows:
                    document_id = str(row.get("document_id") or "")
                    if not document_id:
                        continue
                    if not entity_space_member_ok(
                            context.principal, row.get("space_id"),
                            is_root=_exporter_root):
                        continue
                    chunks = service.document_chunks(
                        document_id, scope=scope
                    ).get("chunks") or []
                    texts = [str(c.get("text") or "") for c in chunks]
                    docs.append({
                        "document_id": _strip_owner_prefix(document_id, account),
                        "title": str(row.get("title") or ""),
                        "source": str(row.get("source") or ""),
                        "owner_account_id": account,
                        "chunks": len(chunks),
                        "text": "\n\n".join(p for p in texts if p.strip()),
                    })
                offset += len(rows)
                if not rows or offset >= total:
                    break
        except Exception:  # noqa: BLE001 - 单账号知识库不可用不阻断整包
            logger.warning("org export: knowledge for %s unavailable", account)
        viewer = GoalViewer(
            principal=account, subtree=(account,), is_root=False,
            standalone=False,
        )
        try:
            employees = [
                r for r in manager.list_all_employees(viewer)
                if str(r.get("owner_account_id") or "") == account
                and r.get("owner_explicit") is True
                and str(r.get("name") or "") != "jarvis-default"
                and _employee_ok(r)
            ]
        except Exception:  # noqa: BLE001
            employees = []
        try:
            goals = [
                r for r in manager.list_goals(viewer)
                if str(r.get("owner_account_id") or "") == account
                and r.get("owner_explicit") is True
                and _goal_ok(r)
            ]
        except Exception:  # noqa: BLE001
            goals = []
        per_account[account] = {
            "knowledge_documents": len(docs),
            "employees": len(employees),
            "goals": len(goals),
            "_employees": employees,
            "_goals": goals,
        }
        knowledge_docs.extend(docs)

    manifest: Dict[str, Any] = {
        "format": "jarvis.org-data.export.v1",
        "exported_at": _now_iso(),
        "operator": context.principal,
        "authorization_source": {
            "type": "org_export_permission",
            "permission": _accounts.SCOPE_ORG_EXPORT,
            "reason": reason,
            "scope_accounts": targets,
        },
        "contents": {
            account: {
                k: v for k, v in data.items() if not k.startswith("_")
            }
            for account, data in per_account.items()
        },
        "exclusions": [
            {"category": "conversations", "reason": "组织导出不含私人会话", "count": None},
            {"category": "memories", "reason": "组织导出不含私人记忆", "count": None},
            {"category": "workspace_files", "reason": "组织导出不含工作区产物文件", "count": None},
            {"category": "credentials", "reason": "模型 Key/令牌/恢复码一律排除", "count": None},
            {"category": "unassigned", "reason": "无明确所有者内容进待归属处置，不进组织包", "count": None},
            {"category": "outside_subtree", "reason": "子树外账号不在组织导出范围", "count": None},
        ],
        "privacy": {
            "credentials_or_keys": False,
            "private_conversations_or_memories": False,
        },
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", _json_bytes(manifest))
        archive.writestr(
            "README.md",
            (
                "# 组织级导出\n\n"
                f"- 操作者：{context.principal}\n"
                f"- 理由：{reason}\n"
                f"- 范围账号：{', '.join(targets)}\n"
                "- 含各账号知识库/员工/目标（保留原始所有者）；"
                "不含私人会话/记忆/文件/凭据。\n"
            ).encode("utf-8"),
        )
        for account, data in per_account.items():
            safe = _safe_name(account, "account")
            archive.writestr(
                f"accounts/{safe}/employees.json",
                _json_bytes({"owner_account_id": account, "employees": data["_employees"]}),
            )
            archive.writestr(
                f"accounts/{safe}/goals.json",
                _json_bytes({"owner_account_id": account, "goals": data["_goals"]}),
            )
        archive.writestr(
            "knowledge.json",
            _json_bytes({
                "format": "jarvis.knowledge.export.v1",
                "documents": knowledge_docs,
            }),
        )
    get_identity_manager().record_event(
        action="account.org_export",
        actor=context.principal,
        target=",".join(targets),
        outcome="allowed",
        details={
            "reason": reason,
            "accounts": targets,
            "knowledge_documents": len(knowledge_docs),
            "employees": sum(d["employees"] for d in per_account.values()),
            "goals": sum(d["goals"] for d in per_account.values()),
        },
    )
    return buffer.getvalue(), manifest


@router.post("/org-export")
def org_export(
    payload: OrgExportRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Response:
    """组织级管理员导出：专门权限 + 显式确认 + 理由 + 审计。"""
    if not context.has_scope(_accounts.SCOPE_ORG_EXPORT):
        get_identity_manager().record_event(
            action="account.org_export",
            actor=context.principal,
            target=context.principal,
            outcome="denied",
            details={"reason": "missing_org_export_permission"},
        )
        raise deny(403, "ORG_EXPORT_DENIED", "无权进行组织级导出")
    if not payload.confirm or not str(payload.reason or "").strip():
        raise deny(
            400, "ORG_EXPORT_CONFIRM_REQUIRED",
            "组织级导出须显式确认（confirm: true）并填写导出理由（reason），"
            "理由将写审计记录。",
        )
    content, manifest = build_org_export_archive(
        context, reason=str(payload.reason).strip(), accounts=payload.accounts,
    )
    return Response(
        content=content,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="jarvis-org-export.zip"',
            "X-Jarvis-Contents": json.dumps(manifest["contents"], ensure_ascii=False),
        },
    )


# --------------------------------------------------------------------------- #
# 待归属区（无归属目标/员工：根查看与人工认领）
# --------------------------------------------------------------------------- #

def _require_root(context: AccountContext) -> None:
    if not context.is_root or context.standalone:
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )


def list_unassigned(context: AccountContext) -> Dict[str, Any]:
    _require_root(context)
    from .ai_management import AIStateManager, GoalViewer

    manager = AIStateManager()
    viewer = GoalViewer(
        principal=context.principal, subtree=tuple(context.subtree),
        is_root=True, standalone=False,
    )
    goals = [
        {"goal_id": r.get("goal_id"), "state": r.get("state"),
         "created_at": r.get("created_at")}
        for r in manager.list_goals(viewer)
        if r.get("owner_explicit") is not True
    ]
    employees = [
        {"name": r.get("name"), "display_name": r.get("display_name")}
        for r in manager.list_all_employees(viewer)
        if r.get("owner_explicit") is not True
        and str(r.get("name") or "") != "jarvis-default"
    ]
    return {"goals": goals, "employees": employees,
            "counts": {"goals": len(goals), "employees": len(employees)}}


@router.get("/unassigned/items")
def get_unassigned(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return list_unassigned(context)


class AssignUnassignedRequest(BaseModel):
    kind: str = Field(..., description="goal 或 employee")
    item_id: str = Field(..., min_length=1, max_length=500)
    owner: str = Field(..., min_length=1, max_length=200)


@router.post("/unassigned/assign")
def assign_unassigned(
    payload: AssignUnassignedRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """人工认领：把无归属目标/员工写入显式归属（仅根，写审计）。"""
    _require_root(context)
    if payload.owner not in context.subtree:
        raise deny(403, "UNASSIGNED_ASSIGN_DENIED", "认领目标不在你的管理范围")
    from .ai_management import AIStateManager

    manager = AIStateManager()
    if payload.kind == "goal":
        ok = manager.assign_goal_owner(payload.item_id, payload.owner)
    elif payload.kind == "employee":
        ok = manager.assign_employee_owner(payload.item_id, payload.owner)
    else:
        raise deny(400, "UNASSIGNED_KIND_INVALID", "kind 必须是 goal 或 employee")
    if not ok:
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    get_identity_manager().record_event(
        action="account.unassigned.assign",
        actor=context.principal,
        target=payload.owner,
        outcome="allowed",
        details={"kind": payload.kind, "item_id": payload.item_id},
    )
    return {"ok": True, "kind": payload.kind, "item_id": payload.item_id,
            "owner": payload.owner}


__all__ = [
    "build_org_export_archive",
    "knowledge_router",
    "list_unassigned",
    "router",
]
