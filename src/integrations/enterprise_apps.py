"""企业应用生产调用面核心（项目 Jira / CRM HubSpot / 客服 Zendesk）。

适配器本体在 ``jira_adapter`` / ``hubspot_adapter`` / ``zendesk_adapter``
（唯一权威，不另造第二套）；本模块只做生产接线：

* 凭据随本次请求传入、只用于本次连接，不存储、不回显、不进日志
  （通用企业邮箱 ``mail_imap`` 先例；Hughes 安装后自己连接，
  连接中心持久化登记待其定账号后另做）。
* ``base_url`` SSRF 守卫：只放行公网 https（net_guard 地址分类
  C 类）；本地实测须显式 ``allow_private=True``，API 面不开放此开关。
* 写操作带 ``approval_id``，经适配器中央审批守卫 fail-closed
  （``base_adapter`` 写方法统一包装），未批不执行。
* 未连/凭据错/网络错诚实分档，不冒充接通。
"""
from __future__ import annotations

import ipaddress
import socket
from typing import Any, Dict, Optional

from src.common.enterprise_value import (
    ent_allow_private, ent_approval_id, ent_count, ent_cursor,
    ent_error_message, ent_limit, ent_plain, ent_service, ent_text,
)
from .base_adapter import AuthType, IntegrationConfig, IntegrationError
from src.common.policy_value import HTTP_SCHEMES

SERVICES = ("jira", "hubspot", "zendesk")

_DEFAULT_BASE_URL = {
    "jira": "",
    "hubspot": "https://api.hubapi.com/",
    "zendesk": "",
}


class EnterpriseAppError(Exception):
    """企业应用操作失败，kind 为诚实分档。"""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def _guard_base_url(base_url: str, allow_private: bool) -> str:
    allow_private = ent_allow_private(allow_private)
    try:
        url = ent_text(base_url, "base_url", 512)
    except ValueError:
        raise EnterpriseAppError(
            "config_error", "服务地址形状不对") from None
    # 形状归 url_parse 权威：空 userinfo/坏端口/制表剥离此前照收。
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(url, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        raise EnterpriseAppError(
            "config_error", "服务地址必须是完整的 https 地址") from None
    if parsed.scheme != "https" and not allow_private:
        raise EnterpriseAppError("ssrf_blocked", "服务地址必须使用 https")
    if parsed.has_userinfo:
        raise EnterpriseAppError("config_error", "服务地址里不要带账号密码")
    if parsed.query_string or parsed.has_fragment:
        # query/fragment 此前骑行且尾斜杠拼到残片后，地址被改写。
        raise EnterpriseAppError(
            "config_error", "服务地址不要带查询参数或片段")
    if allow_private:
        return url if url.endswith("/") else url + "/"
    from src.ai.net_guard import classify_address, pin_validated_resolution

    try:
        infos = socket.getaddrinfo(parsed.host_ascii, None,
                                   proto=socket.IPPROTO_TCP)
    except OSError as exc:
        raise EnterpriseAppError(
            "network_error", "服务域名解析失败") from exc
    if not infos:
        raise EnterpriseAppError("network_error", "服务域名解析为空")
    addresses = []
    for info in infos:
        try:
            address = ipaddress.ip_address(info[4][0])
        except (ValueError, IndexError, TypeError) as exc:
            raise EnterpriseAppError(
                "network_error", "服务域名解析结果形状不对") from exc
        cls, _seg = classify_address(address)
        if cls != "C":
            raise EnterpriseAppError(
                "ssrf_blocked", "服务地址不是公网地址，已被安全守卫拒绝")
        addresses.append(address)
    # 校验过的解析钉到本线程：适配器随后建连不再二次解析，
    # 消 DNS rebinding 的校验-建连窗口（同 net_guard pin）。
    pin_validated_resolution(parsed.host_ascii, addresses)
    return url if url.endswith("/") else url + "/"


def _adapter(service: str, base_url: str, username: str, token: str,
             allow_private: bool):
    try:
        service = ent_service(service, SERVICES)
        token = ent_text(token, "token", 4096, required=True,
                         no_space=True)
        username = ent_text(username, "username", 255, no_space=True)
        base_url = ent_text(base_url, "base_url", 512)
    except ValueError:
        raise EnterpriseAppError(
            "config_error", "企业应用连接参数形状不对") from None
    url = _guard_base_url(base_url or _DEFAULT_BASE_URL[service],
                          allow_private)
    if service == "jira":
        if not username:
            raise EnterpriseAppError("config_error", "Jira 需要账号邮箱")
        from .jira_adapter import JiraAdapter
        return JiraAdapter(IntegrationConfig(
            name="jira", base_url=url, auth_type=AuthType.BASIC_AUTH,
            username=username, password=token, timeout=15, max_retries=0))
    if service == "hubspot":
        if username:
            raise EnterpriseAppError(
                "config_error", "HubSpot 只用令牌连接，不要填账号")
        from .hubspot_adapter import HubSpotAdapter
        return HubSpotAdapter(IntegrationConfig(
            name="hubspot", base_url=url,
            auth_type=AuthType.BEARER_TOKEN, access_token=token,
            timeout=15, max_retries=0))
    if not username:
        raise EnterpriseAppError("config_error", "Zendesk 需要客服邮箱")
    from .zendesk_adapter import ZendeskAdapter
    return ZendeskAdapter(IntegrationConfig(
        name="zendesk", base_url=url, auth_type=AuthType.BASIC_AUTH,
        username=username, api_key=token, timeout=15, max_retries=0))


def _plain(value: Any) -> Any:
    return ent_plain(value)


def _run(fn):
    try:
        return fn()
    except EnterpriseAppError:
        raise
    except ValueError as exc:
        # 适配器本体判定（crm_value 等）垃圾形状是配置错，
        # 不再原样冒泡成网关 500；消息脱敏不回显凭据。
        raise EnterpriseAppError(
            "config_error", ent_error_message(str(exc))) from exc
    except IntegrationError as exc:
        from .approval_gate import ApprovalRequiredError
        if isinstance(exc, ApprovalRequiredError):
            raise
        code = getattr(exc, "status_code", None)
        if isinstance(code, bool) or not isinstance(code, int):
            code = None
        kind = {401: "auth_error", 403: "auth_error",
                404: "not_found", 429: "rate_limited"}.get(
                    code, "upstream_error")
        raise EnterpriseAppError(
            kind, ent_error_message(str(exc))) from exc
    except (OSError, TimeoutError) as exc:
        raise EnterpriseAppError(
            "network_error", "企业应用网络调用失败") from exc
    except (TypeError, AttributeError, KeyError, IndexError) as exc:
        # 适配器形状/接线错诚实分档，不冒泡 500、不回显原文。
        raise EnterpriseAppError(
            "upstream_error", "企业应用上游返回形状不对") from exc


def _service_or_raise(service: str) -> str:
    # 分流前先归一：此前 " jira " 在 _adapter 内 strip 成 jira，
    # 调用方仍按原串分流落到 Zendesk 分支 AttributeError 崩面。
    try:
        return ent_service(service, SERVICES)
    except ValueError:
        raise EnterpriseAppError(
            "config_error", "企业应用连接参数形状不对") from None


def status() -> Dict[str, Any]:
    """诚实状态：生产面已接通，账号未连（Hughes 安装后自己连接）。"""
    return {
        "services": [
            {"service": "jira", "category": "project",
             "label": "Jira 项目", "connected": False,
             "note": "生产面已接通，未连账号"},
            {"service": "hubspot", "category": "crm",
             "label": "HubSpot CRM", "connected": False,
             "note": "生产面已接通，未连账号"},
            {"service": "zendesk", "category": "support",
             "label": "Zendesk 客服", "connected": False,
             "note": "生产面已接通，未连账号"},
        ],
        "credentials_stored": False,
        "write_requires_approval": True,
    }


def test_connection(service: str, base_url: str, username: str,
                    token: str, *, allow_private: bool = False
                    ) -> Dict[str, Any]:
    service = _service_or_raise(service)
    adapter = _adapter(service, base_url, username, token, allow_private)
    if _run(adapter.connect) is not True:
        raise EnterpriseAppError(
            "upstream_error", "企业应用连接未确认成功")
    st = adapter.get_status()
    extra = getattr(st, "extra", None)
    return {"service": service, "status": "connected",
            "detail": _plain(extra if isinstance(extra, dict) else {})}


def list_items(service: str, base_url: str, username: str, token: str,
               *, limit: int = 20, query: str = "",
               allow_private: bool = False) -> Dict[str, Any]:
    """读面：Jira 搜议题 / HubSpot 列联系人 / Zendesk 列工单。"""
    service = _service_or_raise(service)
    try:
        limit = ent_limit(limit)
        query = ent_text(query, "query", 1000)
    except ValueError:
        raise EnterpriseAppError(
            "config_error", "列表参数形状不对") from None
    adapter = _adapter(service, base_url, username, token, allow_private)

    def _list():
        if service == "jira":
            jql = query or "ORDER BY updated DESC"
            result = adapter.search_issues(jql, max_results=limit)
            return {"items": _plain(result.issues),
                    "total": ent_count(result.total)}
        if service == "hubspot":
            if query:
                # 此前 query 静默忽略、照列全部联系人冒充搜索结果。
                contacts = adapter.search_contacts(query, limit=limit)
                return {"items": _plain(contacts),
                        "next_cursor": None, "has_more": False}
            contacts, cursor, has_more = adapter.list_contacts(limit=limit)
            return {"items": _plain(contacts),
                    "next_cursor": ent_cursor(cursor),
                    "has_more": has_more is True}
        if query:
            tickets = adapter.search_tickets(query, page_size=limit)
            return {"items": _plain(tickets),
                    "total": ent_count(len(tickets)
                                       if isinstance(tickets, list)
                                       else 0),
                    "pages": 1 if tickets else 0}
        tickets, count, pages = adapter.list_tickets(page_size=limit)
        return {"items": _plain(tickets), "total": ent_count(count),
                "pages": ent_count(pages)}

    out = _run(_list)
    out["service"] = service
    return out


def create_item(service: str, base_url: str, username: str, token: str,
                *, title: str, body: str = "", project_key: str = "",
                email: str = "", approval_id: Optional[str] = None,
                allow_private: bool = False) -> Dict[str, Any]:
    """写面：恒经审批守卫，未批 fail-closed 不执行。"""
    service = _service_or_raise(service)
    try:
        title = ent_text(title, "title", 500, required=True)
        body = ent_text(body, "body", 20000, multiline=True)
        project_key = ent_text(project_key, "project_key", 64,
                               no_space=True)
        email = ent_text(email, "email", 320, no_space=True)
        approval_id = ent_approval_id(approval_id)
    except ValueError:
        raise EnterpriseAppError(
            "config_error", "创建参数形状不对") from None
    # 无关字段填了诚实拒绝，不静默忽略冒充已生效。
    irrelevant = {
        "jira": (("email", email),),
        "hubspot": (("project_key", project_key), ("body", body)),
        "zendesk": (("project_key", project_key), ("email", email)),
    }[service]
    for name, value in irrelevant:
        if value:
            raise EnterpriseAppError(
                "config_error", f"{service} 创建不用 {name}，请留空")
    adapter = _adapter(service, base_url, username, token, allow_private)

    def _create():
        if service == "jira":
            if not project_key:
                raise EnterpriseAppError(
                    "config_error", "Jira 建议题需要项目键")
            issue = adapter.create_issue(
                project_key, title,
                description=body, approval_id=approval_id)
            return {"item": _plain(issue)}
        if service == "hubspot":
            if not email:
                raise EnterpriseAppError(
                    "config_error", "HubSpot 建联系人需要邮箱")
            parts = title.split(None, 1)
            contact = adapter.create_contact(
                email, first_name=parts[0],
                last_name=parts[1] if len(parts) > 1 else "",
                approval_id=approval_id)
            return {"item": _plain(contact)}
        ticket = adapter.create_ticket(
            title, comment_body=body, approval_id=approval_id)
        return {"item": _plain(ticket)}

    out = _run(_create)
    out["service"] = service
    out["status"] = "created"
    return out
