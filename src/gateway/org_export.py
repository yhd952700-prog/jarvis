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

认领面（二十五批分片 D，global_legacy 认领）：``GET
/v1/export/unassigned/items`` 查无主 + ``POST
/v1/export/unassigned/claim`` 认领给账号，单一认领核心。
旧两接口 /v1/accounts/unassigned/* 已于 2026-12-20 Hughes 批删。
门控：真 root 以活树判定（admin 声称/树外 legacy/
非成员/被移出成员/ViewAs 一律中性 404）；条目所属 Space 的目标
账号须为现成员；幂等重放不重复审计；并发认领锁内只成一笔；审计
只走 identity ``record_event`` 单账本；清单白名单字段不带凭证；
30 天默认不可见、可认领回口径不变（逾期条目仍在清单）。
"""
from __future__ import annotations

import io
import logging
import threading
import zipfile
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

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
from src.common.export_value import (
    clean_export_value,
    judged_export_accounts,
    judged_export_count,
    judged_export_days,
    judged_export_flag,
    judged_export_reason,
    judged_export_rows_lenient,
    judged_grant_lists,
    judged_principal,
    text_or_empty,
)

logger = logging.getLogger(__name__)

knowledge_router = APIRouter(prefix="/v1/knowledge", tags=["knowledge"])
export_router = APIRouter(prefix="/v1/export", tags=["export-claim"])


# --------------------------------------------------------------------------- #
# 共享知识库导出授权（原所有者授予）
# --------------------------------------------------------------------------- #

class ExportGrantRequest(BaseModel):
    model_config = ConfigDict(strict=True)
    grantee: str = Field(..., min_length=1, max_length=200)
    scope_type: str = Field("knowledge_all", description="knowledge_all 或 knowledge_document")
    document_id: str = Field("", max_length=500)
    expires_in_days: Optional[int] = Field(None, ge=1, le=3650)
    note: str = Field("", max_length=500)


@knowledge_router.post("/export-grants")
def create_export_grant(
    payload: ExportGrantRequest,
    # 自助权利：只读成员也能授予/撤销自己知识库的导出授权（服务端核归属）。
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """原所有者授予他人导出自己知识库的权限（服务端核实归属）。"""
    scope_type = judged_principal(getattr(payload, "scope_type", None))
    grantee = judged_principal(getattr(payload, "grantee", None))
    document_id = judged_principal(getattr(payload, "document_id", None))
    note = getattr(payload, "note", "")
    if scope_type not in GRANT_SCOPES or not grantee \
            or not isinstance(note, str) or len(note) > 500 \
            or "\x00" in note \
            or (scope_type == "knowledge_all"
                and getattr(payload, "document_id", "")) \
            or (scope_type == "knowledge_document" and not document_id):
        raise deny(400, "EXPORT_GRANT_SCOPE_INVALID", "授权范围无效")
    try:
        expires_in_days = judged_export_days(
            getattr(payload, "expires_in_days", None))
    except ValueError:
        raise deny(400, "EXPORT_GRANT_INVALID", "授权天数无效") from None
    # 被授权方必须是本账号树内的真实账号（不给不存在的主体发授权）。
    manager = get_identity_manager()
    if manager.get_account(grantee) is None \
            and not judged_export_flag(context.standalone):
        raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    if scope_type == "knowledge_document":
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
            if not isinstance(page, dict):
                break
            rows = judged_export_rows_lenient(page.get("documents"))
            total = judged_export_count(page.get("total"))
            for row in rows:
                doc_id = judged_principal(row.get("document_id"))
                if document_id in (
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
            owner=judged_principal(context.principal),
            grantee=grantee,
            scope_type=scope_type,
            document_id=document_id,
            expires_in_days=expires_in_days,
            note=note,
        )
    except ValueError:
        raise deny(400, "EXPORT_GRANT_INVALID", "授权无效") from None
    if not isinstance(grant, dict):
        raise deny(400, "EXPORT_GRANT_INVALID", "授权无效")
    return {"ok": True, "grant": clean_export_value(grant)}


@knowledge_router.get("/export-grants")
def list_export_grants(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    return judged_grant_lists(
        list_grants(judged_principal(context.principal)))


@knowledge_router.delete("/export-grants/{grant_id}")
def revoke_export_grant(
    grant_id: str,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    judged_id = judged_principal(grant_id)
    if not judged_id or not judged_export_flag(revoke_grant(
            owner=judged_principal(context.principal),
            grant_id=judged_id)):
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )
    return {"ok": True, "revoked": judged_id}


# --------------------------------------------------------------------------- #
# 组织级管理员导出（独立端点/专门权限/授权流程/审计/范围）
# --------------------------------------------------------------------------- #

class OrgExportRequest(BaseModel):
    model_config = ConfigDict(strict=True)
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

    try:
        subtree, targets = judged_export_accounts(
            accounts, context.subtree)
    except ValueError:
        raise deny(
            403, "ORG_EXPORT_SCOPE_DENIED",
            "组织导出范围超出你的管理范围",
        ) from None
    operator = judged_principal(context.principal)
    reason = judged_export_reason(reason)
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

    _exporter_root = judged_export_flag(context.is_root) \
        or judged_export_flag(context.standalone)

    def _employee_ok(row: Dict[str, Any]) -> bool:
        employee_id = judged_principal(row.get("employee_id"))
        if employee_id:
            return judged_export_flag(agent_space_member_ok(
                operator, employee_id, is_root=_exporter_root))
        return judged_export_flag(agent_name_space_member_ok(
            operator, judged_principal(row.get("name")) or None,
            is_root=_exporter_root))

    def _goal_ok(row: Dict[str, Any]) -> bool:
        return judged_export_flag(goal_space_member_ok(
            operator, row, is_root=_exporter_root,
            employee_id_for_agent=getattr(
                manager, "_employee_id_for_agent", None),
            employee_name_for_agent=getattr(
                manager, "_employee_name_for_agent", None)))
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
                if not isinstance(page, dict):
                    break
                rows = judged_export_rows_lenient(page.get("documents"))
                total = judged_export_count(page.get("total"))
                for row in rows:
                    document_id = judged_principal(row.get("document_id"))
                    if not document_id:
                        continue
                    if not judged_export_flag(entity_space_member_ok(
                            operator, row.get("space_id"),
                            is_root=_exporter_root)):
                        continue
                    try:
                        chunk_page = service.document_chunks(
                            document_id, scope=scope)
                    except Exception:  # noqa: BLE001 - 单篇失败不拖整账号
                        logger.warning(
                            "org export: chunks for %s unavailable",
                            document_id)
                        continue
                    chunks = judged_export_rows_lenient(
                        chunk_page.get("chunks")
                        if isinstance(chunk_page, dict) else None)
                    texts = [text_or_empty(c.get("text")) for c in chunks]
                    docs.append({
                        "document_id": _strip_owner_prefix(document_id, account),
                        "title": text_or_empty(row.get("title")),
                        "source": text_or_empty(row.get("source")),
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
                r for r in judged_export_rows_lenient(
                    manager.list_all_employees(viewer))
                if judged_principal(r.get("owner_account_id")) == account
                and r.get("owner_explicit") is True
                and judged_principal(r.get("name")) != "jarvis-default"
                and _employee_ok(r)
            ]
        except Exception:  # noqa: BLE001
            employees = []
        try:
            goals = [
                r for r in judged_export_rows_lenient(
                    manager.list_goals(viewer))
                if judged_principal(r.get("owner_account_id")) == account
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
        "operator": operator,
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
                f"- 操作者：{operator}\n"
                f"- 理由：{reason}\n"
                f"- 范围账号：{', '.join(targets)}\n"
                "- 含各账号知识库/员工/目标（保留原始所有者）；"
                "不含私人会话/记忆/文件/凭据。\n"
            ).encode("utf-8"),
        )
        used_safe = set()
        for account, data in per_account.items():
            safe = _safe_name(account, "account")
            base_safe, suffix = safe, 2
            while safe in used_safe:
                safe = f"{base_safe}-{suffix}"
                suffix += 1
            used_safe.add(safe)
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
        actor=operator,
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


# --------------------------------------------------------------------------- #
# 待归属区（无归属目标/员工：根查看与人工认领）
# --------------------------------------------------------------------------- #

def _require_claim_root(context: AccountContext) -> None:
    """认领面真 root 门：活树判定，声称不算数。

    ``principal_is_root`` 现查账号树（零账号 standalone 本地主人
    同口径放行）；admin 声称的非 root 成员、树外 legacy 身份、
    被移出成员、ViewAs 视角一律中性 404，不泄露待归属区存在。
    """
    from .space_guard import principal_is_root

    if judged_principal(context.viewed_as_by) or not judged_export_flag(
            principal_is_root(judged_principal(context.principal))):
        raise deny(
            404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
        )


def _claim_viewer(context: AccountContext):
    from .ai_management import GoalViewer

    subtree, _targets = judged_export_accounts(None, context.subtree)
    return GoalViewer(
        principal=judged_principal(context.principal),
        subtree=tuple(subtree),
        is_root=True, standalone=judged_export_flag(context.standalone),
    )


def _item_space_id(kind: str, row: Dict[str, Any]) -> str:
    """条目所属 Space（服务端绑定推导，不靠客户端自报）。

    员工按 employee_id/name 查 bot 绑定；目标按指派员工 id/名查。
    无绑定 = global_legacy 本体，返回空串；判定故障 fail-closed
    返回哨兵使认领被 Space 门拒绝，绝不放宽。
    """
    from ..company_space import resolve_bot_space

    candidates: List[Any] = []
    if kind == "employee":
        candidates = [row.get("employee_id"), row.get("name")]
    else:
        candidates = [row.get("assigned_employee_id"),
                      row.get("assigned_employee"),
                      row.get("avatar_bot_id")]
        names = row.get("assigned_employees")
        if isinstance(names, (list, tuple)):
            candidates.extend(names)
        elif isinstance(names, str):
            candidates.append(names)
    spaces = set()
    try:
        for candidate in candidates:
            cleaned = judged_principal(candidate)
            if cleaned:
                space_id = judged_principal(resolve_bot_space(cleaned))
                if space_id:
                    spaces.add(space_id)
    except Exception:  # noqa: BLE001 - fail-closed
        return "__unresolved__"
    if len(spaces) > 1:
        return "__unresolved__"
    return spaces.pop() if spaces else ""


def _unassigned_rows(context: AccountContext):
    from .ai_management import AIStateManager

    manager = AIStateManager()
    viewer = _claim_viewer(context)
    try:
        goal_rows = judged_export_rows_lenient(manager.list_goals(viewer))
    except Exception:  # noqa: BLE001 - 单面故障不拖垮清单
        goal_rows = []
    try:
        employee_rows = judged_export_rows_lenient(
            manager.list_all_employees(viewer))
    except Exception:  # noqa: BLE001
        employee_rows = []
    goals = [r for r in goal_rows if r.get("owner_explicit") is not True]
    employees = [
        r for r in employee_rows
        if r.get("owner_explicit") is not True
        and judged_principal(r.get("name")) != "jarvis-default"
    ]
    return manager, goals, employees


def list_export_claim_items(context: AccountContext) -> Dict[str, Any]:
    """新认领面清单：白名单字段（凭证/Key/令牌绝不进响应）。

    逾期条目仍列出可认领回：30 天默认不可见只管各域旧口径读面，
    认领清单口径不变（``src.common.global_legacy`` 单一规则）。
    """
    from ..common.global_legacy import LEGACY_CLAIM_WINDOW_DAYS

    _require_claim_root(context)
    _manager, goal_rows, employee_rows = _unassigned_rows(context)
    goals = [
        {"kind": "goal", "item_id": judged_principal(r.get("goal_id")),
         "goal_id": judged_principal(r.get("goal_id")),
         "state": judged_principal(r.get("state")) or None,
         "created_at": judged_principal(r.get("created_at")) or None,
         "space_id": _item_space_id("goal", r)}
        for r in goal_rows if judged_principal(r.get("goal_id"))
    ]
    employees = [
        {"kind": "employee", "item_id": judged_principal(r.get("name")),
         "name": judged_principal(r.get("name")),
         "display_name": text_or_empty(r.get("display_name")) or None,
         "employee_id": judged_principal(r.get("employee_id")) or None,
         "space_id": _item_space_id("employee", r)}
        for r in employee_rows if judged_principal(r.get("name"))
    ]
    subtree, _targets = judged_export_accounts(None, context.subtree)
    return {
        "goals": goals, "employees": employees,
        "counts": {"goals": len(goals), "employees": len(employees)},
        "total": len(goals) + len(employees),
        "accounts": [{"principal": p} for p in subtree],
        "claim_window_days": LEGACY_CLAIM_WINDOW_DAYS,
        "note": "登记满 30 天未认领默认不可见；数据保留，认领后恢复，"
                "绝不自动删除。",
    }


@export_router.get("/unassigned/items")
def get_export_claim_items(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """查无主目标/员工（真 root 专属，中性 404 不泄露存在）。"""
    return list_export_claim_items(context)


class ExportClaimRequest(BaseModel):
    model_config = ConfigDict(strict=True)
    kind: str = Field(..., description="goal 或 employee")
    item_id: str = Field(..., min_length=1, max_length=500)
    owner: str = Field(..., min_length=1, max_length=200)


#: 认领核心锁：查-判-写-审计整段串行，并发认领只成一笔。
_claim_lock = threading.Lock()


def _find_claim_row(manager, context: AccountContext, kind: str,
                    item_id: str) -> Optional[Dict[str, Any]]:
    viewer = _claim_viewer(context)
    try:
        if kind == "goal":
            rows = judged_export_rows_lenient(manager.list_goals(viewer))
        else:
            rows = judged_export_rows_lenient(
                manager.list_all_employees(viewer))
    except Exception:  # noqa: BLE001 - 故障读无此条目中性 404
        return None
    if kind == "goal":
        return next((r for r in rows
                     if judged_principal(r.get("goal_id")) == item_id), None)
    return next((r for r in rows
                 if judged_principal(r.get("name")) == item_id), None)


def claim_unassigned_item(context: AccountContext, *, kind: str,
                          item_id: str, owner: str,
                          surface: str) -> Dict[str, Any]:
    """单一认领核心。

    幂等：已认领给同一 owner 重放返回成功且不重复审计；已认领
    给他人 409 不改归属。Space 门：条目绑 Space 时目标账号须为
    现成员（非成员/被移出拒绝且零副作用）。审计只写 identity
    ``record_event`` 单账本，成功首笔一记。
    """
    kind = judged_principal(kind)
    item_id = judged_principal(item_id)
    owner = judged_principal(owner)
    surface = judged_principal(surface)
    if kind not in ("goal", "employee"):
        raise deny(400, "UNASSIGNED_KIND_INVALID", "kind 必须是 goal 或 employee")
    subtree, _targets = judged_export_accounts(None, context.subtree)
    if not item_id or owner not in subtree:
        raise deny(403, "UNASSIGNED_ASSIGN_DENIED", "认领目标不在你的管理范围")
    from .ai_management import AIStateManager

    with _claim_lock:
        manager = AIStateManager()
        row = _find_claim_row(manager, context, kind, item_id)
        if row is None or (kind == "employee"
                           and item_id == "jarvis-default"):
            raise deny(
                404, _accounts.CODE_SUBTREE_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
        space_id = _item_space_id(kind, row)
        if row.get("owner_explicit") is True:
            if judged_principal(row.get("owner_account_id")) == owner:
                return {"ok": True, "kind": kind, "item_id": item_id,
                        "owner": owner, "space_id": space_id,
                        "idempotent": True}
            raise deny(409, "EXPORT_CLAIM_CONFLICT", "该条目已被认领")
        if space_id:
            from ..company_space import is_space_member

            if not judged_export_flag(is_space_member(space_id, owner)):
                raise deny(
                    403, "EXPORT_CLAIM_SPACE_DENIED",
                    "认领目标账号不是该条目所属空间的成员",
                )
        if kind == "goal":
            ok = manager.assign_goal_owner(item_id, owner)
        else:
            ok = manager.assign_employee_owner(item_id, owner)
        if not judged_export_flag(ok):
            # 锁外直写竞态兜底：复查归属，同 owner 幂等、他人 409。
            row = _find_claim_row(manager, context, kind, item_id)
            if row is not None and row.get("owner_explicit") is True:
                if judged_principal(row.get("owner_account_id")) == owner:
                    return {"ok": True, "kind": kind, "item_id": item_id,
                            "owner": owner, "space_id": space_id,
                            "idempotent": True}
                raise deny(409, "EXPORT_CLAIM_CONFLICT", "该条目已被认领")
            raise deny(
                404, _accounts.CODE_SUBTREE_DENIED,
                _accounts.NEUTRAL_NOT_FOUND_MESSAGE,
            )
        get_identity_manager().record_event(
            action="account.unassigned.assign",
            actor=judged_principal(context.principal),
            target=owner,
            outcome="allowed",
            details={"kind": kind, "item_id": item_id,
                     "space_id": space_id, "surface": surface},
        )
        return {"ok": True, "kind": kind, "item_id": item_id,
                "owner": owner, "space_id": space_id,
                "idempotent": False}


@export_router.post("/unassigned/claim")
def claim_export_unassigned(
    payload: ExportClaimRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """认领无主目标/员工给账号（真 root + Space 门 + 审计单账本）。"""
    _require_claim_root(context)
    return claim_unassigned_item(
        context, kind=payload.kind, item_id=payload.item_id,
        owner=payload.owner, surface="export_claim")


__all__ = [
    "build_org_export_archive",
    "claim_unassigned_item",
    "export_router",
    "knowledge_router",
    "list_export_claim_items",
]
