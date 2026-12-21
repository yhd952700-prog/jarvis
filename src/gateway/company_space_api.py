"""公司 / Space 网关 API（realfix-B）：一公司一 Space，后端持久化。
F线 Rakazo 真接线：组织域名校验 + 成员邮箱 typo/域名检查端点
（建议性、fail-open，绝不阻断主流程）。

POST/GET/PATCH/DELETE /v1/companies（建公司原子自动建 Space）
GET /v1/companies/{id}/space
GET /v1/company-spaces[/{space_id}]（避开既有 /v1/spaces 协作空间）
GET /v1/company-spaces/{id}/bots|records  POST .../records
归属校验服务端执行：看不见=404，company/space 配对不一致=403。
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from ..company_space import (SPACE_ADMIN_ROLES, SPACE_ROLES,
                             SPACE_WRITE_ROLES,
                             DuplicateCompanyName, IsolationError, OFFICE_TEMPLATES,
                             get_company_space_store)
from ..company_space.member_policy import (
    MemberPolicyError, validate_company_delete, validate_member_grant,
    validate_member_removal)
from .space_guard import require_space_context, space_principals
from .idempotency import IdempotencyConflict, idempotent_response, run_idempotent
from ..company_space.email_policy import check_member_email, validate_allowed_domains
from ..workbench.store import get_workbench_store
from .account_context import AccountContext, require_account_principal, require_write_account_principal

router = APIRouter(prefix="/v1", tags=["company-space"])


def _owners(ctx):
    # space-tighten: 非 root 只认本人 membership/owner, 祖先不得借
    # 下属 membership 进 Space; root 保留子树管理视图。
    return space_principals(ctx)


def _404():
    return HTTPException(404, detail={"code": "company_or_space_not_found", "message": "找不到该公司/Space"})


def _403(msg="space_id 不属于该 company_id"):
    return HTTPException(403, detail={"code": "space_isolation", "message": msg})


def _idem_409(e):
    return HTTPException(409, detail={"code": e.code, "message": e.message})


def _dup_409(e):
    return HTTPException(409, detail={"code": "company_name_exists", "message": "同名公司已存在", "existing_company_id": e.existing_company_id})


def _policy_http(e: MemberPolicyError):
    return HTTPException(e.status, detail={"code": e.code,
                                           "message": e.message})


def _principal_exists(ctx, principal_id: str) -> bool:
    """加成员验 principal 真实存在（P1 两面收敛）：本人恒存在；
    其余须是账号树节点或已注册 human 身份。任意字符串不再可加。"""
    target = str(principal_id or "").strip()
    if not target:
        return False
    if target == ctx.principal:
        return True
    try:
        from ..kernels.identity import (get_identity_manager,
                                        is_human_identity)
        manager = get_identity_manager()
        return (manager.get_account(target) is not None
                or is_human_identity(
                    manager.get_identity_by_principal(target)))
    except Exception:
        return False


def _replayed(status, body, replayed):
    return JSONResponse(status_code=status, content=body,
                        headers={"Idempotency-Replayed": "true"} if replayed else None)


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)


class CompanyPatch(BaseModel):
    name: str = Field(min_length=1, max_length=128)


class RecordCreate(BaseModel):
    kind: str = Field(min_length=1, max_length=32)
    payload: str = Field(default="", max_length=8000)
    bot_id: str = Field(default="", max_length=128)


class OfficeLayoutUpdate(BaseModel):
    layout: Dict[str, Any] = Field(default_factory=dict)
    expected_version: int = Field(ge=1)
    template: Optional[str] = Field(default=None, max_length=32)


class OfficeTemplateCopy(BaseModel):
    source_company_id: str = Field(min_length=1, max_length=128)


class MemberCreate(BaseModel):
    principal_id: str = Field(min_length=1, max_length=128)
    role: str = Field(default="member", max_length=32)


class MemberPatch(BaseModel):
    role: str = Field(min_length=1, max_length=32)


@router.post("/companies", status_code=201)
def create_company(body: CompanyCreate, ctx: AccountContext = Depends(require_write_account_principal),
                   idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")):
    """建公司：Idempotency-Key 同键同体回放原公司；无键/异键同名 409。"""
    def _do():
        try:
            return {"company": get_company_space_store().create_company(body.name, ctx.principal)}
        except DuplicateCompanyName as e:
            raise _dup_409(e)
        except ValueError as e:
            raise HTTPException(422, detail=str(e))
    try:
        status, payload, replayed = run_idempotent(
            ctx.principal, idempotency_key, "POST", "/v1/companies",
            body.model_dump(), 201, _do)
    except IdempotencyConflict as e:
        raise _idem_409(e)
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    return _replayed(status, payload, replayed)


@router.get("/companies")
def list_companies(ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    items = []
    for o in _owners(ctx):
        items += store.list_companies(o)
    seen = {}
    for i in items:
        seen[i["company_id"]] = i
    items = sorted(seen.values(), key=lambda x: x["created_at"])
    return {"companies": items, "count": len(items)}


@router.get("/companies/{company_id}")
def get_company(company_id: str, ctx: AccountContext = Depends(require_account_principal)):
    c = get_company_space_store().get_company(company_id, _owners(ctx))
    if not c:
        raise _404()
    return {"company": c}


@router.patch("/companies/{company_id}")
def patch_company(company_id: str, body: CompanyPatch, ctx: AccountContext = Depends(require_write_account_principal)):
    try:
        c = get_company_space_store().rename_company(company_id, body.name, _owners(ctx))
    except DuplicateCompanyName as e:
        raise _dup_409(e)
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    if not c:
        raise _404()
    return {"company": c}


@router.delete("/companies/{company_id}")
def delete_company(company_id: str, ctx: AccountContext = Depends(require_write_account_principal)):
    # 删公司仅 owner（P1 两面收敛，与主面删空间只限创建者/根同口径）：
    # admin 明确 403，非成员/不存在中性 404，root 等效 owner 照常。
    store = get_company_space_store()
    comp = store.get_company(company_id, _owners(ctx))
    if not comp:
        raise _404()
    sctx = require_space_context(ctx, comp["space_id"])
    try:
        validate_company_delete(sctx.role, space_id=comp["space_id"])
    except MemberPolicyError as e:
        raise _policy_http(e)
    try:
        ok = store.delete_company(company_id, _owners(ctx))
    except IsolationError as e:
        raise HTTPException(409, detail={"code": "company_has_bots", "message": str(e)})
    if not ok:
        raise _404()
    return {"ok": True}


@router.get("/companies/{company_id}/space")
def company_space(company_id: str, ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    c = store.get_company(company_id, _owners(ctx))
    if not c:
        raise _404()
    return {"space": store.get_space(c["space_id"], _owners(ctx))}


@router.get("/office-templates")
def office_templates(ctx: AccountContext = Depends(require_account_principal)):
    return {"templates": OFFICE_TEMPLATES}


def _visible_company(store, company_id, ctx):
    c = store.get_company(company_id, _owners(ctx))
    if not c:
        raise _404()
    return c


@router.get("/companies/{company_id}/office")
def get_office(company_id: str, ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    _visible_company(store, company_id, ctx)
    office = store.ensure_office(company_id, ctx.principal)
    if not office:
        raise _404()
    return {"office": office}


@router.post("/companies/{company_id}/office/ensure")
def ensure_office(company_id: str, ctx: AccountContext = Depends(require_write_account_principal)):
    """初始化恢复/重试入口：幂等，绝不建第二间。"""
    store = get_company_space_store()
    _visible_company(store, company_id, ctx)
    office = store.ensure_office(company_id, ctx.principal)
    if not office:
        raise _404()
    return {"office": office}


@router.put("/companies/{company_id}/office/layout")
def update_office_layout(company_id: str, body: OfficeLayoutUpdate,
                         ctx: AccountContext = Depends(require_write_account_principal)):
    store = get_company_space_store()
    _visible_company(store, company_id, ctx)
    store.ensure_office(company_id, ctx.principal)
    try:
        office = store.update_office_layout(
            company_id, body.layout, body.expected_version,
            ctx.principal, template=body.template)
    except IsolationError:
        raise HTTPException(409, detail={"code": "office_version_conflict",
                                         "message": "办公室布局已被更新，请刷新后重试"})
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    if not office:
        raise _404()
    return {"office": office}


@router.post("/companies/{company_id}/office/copy-template")
def copy_office_template(company_id: str, body: OfficeTemplateCopy,
                         ctx: AccountContext = Depends(require_write_account_principal)):
    """只复制设计布局；源/目标公司都须对调用者可见。"""
    store = get_company_space_store()
    _visible_company(store, company_id, ctx)
    _visible_company(store, body.source_company_id, ctx)
    office = store.copy_office_template(
        body.source_company_id, company_id, ctx.principal)
    if not office:
        raise _404()
    return {"office": office}


@router.get("/company-spaces")
def list_spaces(ctx: AccountContext = Depends(require_account_principal)):
    items = get_company_space_store().list_spaces(_owners(ctx))
    return {"spaces": items, "count": len(items)}


@router.get("/company-spaces/{space_id}")
def get_space(space_id: str, ctx: AccountContext = Depends(require_account_principal)):
    sp = get_company_space_store().get_space(space_id, _owners(ctx))
    if not sp:
        raise _404()
    return {"space": sp}


@router.get("/company-spaces/{space_id}/bots")
def space_bots(space_id: str, ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    if not store.get_space(space_id, _owners(ctx)):
        raise _404()
    bots = get_workbench_store().list_bots(list(ctx.subtree) or [ctx.principal], space_id=space_id, include_archived=True)
    return {"bots": bots, "count": len(bots), "bindings": store.bots_in_space(space_id)}


@router.get("/company-spaces/{space_id}/records")
def space_records(space_id: str, kind: Optional[str] = Query(default=None, max_length=32),
                  ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    if not store.get_space(space_id, _owners(ctx)):
        raise _404()
    recs = store.records(space_id, kind)
    return {"records": recs, "count": len(recs)}


@router.post("/company-spaces/{space_id}/records", status_code=201)
def create_record(space_id: str, body: RecordCreate, ctx: AccountContext = Depends(require_write_account_principal),
                  idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")):
    """写 record：Idempotency-Key 同键同体回放原 record_id；同文无键合法重复。"""
    store = get_company_space_store()
    # space-tighten: viewer 只读, 写 record 须 member+ (root 等效 owner)。
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)

    def _do():
        try:
            rid = store.add_record(space_id, body.kind, body.payload, body.bot_id)
        except LookupError:
            raise _404()
        except IsolationError as e:
            raise _403(str(e))
        return {"record_id": rid, "space_id": space_id, "kind": body.kind}
    try:
        status, payload, replayed = run_idempotent(
            ctx.principal, idempotency_key, "POST",
            f"/v1/company-spaces/{space_id}/records",
            body.model_dump(), 201, _do)
    except IdempotencyConflict as e:
        raise _idem_409(e)
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    return _replayed(status, payload, replayed)


# -- space_memberships 成员增删查（SpaceContext 服务端校验） --
@router.get("/company-spaces/{space_id}/members")
def list_members(space_id: str, ctx: AccountContext = Depends(require_account_principal)):
    sctx = require_space_context(ctx, space_id)
    items = get_company_space_store().list_members(space_id)
    return {"members": items, "count": len(items),
            "space_id": space_id, "my_role": sctx.role}


@router.post("/company-spaces/{space_id}/members", status_code=201)
def add_member(space_id: str, body: MemberCreate,
               ctx: AccountContext = Depends(require_write_account_principal),
               idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")) -> Dict[str, Any]:
    sctx = require_space_context(ctx, space_id, SPACE_ADMIN_ROLES)
    if body.role not in SPACE_ROLES:
        raise HTTPException(422, detail=f"invalid space role: {body.role!r}")
    # 两面共用校验：principal 须真实存在、role: 保留名拒、授
    # owner 仅 owner（admin 授 owner 403）。
    try:
        validate_member_grant(
            sctx.role, body.principal_id, body.role, space_id=space_id,
            target_exists=_principal_exists(ctx, body.principal_id))
    except MemberPolicyError as e:
        raise _policy_http(e)
    store = get_company_space_store()

    def _do():
        try:
            # 根等效 owner 时本人可能无 membership 行，actor 校验交由
            # 上面的 SpaceContext 完成，store 层不再重复验 actor。
            m = store.add_member(space_id, body.principal_id, body.role)
        except ValueError as e:
            raise HTTPException(409, detail={"code": "membership_exists",
                                             "message": str(e)})
        except LookupError:
            raise _404()
        return {"member": m}
    return idempotent_response(
        ctx.principal, idempotency_key, "POST",
        f"/v1/company-spaces/{space_id}/members", body.model_dump(), 201, _do)


@router.patch("/company-spaces/{space_id}/members/{principal_id}")
def patch_member(space_id: str, principal_id: str, body: MemberPatch,
                 ctx: AccountContext = Depends(require_write_account_principal)):
    sctx = require_space_context(ctx, space_id, SPACE_ADMIN_ROLES)
    if body.role not in SPACE_ROLES:
        raise HTTPException(422, detail=f"invalid space role: {body.role!r}")
    store = get_company_space_store()
    existing = store.get_membership(space_id, principal_id)
    try:
        validate_member_grant(
            sctx.role, principal_id, body.role, space_id=space_id,
            target_exists=existing is not None,
            existing_role=(existing or {}).get("role"))
    except MemberPolicyError as e:
        raise _policy_http(e)
    try:
        m = store.set_member_role(space_id, principal_id, body.role)
    except LookupError:
        raise _404()
    except IsolationError as e:
        raise HTTPException(409, detail={"code": "last_owner",
                                         "message": str(e)})
    return {"member": m}


@router.delete("/company-spaces/{space_id}/members/{principal_id}")
def remove_member(space_id: str, principal_id: str,
                  ctx: AccountContext = Depends(require_write_account_principal)):
    sctx = require_space_context(ctx, space_id, SPACE_ADMIN_ROLES)
    store = get_company_space_store()
    existing = store.get_membership(space_id, principal_id)
    try:
        validate_member_removal(
            sctx.role, principal_id, space_id=space_id,
            existing_role=(existing or {}).get("role"))
    except MemberPolicyError as e:
        raise _policy_http(e)
    try:
        ok = store.remove_member(space_id, principal_id)
    except IsolationError as e:
        raise HTTPException(409, detail={"code": "last_owner",
                                         "message": str(e)})
    if not ok:
        raise _404()
    return {"ok": True}


class AllowedDomainsValidate(BaseModel):
    domains: List[str] = Field(default_factory=list, max_length=100)


class MemberEmailCheck(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    allowed_domains: List[str] = Field(default_factory=list, max_length=100)


def _visible_company(company_id, ctx):
    c = get_company_space_store().get_company(company_id, _owners(ctx))
    if not c:
        raise _404()
    return c


@router.post("/companies/{company_id}/allowed-domains/validate")
def validate_company_allowed_domains(company_id: str, body: AllowedDomainsValidate,
                                     ctx: AccountContext = Depends(require_write_account_principal)):
    """组织允许域名校验（Rakazo organization_domains 真接线）。

    建议性校验：非法域名逐条回报、不 422 阻断；保存与否由调用方决定。
    """
    company = _visible_company(company_id, ctx)
    return {"company_id": company_id,
            **validate_allowed_domains(
                body.domains, space_id=company.get("space_id") or "")}


@router.post("/companies/{company_id}/member-email/check")
def check_company_member_email(company_id: str, body: MemberEmailCheck,
                               ctx: AccountContext = Depends(require_account_principal)):
    """成员邮箱检查（Rakazo email_typo + organization_domains 真接线）。

    typo 只给 suggestion、域名不匹配只回报 matches=False，均 200
    不阻断；端口关闭/故障时 suggestion=None、matches=None。
    """
    company = _visible_company(company_id, ctx)
    return {"company_id": company_id,
            **check_member_email(
                body.email, body.allowed_domains,
                space_id=company.get("space_id") or "")}
