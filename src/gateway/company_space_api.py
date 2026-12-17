"""公司 / Space 网关 API（realfix-B）：一公司一 Space，后端持久化。

POST/GET/PATCH/DELETE /v1/companies（建公司原子自动建 Space）
GET /v1/companies/{id}/space
GET /v1/company-spaces[/{space_id}]（避开既有 /v1/spaces 协作空间）
GET /v1/company-spaces/{id}/bots|records  POST .../records
归属校验服务端执行：看不见=404，company/space 配对不一致=403。
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from ..company_space import IsolationError, get_company_space_store
from ..workbench.store import get_workbench_store
from .account_context import AccountContext, require_account_principal, require_write_account_principal

router = APIRouter(prefix="/v1", tags=["company-space"])

def _owners(ctx): return list(ctx.subtree) if ctx.subtree else [ctx.principal]
def _404(): return HTTPException(404, detail={"code":"company_or_space_not_found","message":"找不到该公司/Space"})
def _403(msg="space_id 不属于该 company_id"): return HTTPException(403, detail={"code":"space_isolation","message":msg})

class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
class CompanyPatch(BaseModel):
    name: str = Field(min_length=1, max_length=128)
class RecordCreate(BaseModel):
    kind: str = Field(min_length=1, max_length=32)
    payload: str = Field(default="", max_length=8000)
    bot_id: str = Field(default="", max_length=128)

@router.post("/companies", status_code=201)
def create_company(body: CompanyCreate, ctx: AccountContext = Depends(require_write_account_principal)):
    try:
        c = get_company_space_store().create_company(body.name, ctx.principal)
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    return {"company": c}

@router.get("/companies")
def list_companies(ctx: AccountContext = Depends(require_account_principal)):
    store = get_company_space_store()
    items=[]
    for o in _owners(ctx): items += store.list_companies(o)
    seen={}; 
    for i in items: seen[i["company_id"]]=i
    items=sorted(seen.values(), key=lambda x:x["created_at"])
    return {"companies": items, "count": len(items)}

@router.get("/companies/{company_id}")
def get_company(company_id: str, ctx: AccountContext = Depends(require_account_principal)):
    c = get_company_space_store().get_company(company_id, _owners(ctx))
    if not c: raise _404()
    return {"company": c}

@router.patch("/companies/{company_id}")
def patch_company(company_id: str, body: CompanyPatch, ctx: AccountContext = Depends(require_write_account_principal)):
    try:
        c = get_company_space_store().rename_company(company_id, body.name, _owners(ctx))
    except ValueError as e:
        raise HTTPException(422, detail=str(e))
    if not c: raise _404()
    return {"company": c}

@router.delete("/companies/{company_id}")
def delete_company(company_id: str, ctx: AccountContext = Depends(require_write_account_principal)):
    try:
        ok = get_company_space_store().delete_company(company_id, _owners(ctx))
    except IsolationError as e:
        raise HTTPException(409, detail={"code":"company_has_bots","message":str(e)})
    if not ok: raise _404()
    return {"ok": True}

@router.get("/companies/{company_id}/space")
def company_space(company_id: str, ctx: AccountContext = Depends(require_account_principal)):
    store=get_company_space_store(); c=store.get_company(company_id,_owners(ctx))
    if not c: raise _404()
    return {"space": store.get_space(c["space_id"], _owners(ctx))}

@router.get("/company-spaces")
def list_spaces(ctx: AccountContext = Depends(require_account_principal)):
    items=get_company_space_store().list_spaces(_owners(ctx))
    return {"spaces": items, "count": len(items)}

@router.get("/company-spaces/{space_id}")
def get_space(space_id: str, ctx: AccountContext = Depends(require_account_principal)):
    sp=get_company_space_store().get_space(space_id,_owners(ctx))
    if not sp: raise _404()
    return {"space": sp}

@router.get("/company-spaces/{space_id}/bots")
def space_bots(space_id: str, ctx: AccountContext = Depends(require_account_principal)):
    store=get_company_space_store()
    if not store.get_space(space_id,_owners(ctx)): raise _404()
    bots=get_workbench_store().list_bots(_owners(ctx), space_id=space_id, include_archived=True)
    return {"bots": bots, "count": len(bots), "bindings": store.bots_in_space(space_id)}

@router.get("/company-spaces/{space_id}/records")
def space_records(space_id: str, kind: Optional[str]=Query(default=None,max_length=32),
                  ctx: AccountContext = Depends(require_account_principal)):
    store=get_company_space_store()
    if not store.get_space(space_id,_owners(ctx)): raise _404()
    recs=store.records(space_id, kind)
    return {"records": recs, "count": len(recs)}

@router.post("/company-spaces/{space_id}/records", status_code=201)
def create_record(space_id: str, body: RecordCreate, ctx: AccountContext = Depends(require_write_account_principal)):
    store=get_company_space_store()
    if not store.get_space(space_id,_owners(ctx)): raise _404()
    try:
        rid=store.add_record(space_id, body.kind, body.payload, body.bot_id)
    except LookupError:
        raise _404()
    except IsolationError as e:
        raise _403(str(e))
    return {"record_id": rid, "space_id": space_id, "kind": body.kind}
