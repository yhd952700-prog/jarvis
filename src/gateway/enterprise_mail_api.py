"""通用企业邮箱 HTTP 面（企业应用真操作线）。

唯一权威 ``src.integrations.mail_imap``；本模块只适配 HTTP 与权限：
读（测连接/列信头/读正文）须 Space 成员，发信须 member+ 角色且
带审批单号（审批门在核心 fail-closed）；非成员中性 404。
密码只随本次请求用于连接，不存储、不回显、不进日志。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..company_space import SPACE_WRITE_ROLES
from ..integrations import mail_imap as mail
from ..integrations.approval_gate import ApprovalRequiredError
from .account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/enterprise/mail", tags=["enterprise-mail"])


class MailConnIn(BaseModel):
    space_id: str
    host: str = Field(..., min_length=1, max_length=255)
    username: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=512)
    imap_port: int = 993
    smtp_host: str = Field(default="", max_length=255)
    smtp_port: int = 465
    use_ssl: bool = True

    def config(self) -> mail.MailConfig:
        return mail.MailConfig(
            host=self.host, username=self.username,
            imap_port=self.imap_port, smtp_host=self.smtp_host,
            smtp_port=self.smtp_port, use_ssl=self.use_ssl)


class MailListIn(MailConnIn):
    limit: int = 20


class MailFetchIn(MailConnIn):
    message_id: str = Field(..., min_length=1, max_length=32)


class MailSendIn(MailConnIn):
    to: str = Field(..., min_length=3, max_length=320)
    subject: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=50000)
    approval_id: Optional[str] = None


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ApprovalRequiredError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except mail.MailError as exc:
        code = {"auth_error": 401, "config_error": 422,
                "ssrf_blocked": 422, "not_found": 404,
                "too_large": 413}.get(exc.kind, 502)
        raise HTTPException(status_code=code,
                            detail={"kind": exc.kind, "message": str(exc)}) from exc


@router.get("/status")
def mail_status(space_id: str = Query(...),
                ctx: AccountContext = Depends(require_account_principal),
                ) -> Dict[str, Any]:
    require_space_context(ctx, space_id)
    return mail.status()


@router.post("/test")
def mail_test(body: MailConnIn,
              ctx: AccountContext = Depends(require_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    return _call(mail.test_connection, body.config(), body.password)


@router.post("/list")
def mail_list(body: MailListIn,
              ctx: AccountContext = Depends(require_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    rows = _call(mail.list_recent, body.config(), body.password,
                 limit=body.limit)
    # 邮箱总数不在本次取数内：total 明示未知，不拿本页条数冒充。
    return {"messages": rows, "count": len(rows), "total": None,
            "truncated": len(rows) >= max(1, body.limit)}


@router.post("/fetch")
def mail_fetch(body: MailFetchIn,
               ctx: AccountContext = Depends(require_account_principal),
               ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id)
    return _call(mail.fetch_text, body.config(), body.password,
                 body.message_id)


@router.post("/send")
def mail_send(body: MailSendIn,
              ctx: AccountContext = Depends(require_write_account_principal),
              ) -> Dict[str, Any]:
    require_space_context(ctx, body.space_id,
                          required_roles=SPACE_WRITE_ROLES)
    return _call(mail.send_mail, body.config(), body.password,
                 to=body.to, subject=body.subject, body=body.body,
                 approval_id=body.approval_id)
