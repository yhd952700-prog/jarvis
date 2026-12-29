"""协作空间 HTTP API（/v1/spaces 兼容面，P0 双 store 收敛）。

唯一权威 = company_spaces + space_memberships：本面写一律经
src/spaces/adapter.py 落权威 store（建空间=建公司+唯一 Space），
旧 spaces.db 协作空间首次经本面即自动回填权威 Space（B30，
migrate_legacy_spaces 幂等、每进程每库一次；回填失败保留只读
可见、写 409 并记日志，下次请求重试），回填后 legacy id 别名
解析到权威 Space。路径与响应形状不变。
正式包门2 定版：JARVIS_SPACE_CONVERGE 不再复活 legacy 写路径，
全部写只落权威表，legacy 恒只读 409。B-08（2026-12-19）删除
converge 死开关的 else 写分支：本面已无 legacy 写代码路径。

可见范围：根账号见子树内所有空间，普通用户只见自己创建的、或
自己是成员的空间；看不见与不存在一律 404，不泄露存在性。
viewer 角色只读（不可写任务墙）。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from ..common.input_guard import normalize_required_text
from ..company_space.member_policy import (
    MemberPolicyError, validate_member_grant, validate_member_removal)
from ..company_space.roles import SPACE_WRITE_ROLES
from ..company_space.store import DuplicateCompanyName, get_company_space_store
from ..spaces.adapter import (
    ConvergedSpaces, LegacySpaceReadOnly, SpaceHasBots)
from ..spaces.store import SPACE_TASK_STATUSES, get_space_store
from .account_context import (
    AccountContext,
    deny,
    require_account_principal,
    require_write_account_principal,
)
from .idempotency import idempotent_response
from ..kernels.identity import _accounts

router = APIRouter(prefix="/v1/spaces", tags=["spaces"])


class CreateSpaceRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=64, description="空间名字")
    intro: str = Field(default="", max_length=200, description="一句话介绍")


class SpaceTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500, description="任务墙条目标题")
    assignee: Optional[str] = Field(default=None, max_length=128, description="负责人（账号名，可空）")


class SpaceTaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    status: Optional[str] = Field(default=None, description="todo/doing/done")
    assignee: Optional[str] = Field(default=None, max_length=128)


class SpaceMemberRequest(BaseModel):
    principal: str = Field(..., min_length=1, max_length=128, description="要拉进空间的账号")
    role: str = Field(default="member", description="member 或 admin")


def _neutral_not_found() -> HTTPException:
    return deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)


def _principals(context: AccountContext) -> List[str]:
    """Space 可见 principal 集合：收敛 space_guard 单权威
    （root 子树管理视图、非 root 只认本人，十八批删旧重复判定）。"""
    from .space_guard import space_principals

    return space_principals(context)


_legacy_migrated_paths: set = set()


def _reset_legacy_migration_state_for_tests() -> None:
    _legacy_migrated_paths.clear()


def _adapter() -> ConvergedSpaces:
    import logging
    import os
    from ..spaces.adapter import migrate_legacy_spaces
    from ..spaces.store import _default_db_path, _space_store
    legacy = _space_store
    legacy_path = _default_db_path()
    if legacy is None and os.path.isfile(legacy_path):
        legacy = get_space_store()
    auth = get_company_space_store()
    # B30：legacy 回填此前无生产调用方，旧空间恒只读 409。首次
    # 触达即幂等回填（legacy 库只读不改）；失败不标记完成、保留
    # 只读可见面，下次请求重试，绝不因回填故障断读路径。
    if legacy is not None and os.path.isfile(legacy_path) \
            and legacy_path not in _legacy_migrated_paths:
        try:
            report = migrate_legacy_spaces(auth, legacy_path)
            _legacy_migrated_paths.add(legacy_path)
            if report.get("created"):
                logging.getLogger(__name__).info(
                    "legacy spaces migrated to authoritative Space: %s",
                    report)
        except Exception:  # noqa: BLE001 - 回填失败保留只读面重试
            logging.getLogger(__name__).exception(
                "legacy space migration failed; legacy stays read-only")
    from ..observability.api_usage import record_legacy_space_read

    return ConvergedSpaces(
        auth, legacy, legacy_read_observer=record_legacy_space_read)


def _legacy_read_only() -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={"code": "legacy_space_read_only",
                "message": "旧协作空间已只读（权威 Space 收敛）；"
                           "请先运行回填脚本映射到权威 Space 再写。"})


def _visible_space(context: AccountContext, space_id: str) -> Dict[str, Any]:
    space = _adapter().get_space(space_id, _principals(context))
    if space is None:
        raise _neutral_not_found()
    return space


def _judged_fields(row: Any, known: Any) -> Dict[str, list]:
    """Known fields by exact/encoded/shadow key spelling.

    An encoded/shadow ``principal``/``role``/``owner``/``members``
    key is the same field, never an unknown key beside it
    (viewer-check-b: an encoded-key viewer row was invisible
    beside a member row, so the viewer could write).  Every
    spelling's value is kept; callers judge conflicts
    least-privilege.  Decoding delegates to protocol, shadow
    fold to principal_names."""
    out: Dict[str, list] = {}
    if type(row) is not dict:
        return out
    from ..common.principal_names import (
        shadow_fold_text, strip_shadow_glyphs)
    from ..common.protocol_value import decoded_identity_text

    for key, value in list(row.items())[:1000]:
        if type(key) is not str or len(key) > 256:
            continue
        fold = " ".join(strip_shadow_glyphs(shadow_fold_text(
            decoded_identity_text(key))).split()).casefold()
        if fold in known:
            out.setdefault(fold, []).append(value)
    return out


def _judged_space_owner(space: Any) -> str:
    """Space owner as the one canonical principal, ``""`` garbage.

    Shadow spellings (fullwidth/``human:``) are the same owner,
    never a second identity beside it (viewer-check).
    Exact+encoded/shadow owner keys in conflict fail closed
    (viewer-check-b)."""
    if type(space) is not dict:
        return ""
    from ..common.principal_names import principal_or_none

    owners = {principal_or_none(value)
              for value in _judged_fields(space, {"owner"}).get(
                  "owner", [])}
    owners.discard(None)
    return owners.pop() if len(owners) == 1 else ""


def _judged_member_roles(space: Any, *, owner_wins: bool = False) -> Dict[str, Any]:
    """Canonical principal -> judged role (None = garbage row).

    Role judgement delegates to the one Space-role vocabulary
    (``file_value.judged_role``: shadow viewer is viewer,
    garbage/unknown fails closed, historical empty reads
    member); identity delegates to ``principal_names``.
    Duplicate rows for one principal keep the least privilege:
    any viewer/garbage row denies write, never last-wins.
    Garbage containers/rows are skipped, never crash the gate.
    Encoded/shadow row keys judge as the field (viewer-check-b),
    and the scan runs past a garbage/duplicate prefix so the
    real viewer row behind it still demotes."""
    from ..common.file_value import judged_role
    from ..common.principal_names import principal_or_none

    roles: Dict[str, Any] = {}
    if type(space) is not dict:
        return roles
    members: list = []
    for value in _judged_fields(space, {"members"}).get("members", []):
        if type(value) in (list, tuple):
            members.extend(value[:100000])
    for item in members[:100000]:
        if type(item) is not dict:
            continue
        fields = _judged_fields(item, {"principal", "role"})
        principals = {principal_or_none(value)
                      for value in fields.get("principal", [])}
        principals.discard(None)
        if not principals:
            continue
        judged = [judged_role(value)
                  for value in fields.get("role", [])] or ["member"]
        if owner_wins and "owner" in judged:
            role = "owner"
        else:
            role = next((r for r in judged
                         if r not in SPACE_WRITE_ROLES), judged[0])
        for principal in principals:
            if principal not in roles:
                roles[principal] = role
            elif owner_wins:
                # Removal protection: any owner row is the creator,
                # a shadow/duplicate viewer row never demotes them.
                if role == "owner":
                    roles[principal] = "owner"
            elif roles[principal] in SPACE_WRITE_ROLES \
                    and role not in SPACE_WRITE_ROLES:
                roles[principal] = role
    return roles


def _is_space_owner(context: AccountContext, space: Any) -> bool:
    from ..common.principal_names import principal_or_none

    owner = _judged_space_owner(space)
    return bool(owner) and owner == principal_or_none(
        getattr(context, "principal", None))


def _root_can_read(context: AccountContext, space: Any) -> bool:
    if getattr(context, "is_root", None) is not True:
        return False
    owner = _judged_space_owner(space)
    if not owner:
        return False
    try:
        return context.can_read(owner) is True
    except Exception:  # noqa: BLE001 - judgement failure fails closed
        return False


def _can_act(context: AccountContext, space: Dict[str, Any]) -> bool:
    """能在空间里加任务/加人：创建者、可写成员，或能读该空间的根账号。

    viewer 只读：影子/垃圾角色拼写绝不读成可写成员
    （viewer-check，此前原文 ``!= "viewer"`` 全放行）。"""
    if _is_space_owner(context, space):
        return True
    from ..common.principal_names import principal_or_none

    principal = principal_or_none(getattr(context, "principal", None))
    roles = _judged_member_roles(space)
    if principal and principal in roles:
        return roles[principal] in SPACE_WRITE_ROLES
    return _root_can_read(context, space)


def require_visible_space_actor(
    context: AccountContext, space_id: str
) -> Dict[str, Any]:
    """跨面共用的 Space 门：可见（否则中性 404）且能行动（viewer 只读）。

    技能分享等其他面一律走这里，不复刻可见性/成员判定。
    """
    space = _visible_space(context, space_id)
    _require_act(context, space)
    return space


def _require_act(context: AccountContext, space: Dict[str, Any]) -> None:
    if not _can_act(context, space):
        raise HTTPException(
            status_code=403,
            detail={"code": "space_not_member", "message": "你不是这个空间的成员，不能改它。"},
        )


def _require_owner_or_root(context: AccountContext, space: Dict[str, Any]) -> None:
    """删空间/管成员：只限创建者，或能读该空间的根账号。"""
    if _is_space_owner(context, space):
        return
    if _root_can_read(context, space):
        return
    raise HTTPException(
        status_code=403,
        detail={"code": "space_owner_required", "message": "只有空间创建者能做这件事。"},
    )


def _sync_wall_task_to_ledger(space: Dict[str, Any],
                              item: Dict[str, Any]) -> None:
    """任务合一：空间任务墙是视图，任务实体同步统一台账
    （source=space_wall，旧 item_id 原样作 task_id）。同步失败
    不拖垮任务墙操作，记日志待下次触达幂等补齐（存量迁入同路）。"""
    try:
        from .task_ledger import get_task_ledger

        assignee = str(item.get("assignee") or "").strip()
        get_task_ledger().sync_view_task(
            task_id=str(item["item_id"]), title=str(item["title"]),
            owner_account_id=str(space.get("owner")
                                 or item.get("created_by") or ""),
            space_id=str(space.get("space_id") or item.get("space_id") or ""),
            assignee_type="human" if assignee else "none",
            assignee_id=assignee, assignee_name=assignee,
            status=str(item.get("status") or "todo"),
            source="space_wall",
            created_at=item.get("created_at"),
            updated_at=item.get("updated_at"))
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception(
            "space wall task ledger sync failed: %s", item.get("item_id"))


def _sync_space_wall(space: Dict[str, Any]) -> None:
    for item in space.get("tasks") or []:
        _sync_wall_task_to_ledger(space, item)


@router.post("", status_code=201)
def create_space(
    body: CreateSpaceRequest,
    context: AccountContext = Depends(require_write_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """创建空间（名字 + 一句话介绍）；创建者自动成为成员（owner）。
    Idempotency-Key 同键同体回放原 Space（无键同名仍 409）。"""
    try:
        name = normalize_required_text(body.name, "空间名字", max_chars=64)
        intro = normalize_required_text(body.intro, "空间介绍", max_chars=200) if body.intro.strip() else ""
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    def _do():
        try:
            space = _adapter().create_space(context.principal, name, intro)
        except DuplicateCompanyName as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": "company_name_exists",
                        "message": "同名公司/Space 已存在",
                        "existing_company_id": exc.existing_company_id}) from exc
        return {"space": space}
    return idempotent_response(
        context.principal, idempotency_key, "POST", "/v1/spaces",
        body.model_dump(), 201, _do)


@router.get("")
def list_spaces(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """空间列表（根账号见子树全部，普通用户只见自己的/自己加入的）。"""
    spaces = _adapter().list_spaces(_principals(context))
    return {"spaces": spaces, "count": len(spaces)}


@router.get("/{space_id}")
def get_space(
    space_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """点开一个空间：详情 + 任务墙 + 成员。存量墙任务幂等迁入台账。"""
    space = _visible_space(context, space_id)
    _sync_space_wall(space)
    return {"space": space}


@router.delete("/{space_id}")
def delete_space(
    space_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """删除空间（连同任务墙与成员一起删；只有创建者或根账号能删）。"""
    space = _visible_space(context, space_id)
    _require_owner_or_root(context, space)
    try:
        _adapter().delete_space(space_id, _principals(context))
    except LegacySpaceReadOnly as exc:
        raise _legacy_read_only() from exc
    except SpaceHasBots as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "space_has_bots",
                    "message": "Space 仍有绑定员工，先移走员工再删。"}) from exc
    return {"space_id": space_id, "deleted": True}


@router.post("/{space_id}/tasks", status_code=201)
def add_space_task(
    space_id: str,
    body: SpaceTaskRequest,
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """往任务墙上加一条（todo 起步）；Idempotency-Key 同键同体只加一条。"""
    space = _visible_space(context, space_id)
    _require_act(context, space)

    def _do():
        try:
            item = _adapter().add_task(
                space_id, body.title, context.principal,
                assignee=body.assignee or "")
        except LegacySpaceReadOnly as exc:
            raise _legacy_read_only() from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if item is None:  # pragma: no cover - 竞态下空间被删
            raise _neutral_not_found()
        _sync_wall_task_to_ledger(space, item)
        return {"task": item}
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/v1/spaces/{space_id}/tasks", body.model_dump(), 201, _do)


@router.patch("/{space_id}/tasks/{item_id}")
def update_space_task(
    space_id: str,
    item_id: str,
    body: SpaceTaskUpdate,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """改任务墙条目：改标题 / 改状态（todo/doing/done）/ 改负责人。"""
    space = _visible_space(context, space_id)
    _require_act(context, space)
    changes: Dict[str, Any] = {}
    if body.title is not None:
        changes["title"] = body.title
    if body.status is not None:
        changes["status"] = body.status
    if body.assignee is not None:
        changes["assignee"] = body.assignee
    if not changes:
        item = _adapter().get_task(item_id, space_id)
        if item is None:
            raise HTTPException(status_code=404, detail="任务墙里没有这一条")
        return {"task": item}
    try:
        item = _adapter().update_task(item_id, space_id, **changes)
    except LegacySpaceReadOnly as exc:
        raise _legacy_read_only() from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="任务墙里没有这一条")
    _sync_wall_task_to_ledger(space, item)
    return {"task": item}


@router.delete("/{space_id}/tasks/{item_id}")
def delete_space_task(
    space_id: str,
    item_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """从任务墙上删一条。"""
    space = _visible_space(context, space_id)
    _require_act(context, space)
    try:
        deleted = _adapter().delete_task(item_id, space_id)
    except LegacySpaceReadOnly as exc:
        raise _legacy_read_only() from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="任务墙里没有这一条")
    try:
        from .task_ledger import get_task_ledger
        get_task_ledger().delete_view_task(item_id, source="space_wall")
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception(
            "space wall task ledger delete failed: %s", item_id)
    return {"item_id": item_id, "deleted": True}


@router.post("/{space_id}/members", status_code=201)
def add_space_member(
    space_id: str,
    body: SpaceMemberRequest,
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """拉人进空间（只限创建者或根账号；只能拉自己子树里的人）。
    Idempotency-Key 同键同体回放原成员结果。"""
    space = _visible_space(context, space_id)
    _require_owner_or_root(context, space)
    target = str(body.principal or "").strip()
    # 与 company-spaces 面共用同一校验（P1 两面收敛）：actor 在此
    # 已验为创建者/根 = owner 等效；存在性按主面更严口径（自己
    # 子树内），树外/不存在/保留名同一中性 404，不泄露存在性。
    try:
        validate_member_grant(
            "owner", target, body.role, space_id=space_id,
            target_exists=(target == context.principal
                           or context.can_read(target)))
    except MemberPolicyError as exc:
        # 判定核不可用（503）如实报不可用，不伪装成不存在；其余
        # 拒绝保持中性 404 不泄露存在性。
        if exc.status == 503:
            raise HTTPException(
                status_code=503,
                detail={"code": exc.code, "message": exc.message}) from exc
        raise _neutral_not_found()

    def _do():
        try:
            member = _adapter().add_member(space_id, target, role=body.role)
        except LegacySpaceReadOnly as exc:
            raise _legacy_read_only() from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if member is None:  # pragma: no cover - 竞态下空间被删
            raise _neutral_not_found()
        return {"member": member}
    return idempotent_response(
        context.principal, idempotency_key, "POST",
        f"/v1/spaces/{space_id}/members", body.model_dump(), 201, _do)


@router.delete("/{space_id}/members/{principal}")
def remove_space_member(
    space_id: str,
    principal: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """把人移出空间（空间创建者不能被移出）。"""
    space = _visible_space(context, space_id)
    _require_owner_or_root(context, space)
    from ..common.principal_names import principal_or_none

    _target = principal_or_none(principal)
    existing_role = (_judged_member_roles(space, owner_wins=True).get(_target)
                     if _target else None)
    try:
        validate_member_removal("owner", principal, space_id=space_id,
                                existing_role=existing_role)
    except MemberPolicyError as exc:
        raise HTTPException(
            status_code=exc.status,
            detail={"code": exc.code, "message": exc.message}) from exc
    try:
        removed = _adapter().remove_member(space_id, principal)
    except LegacySpaceReadOnly as exc:
        raise _legacy_read_only() from exc
    if not removed:
        raise HTTPException(
            status_code=409,
            detail={"code": "space_member_remove_failed", "message": "移不出去：空间创建者不能被移出，或这个人本来就不在空间里。"},
        )
    return {"space_id": space_id, "principal": principal, "removed": True}


__all__ = ["router", "SPACE_TASK_STATUSES"]
