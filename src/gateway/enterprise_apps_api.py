"""企业应用 HTTP 生产面（项目 Jira / CRM HubSpot / 客服 Zendesk）。

唯一权威 ``src.integrations.enterprise_apps`` + 各适配器本体；本模块
只适配 HTTP 与权限：读须 Space 成员，写须 member+ 角色且带审批单号
（中央审批守卫在适配器写方法 fail-closed）；非成员中性 404。
令牌只随本次请求用于连接，不存储、不回显、不进日志。未连账号时
状态面诚实标注未连接，Hughes 安装后自己连接。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StrictInt, field_validator

from ..company_space import SPACE_WRITE_ROLES
from ..integrations import enterprise_apps as apps
from ..integrations.approval_gate import ApprovalRequiredError
from .account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/enterprise/apps", tags=["enterprise-apps"])


class AppConnIn(BaseModel):
    space_id: str
    service: str = Field(..., pattern="^(jira|hubspot|zendesk)$")
    base_url: str = Field(default="", max_length=512)
    username: str = Field(default="", max_length=255)
    token: str = Field(..., min_length=1, max_length=1024)

    @field_validator("space_id", "username")
    @classmethod
    def _identity_bounded(cls, value: str) -> str:
        text = value.strip()
        if any(ch.isspace() or ord(ch) < 0x20 for ch in text):
            raise ValueError("invalid identity field")
        if len(text) > 256:
            raise ValueError("invalid space_id")
        return text

    @field_validator("space_id")
    @classmethod
    def _space_id_required(cls, value: str) -> str:
        if not value:
            raise ValueError("invalid space_id")
        return value

    @field_validator("token")
    @classmethod
    def _token_nonblank(cls, value: str) -> str:
        text = value.strip()
        if not text or any(ch.isspace() for ch in text):
            raise ValueError("invalid token")
        return text

    @field_validator("base_url")
    @classmethod
    def _base_url_stripped(cls, value: str) -> str:
        return value.strip()


class AppListIn(AppConnIn):
    limit: StrictInt = 20
    query: str = Field(default="", max_length=1000)

    @field_validator("query")
    @classmethod
    def _query_stripped(cls, value: str) -> str:
        return value.strip()

    @field_validator("limit")
    @classmethod
    def _limit_bounded(cls, value: int) -> int:
        if not 1 <= value <= 100:
            raise ValueError("invalid limit")
        return value


class AppCreateIn(AppConnIn):
    title: str = Field(..., min_length=1, max_length=500)
    body: str = Field(default="", max_length=20000)
    project_key: str = Field(default="", max_length=64)
    email: str = Field(default="", max_length=320)
    approval_id: Optional[str] = None

    @field_validator("title")
    @classmethod
    def _title_nonblank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("invalid title")
        return text

    @field_validator("project_key", "email")
    @classmethod
    def _key_fields_stripped(cls, value: str) -> str:
        text = value.strip()
        if any(ch.isspace() for ch in text):
            raise ValueError("invalid key field")
        return text

    @field_validator("approval_id")
    @classmethod
    def _approval_bounded(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        text = value.strip()
        if not text:
            return None
        if len(text) > 256 or any(ch.isspace() for ch in text):
            raise ValueError("invalid approval_id")
        return text


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ApprovalRequiredError as exc:
        from ..common.enterprise_value import ent_error_message
        raise HTTPException(
            status_code=403,
            detail=ent_error_message(str(exc))) from exc
    except apps.EnterpriseAppError as exc:
        code = {"auth_error": 401, "config_error": 422,
                "ssrf_blocked": 422, "not_found": 404,
                "rate_limited": 429}.get(exc.kind, 502)
        raise HTTPException(status_code=code,
                            detail={"kind": exc.kind,
                                    "message": str(exc)}) from exc


@router.get("/status")
def apps_status(space_id: str = Query(...),
                ctx: AccountContext = Depends(require_account_principal),
                ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return apps.status()


@router.post("/test")
def apps_test(body: AppConnIn,
              ctx: AccountContext = Depends(require_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    return _call(apps.test_connection, body.service, body.base_url,
                 body.username, body.token)


@router.post("/list")
def apps_list(body: AppListIn,
              ctx: AccountContext = Depends(require_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    return _call(apps.list_items, body.service, body.base_url,
                 body.username, body.token, limit=body.limit,
                 query=body.query)


@router.post("/create")
def apps_create(body: AppCreateIn,
                ctx: AccountContext = Depends(
                    require_write_account_principal),
                ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id,
                          required_roles=SPACE_WRITE_ROLES)
    return _call(apps.create_item, body.service, body.base_url,
                 body.username, body.token, title=body.title,
                 body=body.body, project_key=body.project_key,
                 email=body.email, approval_id=body.approval_id)
