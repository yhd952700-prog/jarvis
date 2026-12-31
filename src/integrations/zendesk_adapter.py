"""
Zendesk Integration Adapter for Jarvis AI OS.

Provides integration with Zendesk for tickets (create, list, update, solve),
users and organizations, comments, attachments, search,
ticket fields and forms, and satisfaction ratings.
"""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    credential_safe_urlopen,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.locale_value import language_tag_or_none
from src.common.path_quote import quote_segment
from src.common.zendesk_value import (
    crm_bool_or_raise, crm_config_text, crm_config_timeout,
    crm_config_token, crm_deep_copy, crm_email_or_raise,
    crm_int_value, crm_limit_or_raise, crm_retry_after,
    crm_text_value, crm_total_value, zendesk_base_url,
    zendesk_bool_value, zendesk_content_type_or_raise,
    zendesk_custom_fields_or_none, zendesk_dict_value,
    zendesk_enum_or_raise, zendesk_filename_or_raise,
    zendesk_id_or_raise, zendesk_id_value, zendesk_int_list_value,
    zendesk_kwargs_or_raise, zendesk_optional_id_or_raise,
    zendesk_optional_text_or_raise, zendesk_rows,
    zendesk_string_list_value, zendesk_tags_or_none,
    zendesk_text_or_raise, zendesk_time_or_raise,
    zendesk_uploads_or_none, zendesk_url_value,
)


class TicketStatus(str, Enum):
    """Zendesk ticket statuses."""
    NEW = "new"
    OPEN = "open"
    PENDING = "pending"
    HOLD = "hold"
    SOLVED = "solved"
    CLOSED = "closed"


class TicketPriority(str, Enum):
    """Zendesk ticket priorities."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TicketType(str, Enum):
    """Zendesk ticket types."""
    PROBLEM = "problem"
    INCIDENT = "incident"
    QUESTION = "question"
    TASK = "task"


class UserRole(str, Enum):
    """Zendesk user roles."""
    END_USER = "end-user"
    AGENT = "agent"
    ADMIN = "admin"


@dataclass
class ZendeskTicket:
    """Represents a Zendesk ticket."""
    id: int
    subject: str
    description: str = ""
    status: str = "new"
    priority: str = "normal"
    ticket_type: str = ""
    requester_id: int = 0
    assignee_id: int = 0
    group_id: int = 0
    organization_id: int = 0
    tags: List[str] = field(default_factory=list)
    custom_fields: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    solved_at: str = ""
    due_at: str = ""
    url: str = ""
    satisfaction_rating: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskComment:
    """Represents a ticket comment."""
    id: int
    body: str
    author_id: int = 0
    public: bool = True
    created_at: str = ""
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    via: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskUser:
    """Represents a Zendesk user."""
    id: int
    name: str
    email: str = ""
    role: str = "end-user"
    active: bool = True
    verified: bool = False
    organization_id: int = 0
    phone: str = ""
    time_zone: str = ""
    locale: str = ""
    created_at: str = ""
    updated_at: str = ""
    last_login_at: str = ""
    tags: List[str] = field(default_factory=list)
    user_fields: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskOrganization:
    """Represents a Zendesk organization."""
    id: int
    name: str
    details: str = ""
    notes: str = ""
    group_id: int = 0
    shared_tickets: bool = False
    shared_comments: bool = False
    tags: List[str] = field(default_factory=list)
    organization_fields: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    external_id: str = ""
    url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskAttachment:
    """Represents a Zendesk attachment."""
    id: int
    file_name: str
    content_url: str = ""
    content_type: str = ""
    size: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    inline: bool = False
    created_at: str = ""
    token: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskSearchResult:
    """Result from a Zendesk search."""
    results: List[Dict[str, Any]]
    total: int
    next_page: Optional[str] = None
    previous_page: Optional[str] = None
    count: int = 0


@dataclass
class ZendeskTicketField:
    """Represents a custom ticket field."""
    id: int
    title: str
    type_: str = ""
    description: str = ""
    required: bool = False
    active: bool = True
    position: int = 0
    custom_field_options: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskTicketForm:
    """Represents a ticket form."""
    id: int
    name: str
    display_name: str = ""
    description: str = ""
    active: bool = True
    position: int = 0
    ticket_field_ids: List[int] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ZendeskSatisfactionRating:
    """Represents a satisfaction rating."""
    id: int
    score: str = ""
    comment: str = ""
    ticket_id: int = 0
    assignee_id: int = 0
    group_id: int = 0
    requester_id: int = 0
    created_at: str = ""
    updated_at: str = ""
    reason: str = ""
    reason_id: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


class ZendeskAdapter(BaseIntegrationAdapter):
    """Zendesk REST API v2 adapter (tickets/comments/attachments/
    users/organizations/search/fields/forms/satisfaction)."""

    _STATUSES = ("new", "open", "pending", "hold", "solved", "closed")
    _PRIORITIES = ("low", "normal", "high", "urgent")
    _TYPES = ("problem", "incident", "question", "task")
    _ROLES = ("end-user", "agent", "admin")
    _SORT_BY = ("created_at", "updated_at", "priority", "status",
                "ticket_type", "relevance")
    _SEARCH_TYPES = ("ticket", "user", "organization", "article",
                     "group", "topic")
    _FIELD_TYPES = ("text", "textarea", "checkbox", "date",
                    "integer", "decimal", "regexp", "tagger",
                    "multiselect", "partialcreditcard")
    _SCORES = ("offered", "unoffered", "good", "bad",
               "good_with_comment", "bad_with_comment")

    def __init__(self, config: IntegrationConfig):
        # 配置形状判定归 zendesk_value：垃圾 base_url 拒绝
        # （无官方默认实例），name/凭据/超时垃圾不 repr 骑行。
        config.base_url = zendesk_base_url(config.base_url)
        config.name = crm_config_text(config.name, "zendesk")
        config.username = crm_config_text(config.username, "") or None
        config.api_key = crm_config_token(config.api_key)
        config.password = crm_config_token(config.password)
        config.timeout = crm_config_timeout(config.timeout)
        if not isinstance(config.auth_type, AuthType) \
                or config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BASIC_AUTH
        super().__init__(config)
        self._current_user_id: Optional[int] = None
        self._subdomain: Optional[str] = None

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Zendesk API...")
        try:
            data = self._api_call("GET", "users/me")
            user = data.get("user") if isinstance(data, dict) else None
            if not isinstance(user, dict):
                raise self._handle_error("Zendesk users/me malformed")
            self._current_user_id = zendesk_id_value(user.get("id")) or None
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info("Connected to Zendesk as %s",
                              crm_text_value(user.get("name"), 255))
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Zendesk'
    _disconnect_resets = {"_current_user_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "current_user_id": self._current_user_id,
            "subdomain": self._subdomain,
        })

    _probe_args = ('GET', 'users/me')
    _probe_key = 'user'

    # -- shared param judgement -------------------------------------
    def _page_params(self, page_size, page=None, sort_by=None,
                     sort_order=None):
        params: Dict[str, Any] = {
            "per_page": crm_limit_or_raise(page_size, 100)}
        if sort_by is not None:
            params["sort_by"] = zendesk_enum_or_raise(
                sort_by, "sort_by", self._SORT_BY, "created_at")
        if sort_order is not None:
            params["sort_order"] = zendesk_enum_or_raise(
                sort_order, "sort_order", ("asc", "desc"), "desc")
        if page is not None:
            params["page"] = zendesk_id_or_raise(page, "page")
        return params

    @staticmethod
    def _row(data, key):
        row = data.get(key) if isinstance(data, dict) else None
        return row if isinstance(row, dict) else {}

    # -- Tickets -----------------------------------------------------
    def list_tickets(self, status=None, priority=None,
                     assignee_id=None, requester_id=None,
                     organization_id=None, group_id=None,
                     sort_by="created_at", sort_order="desc",
                     page_size=100, page=None):
        params = self._page_params(page_size, page, sort_by, sort_order)
        if status is not None:
            params["status"] = zendesk_enum_or_raise(
                status, "status", self._STATUSES)
        if priority is not None:
            params["priority"] = zendesk_enum_or_raise(
                priority, "priority", self._PRIORITIES)
        for key, value in (("assignee_id", assignee_id),
                           ("requester_id", requester_id),
                           ("organization_id", organization_id),
                           ("group_id", group_id)):
            clean = zendesk_optional_id_or_raise(value, key)
            if clean is not None:
                params[key] = clean
        data = self._api_call("GET", "tickets", params=params)
        tickets = [self._parse_ticket(t)
                   for t in zendesk_rows(data, "tickets")]
        count = crm_total_value(data, "count")
        total_pages = -(-count // params["per_page"]) if count else 0
        return tickets, count, total_pages

    def get_ticket(self, ticket_id):
        data = self._api_call(
            "GET", f"tickets/{quote_segment(zendesk_id_or_raise(ticket_id, 'ticket_id'))}")
        return self._parse_ticket(self._row(data, "ticket"))

    def create_ticket(self, subject, comment_body="",
                      requester_name="", requester_email="",
                      requester_id=None, priority="normal",
                      status="new", ticket_type="", tags=None,
                      custom_fields=None, assignee_id=None,
                      group_id=None, organization_id=None, **kwargs):
        # 写面形状先全判后调用，垃圾零调用拒绝；kwargs 不得
        # 覆盖 comment/requester 等内部字段，approval_id 不漏入。
        ticket: Dict[str, Any] = {
            "subject": zendesk_text_or_raise(subject, "subject", 1000),
            "priority": zendesk_enum_or_raise(
                priority, "priority", self._PRIORITIES, "normal"),
            "status": zendesk_enum_or_raise(
                status, "status", self._STATUSES, "new"),
        }
        body = zendesk_optional_text_or_raise(
            comment_body, "comment_body", 100000, multiline=True)
        if ticket_type:
            ticket["type"] = zendesk_enum_or_raise(
                ticket_type, "type", self._TYPES)
        clean_tags = zendesk_tags_or_none(tags)
        if clean_tags:
            ticket["tags"] = clean_tags
        clean_fields = zendesk_custom_fields_or_none(custom_fields)
        if clean_fields:
            ticket["custom_fields"] = clean_fields
        for key, value in (("assignee_id", assignee_id),
                           ("group_id", group_id),
                           ("organization_id", organization_id),
                           ("requester_id", requester_id)):
            clean = zendesk_optional_id_or_raise(value, key)
            if clean is not None:
                ticket[key] = clean
        ticket.update(zendesk_kwargs_or_raise(kwargs, {
            "subject", "priority", "status", "type", "tags",
            "custom_fields", "assignee_id", "group_id",
            "organization_id", "requester_id", "requester",
            "comment"}))
        name = zendesk_optional_text_or_raise(
            requester_name, "requester_name")
        email = zendesk_optional_text_or_raise(
            requester_email, "requester_email", 320)
        if email:
            email = crm_email_or_raise(email)
        if name and email and "requester_id" not in ticket:
            ticket["requester"] = {"name": name, "email": email}
        ticket["comment"] = {"body": body or ticket["subject"]}
        data = self._api_call("POST", "tickets",
                              json_body={"ticket": ticket})
        return self._parse_ticket(self._row(data, "ticket"))

    def _ticket_fields_or_raise(self, kwargs):
        out = zendesk_kwargs_or_raise(kwargs, {"comment", "requester"})
        if "status" in out:
            out["status"] = zendesk_enum_or_raise(
                out["status"], "status", self._STATUSES)
        if "priority" in out:
            out["priority"] = zendesk_enum_or_raise(
                out["priority"], "priority", self._PRIORITIES)
        if "type" in out:
            out["type"] = zendesk_enum_or_raise(
                out["type"], "type", self._TYPES)
        if "subject" in out:
            out["subject"] = zendesk_text_or_raise(
                out["subject"], "subject", 1000)
        if "tags" in out:
            out["tags"] = zendesk_tags_or_none(out["tags"]) or []
        if "custom_fields" in out:
            out["custom_fields"] = zendesk_custom_fields_or_none(
                out["custom_fields"]) or []
        for key in ("assignee_id", "group_id", "organization_id",
                    "requester_id"):
            if key in out:
                out[key] = zendesk_optional_id_or_raise(out[key], key)
        return out

    def update_ticket(self, ticket_id, comment_body="",
                      comment_public=True, **kwargs):
        clean_id = zendesk_id_or_raise(ticket_id, "ticket_id")
        ticket = self._ticket_fields_or_raise(kwargs)
        body = zendesk_optional_text_or_raise(
            comment_body, "comment_body", 100000, multiline=True)
        public = crm_bool_or_raise(comment_public, "comment_public")
        if body:
            ticket["comment"] = {"body": body, "public": public}
        data = self._api_call("PUT", f"tickets/{quote_segment(clean_id)}",
                              json_body={"ticket": ticket})
        return self._parse_ticket(self._row(data, "ticket"))

    def solve_ticket(self, ticket_id, comment_body="",
                     comment_public=True):
        return self.update_ticket(
            ticket_id, comment_body=comment_body,
            comment_public=comment_public, status="solved")

    def close_ticket(self, ticket_id):
        return self.update_ticket(ticket_id, status="closed")

    def assign_ticket(self, ticket_id, assignee_id, comment_body=""):
        return self.update_ticket(
            ticket_id, comment_body=comment_body,
            assignee_id=zendesk_id_or_raise(assignee_id, "assignee_id"))

    def delete_ticket(self, ticket_id) -> bool:
        return self._delete_bool(
            f"tickets/{quote_segment(zendesk_id_or_raise(ticket_id, 'ticket_id'))}")

    def get_ticket_count(self, status=None, view_id=None) -> int:
        if view_id is not None:
            data = self._api_call(
                "GET",
                f"views/{quote_segment(zendesk_id_or_raise(view_id, 'view_id'))}/count")
            view = self._row(data, "view_count")
            return max(crm_int_value(view.get("value")), 0)
        _, count, _ = self.list_tickets(status=status, page_size=1)
        return count

    # -- Comments ----------------------------------------------------
    def list_comments(self, ticket_id, sort_order="asc",
                      include_inline_images=False, page_size=100):
        params = self._page_params(page_size, None, None, sort_order)
        if crm_bool_or_raise(include_inline_images,
                             "include_inline_images"):
            params["include_inline_images"] = "true"
        clean_id = zendesk_id_or_raise(ticket_id, "ticket_id")
        data = self._api_call("GET", f"tickets/{quote_segment(clean_id)}/comments",
                              params=params)
        comments = [self._parse_comment(c)
                    for c in zendesk_rows(data, "comments")]
        return comments, crm_total_value(data, "count")

    def add_comment(self, ticket_id, body, public=True,
                    author_id=None, uploads=None):
        clean_id = zendesk_id_or_raise(ticket_id, "ticket_id")
        comment: Dict[str, Any] = {
            "body": zendesk_text_or_raise(
                body, "comment body", 100000, multiline=True),
            # 私密评论假值字符串绝不读公开
            "public": crm_bool_or_raise(public, "public"),
        }
        author = zendesk_optional_id_or_raise(author_id, "author_id")
        if author is not None:
            comment["author_id"] = author
        clean_uploads = zendesk_uploads_or_none(uploads)
        if clean_uploads:
            comment["uploads"] = clean_uploads
        data = self._api_call(
            "PUT", f"tickets/{quote_segment(clean_id)}",
            json_body={"ticket": {"comment": comment}})
        ticket = self._row(data, "ticket")
        return ZendeskComment(
            id=0, body=comment["body"], public=comment["public"],
            author_id=author or 0,
            extra={"ticket_updated": crm_deep_copy(ticket)})

    def get_comment(self, ticket_id, comment_id):
        data = self._api_call(
            "GET",
            f"tickets/{quote_segment(zendesk_id_or_raise(ticket_id, 'ticket_id'))}"
            f"/comments/{quote_segment(zendesk_id_or_raise(comment_id, 'comment_id'))}")
        return self._parse_comment(self._row(data, "comment"))

    # -- Attachments -------------------------------------------------
    def upload_attachment(self, filename, file_content,
                          content_type="application/octet-stream",
                          token=""):
        from urllib.parse import urlencode
        name = zendesk_filename_or_raise(filename)
        if not isinstance(file_content, (bytes, bytearray)) \
                or not file_content or len(file_content) > 100_000_000:
            raise ValueError("invalid zendesk file_content")
        clean_type = zendesk_content_type_or_raise(content_type)
        clean_token = zendesk_optional_text_or_raise(token, "token", 255)
        if clean_token and any(ch.isspace() for ch in clean_token):
            raise ValueError("invalid zendesk token")
        query = {"filename": name}
        if clean_token:
            query["token"] = clean_token
        url = self._build_url(f"uploads?{urlencode(query)}")
        self._check_rate_limit()
        self._mark_request()
        headers = {
            "Authorization": self._get_auth_header(),
            "Content-Type": clean_type,
            "Accept": "application/json",
        }
        self._log_request("POST", url, headers,
                          f"<{len(file_content)} bytes>")
        try:
            import urllib.request
            req = urllib.request.Request(
                url, data=bytes(file_content), headers=headers,
                method="POST")
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response("POST", url, resp.status, resp_body)
                data = json.loads(resp_body)
                upload = self._row(data, "upload")
                attachment = upload.get("attachment")
                parsed = self._parse_attachment(
                    attachment if isinstance(attachment, dict) else upload)
                if not parsed.token:
                    parsed.token = crm_text_value(upload.get("token"), 255)
                return parsed
        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            raise self._handle_error(
                f"Upload failed: {e.code}", status_code=e.code,
                response_body=resp_body)

    def get_attachment(self, attachment_id):
        data = self._api_call(
            "GET",
            f"attachments/{quote_segment(zendesk_id_or_raise(attachment_id, 'attachment_id'))}")
        return self._parse_attachment(self._row(data, "attachment"))

    def delete_attachment(self, attachment_id) -> bool:
        return self._delete_bool(
            f"attachments/{quote_segment(zendesk_id_or_raise(attachment_id, 'attachment_id'))}")

    # -- Users -------------------------------------------------------
    def list_users(self, role=None, organization_id=None,
                   page_size=100, page=None):
        params = self._page_params(page_size, page)
        if role is not None:
            params["role"] = zendesk_enum_or_raise(role, "role",
                                                   self._ROLES)
        org = zendesk_optional_id_or_raise(organization_id,
                                           "organization_id")
        if org is not None:
            params["organization_id"] = org
        data = self._api_call("GET", "users", params=params)
        users = [self._parse_user(u) for u in zendesk_rows(data, "users")]
        return users, crm_total_value(data, "count")

    def get_user(self, user_id):
        data = self._api_call(
            "GET", f"users/{quote_segment(zendesk_id_or_raise(user_id, 'user_id'))}")
        return self._parse_user(self._row(data, "user"))

    def get_current_user(self):
        data = self._api_call("GET", "users/me")
        return self._parse_user(self._row(data, "user"))

    def create_user(self, name, email="", role="end-user",
                    organization_id=None, phone="", verified=False,
                    tags=None, **kwargs):
        user: Dict[str, Any] = {
            "name": zendesk_text_or_raise(name, "name"),
            "role": zendesk_enum_or_raise(role, "role", self._ROLES,
                                          "end-user"),
            "verified": crm_bool_or_raise(verified, "verified"),
        }
        clean_email = zendesk_optional_text_or_raise(email, "email", 320)
        if clean_email:
            user["email"] = crm_email_or_raise(clean_email)
        org = zendesk_optional_id_or_raise(organization_id,
                                           "organization_id")
        if org is not None:
            user["organization_id"] = org
        clean_phone = zendesk_optional_text_or_raise(phone, "phone", 64)
        if clean_phone:
            user["phone"] = clean_phone
        clean_tags = zendesk_tags_or_none(tags)
        if clean_tags:
            user["tags"] = clean_tags
        user.update(zendesk_kwargs_or_raise(kwargs, {
            "name", "email", "role", "verified", "organization_id",
            "phone", "tags"}))
        data = self._api_call("POST", "users", json_body={"user": user})
        return self._parse_user(self._row(data, "user"))

    def update_user(self, user_id, **kwargs):
        clean_id = zendesk_id_or_raise(user_id, "user_id")
        user = zendesk_kwargs_or_raise(kwargs, set())
        if "role" in user:
            user["role"] = zendesk_enum_or_raise(user["role"], "role",
                                                 self._ROLES)
        if "email" in user:
            user["email"] = crm_email_or_raise(user["email"])
        if "name" in user:
            user["name"] = zendesk_text_or_raise(user["name"], "name")
        for key in ("verified", "active", "suspended"):
            if key in user:
                user[key] = crm_bool_or_raise(user[key], key)
        if "tags" in user:
            user["tags"] = zendesk_tags_or_none(user["tags"]) or []
        if "organization_id" in user:
            user["organization_id"] = zendesk_optional_id_or_raise(
                user["organization_id"], "organization_id")
        data = self._api_call("PUT", f"users/{quote_segment(clean_id)}",
                              json_body={"user": user})
        return self._parse_user(self._row(data, "user"))

    def delete_user(self, user_id) -> bool:
        return self._delete_bool(
            f"users/{quote_segment(zendesk_id_or_raise(user_id, 'user_id'))}")

    def search_users(self, query, role=None, page_size=100):
        params = self._page_params(page_size)
        params["query"] = zendesk_text_or_raise(query, "query", 1000)
        if role is not None:
            params["role"] = zendesk_enum_or_raise(role, "role",
                                                   self._ROLES)
        data = self._api_call("GET", "users/search", params=params)
        return [self._parse_user(u) for u in zendesk_rows(data, "users")]

    # -- Organizations -----------------------------------------------
    def list_organizations(self, page_size=100, page=None):
        params = self._page_params(page_size, page)
        data = self._api_call("GET", "organizations", params=params)
        orgs = [self._parse_organization(o)
                for o in zendesk_rows(data, "organizations")]
        return orgs, crm_total_value(data, "count")

    def get_organization(self, org_id):
        data = self._api_call(
            "GET",
            f"organizations/{quote_segment(zendesk_id_or_raise(org_id, 'organization_id'))}")
        return self._parse_organization(self._row(data, "organization"))

    def create_organization(self, name, details="", notes="",
                            group_id=None, shared_tickets=False,
                            tags=None, **kwargs):
        org: Dict[str, Any] = {
            "name": zendesk_text_or_raise(name, "name"),
            "shared_tickets": crm_bool_or_raise(shared_tickets,
                                                "shared_tickets"),
        }
        for key, value, limit in (("details", details, 10000),
                                  ("notes", notes, 10000)):
            clean = zendesk_optional_text_or_raise(
                value, key, limit, multiline=True)
            if clean:
                org[key] = clean
        group = zendesk_optional_id_or_raise(group_id, "group_id")
        if group is not None:
            org["group_id"] = group
        clean_tags = zendesk_tags_or_none(tags)
        if clean_tags:
            org["tags"] = clean_tags
        org.update(zendesk_kwargs_or_raise(kwargs, {
            "name", "details", "notes", "group_id", "shared_tickets",
            "tags"}))
        data = self._api_call("POST", "organizations",
                              json_body={"organization": org})
        return self._parse_organization(self._row(data, "organization"))

    def update_organization(self, org_id, **kwargs):
        clean_id = zendesk_id_or_raise(org_id, "organization_id")
        org = zendesk_kwargs_or_raise(kwargs, set())
        if "name" in org:
            org["name"] = zendesk_text_or_raise(org["name"], "name")
        for key in ("shared_tickets", "shared_comments"):
            if key in org:
                org[key] = crm_bool_or_raise(org[key], key)
        if "tags" in org:
            org["tags"] = zendesk_tags_or_none(org["tags"]) or []
        if "group_id" in org:
            org["group_id"] = zendesk_optional_id_or_raise(
                org["group_id"], "group_id")
        data = self._api_call("PUT", f"organizations/{quote_segment(clean_id)}",
                              json_body={"organization": org})
        return self._parse_organization(self._row(data, "organization"))

    def delete_organization(self, org_id) -> bool:
        return self._delete_bool(
            f"organizations/{quote_segment(zendesk_id_or_raise(org_id, 'organization_id'))}")

    # -- Search ------------------------------------------------------
    def search(self, query, search_type="ticket",
               sort_by="created_at", sort_order="desc",
               page_size=100, page=None):
        params = self._page_params(page_size, page, sort_by, sort_order)
        params["query"] = zendesk_text_or_raise(query, "query", 1000)
        if search_type:
            params["filter[type]"] = zendesk_enum_or_raise(
                search_type, "search_type", self._SEARCH_TYPES)
        data = self._api_call("GET", "search", params=params)
        results = [crm_deep_copy(r) for r in zendesk_rows(data, "results")]
        count = crm_total_value(data, "count")
        next_page = zendesk_url_value(
            data.get("next_page") if isinstance(data, dict) else None)
        prev_page = zendesk_url_value(
            data.get("previous_page") if isinstance(data, dict) else None)
        return ZendeskSearchResult(
            results=results, total=count,
            next_page=next_page or None,
            previous_page=prev_page or None, count=count)

    def search_tickets(self, query, **kwargs):
        result = self.search(query, search_type="ticket", **kwargs)
        return [self._parse_ticket(t) for t in result.results]

    # -- Ticket fields / forms ---------------------------------------
    def list_ticket_fields(self, active_only=False):
        only = crm_bool_or_raise(active_only, "active_only")
        data = self._api_call("GET", "ticket_fields")
        fields = [self._parse_ticket_field(f)
                  for f in zendesk_rows(data, "ticket_fields")]
        return [f for f in fields if f.active] if only else fields

    def get_ticket_field(self, field_id):
        data = self._api_call(
            "GET",
            f"ticket_fields/{quote_segment(zendesk_id_or_raise(field_id, 'field_id'))}")
        return self._parse_ticket_field(self._row(data, "ticket_field"))

    def create_ticket_field(self, title, type_="text", description="",
                            required=False, active=True, **kwargs):
        field: Dict[str, Any] = {
            "title": zendesk_text_or_raise(title, "title"),
            "type": zendesk_enum_or_raise(type_, "type",
                                          self._FIELD_TYPES, "text"),
            "required": crm_bool_or_raise(required, "required"),
            "active": crm_bool_or_raise(active, "active"),
        }
        clean_desc = zendesk_optional_text_or_raise(
            description, "description", 10000, multiline=True)
        if clean_desc:
            field["description"] = clean_desc
        field.update(zendesk_kwargs_or_raise(kwargs, {
            "title", "type", "description", "required", "active"}))
        data = self._api_call("POST", "ticket_fields",
                              json_body={"ticket_field": field})
        return self._parse_ticket_field(self._row(data, "ticket_field"))

    def list_ticket_forms(self, active_only=False):
        only = crm_bool_or_raise(active_only, "active_only")
        data = self._api_call("GET", "ticket_forms")
        forms = [self._parse_ticket_form(f)
                 for f in zendesk_rows(data, "ticket_forms")]
        return [f for f in forms if f.active] if only else forms

    def get_ticket_form(self, form_id):
        data = self._api_call(
            "GET",
            f"ticket_forms/{quote_segment(zendesk_id_or_raise(form_id, 'form_id'))}")
        return self._parse_ticket_form(self._row(data, "ticket_form"))

    # -- Satisfaction ratings ----------------------------------------
    def list_satisfaction_ratings(self, score=None, start_time=None,
                                  end_time=None, page_size=100):
        params = self._page_params(page_size)
        if score is not None:
            params["score"] = zendesk_enum_or_raise(score, "score",
                                                    self._SCORES)
        if start_time is not None:
            params["start_time"] = zendesk_time_or_raise(
                start_time, "start_time")
        if end_time is not None:
            params["end_time"] = zendesk_time_or_raise(
                end_time, "end_time")
        data = self._api_call("GET", "satisfaction_ratings",
                              params=params)
        ratings = [self._parse_satisfaction_rating(r)
                   for r in zendesk_rows(data, "satisfaction_ratings")]
        return ratings, crm_total_value(data, "count")

    def get_satisfaction_rating(self, rating_id):
        data = self._api_call(
            "GET",
            "satisfaction_ratings/"
            f"{quote_segment(zendesk_id_or_raise(rating_id, 'rating_id'))}")
        return self._parse_satisfaction_rating(
            self._row(data, "satisfaction_rating"))

    # -- Parsing helpers (读面清洗，extra 深拷贝不别名) -------------
    @staticmethod
    def _clean(data):
        return data if isinstance(data, dict) else {}

    def _parse_ticket(self, data):
        data = self._clean(data)
        return ZendeskTicket(
            id=zendesk_id_value(data.get("id")),
            subject=crm_text_value(data.get("subject"), 1000),
            description=crm_text_value(data.get("description"), 100000),
            status=crm_text_value(data.get("status"), 64) or "new",
            priority=crm_text_value(data.get("priority"), 64) or "normal",
            ticket_type=crm_text_value(data.get("type"), 64),
            requester_id=zendesk_id_value(data.get("requester_id")),
            assignee_id=zendesk_id_value(data.get("assignee_id")),
            group_id=zendesk_id_value(data.get("group_id")),
            organization_id=zendesk_id_value(data.get("organization_id")),
            tags=zendesk_string_list_value(data.get("tags")),
            custom_fields=[crm_deep_copy(c) for c in
                           zendesk_rows({"r": data.get("custom_fields")},
                                        "r")],
            created_at=crm_text_value(data.get("created_at"), 64),
            updated_at=crm_text_value(data.get("updated_at"), 64),
            solved_at=crm_text_value(data.get("solved_at"), 64),
            due_at=crm_text_value(data.get("due_at"), 64),
            url=zendesk_url_value(data.get("url")),
            satisfaction_rating=zendesk_dict_value(
                data.get("satisfaction_rating")),
            extra=crm_deep_copy(data),
        )

    def _parse_comment(self, data):
        data = self._clean(data)
        return ZendeskComment(
            id=zendesk_id_value(data.get("id")),
            body=crm_text_value(data.get("body"), 100000),
            author_id=zendesk_id_value(data.get("author_id")),
            public=zendesk_bool_value(data, "public", True),
            created_at=crm_text_value(data.get("created_at"), 64),
            attachments=[crm_deep_copy(a) for a in
                         zendesk_rows({"r": data.get("attachments")}, "r")],
            via=zendesk_dict_value(data.get("via")),
            extra=crm_deep_copy(data),
        )

    def _parse_user(self, data):
        data = self._clean(data)
        return ZendeskUser(
            id=zendesk_id_value(data.get("id")),
            name=crm_text_value(data.get("name"), 255),
            email=crm_text_value(data.get("email"), 320),
            role=crm_text_value(data.get("role"), 64) or "end-user",
            active=zendesk_bool_value(data, "active", True),
            verified=zendesk_bool_value(data, "verified"),
            organization_id=zendesk_id_value(data.get("organization_id")),
            phone=crm_text_value(data.get("phone"), 64),
            time_zone=crm_text_value(data.get("time_zone"), 64),
            locale=language_tag_or_none(data.get("locale")) or "",
            created_at=crm_text_value(data.get("created_at"), 64),
            updated_at=crm_text_value(data.get("updated_at"), 64),
            last_login_at=crm_text_value(data.get("last_login_at"), 64),
            tags=zendesk_string_list_value(data.get("tags")),
            user_fields=zendesk_dict_value(data.get("user_fields")),
            extra=crm_deep_copy(data),
        )

    def _parse_organization(self, data):
        data = self._clean(data)
        return ZendeskOrganization(
            id=zendesk_id_value(data.get("id")),
            name=crm_text_value(data.get("name"), 255),
            details=crm_text_value(data.get("details"), 10000),
            notes=crm_text_value(data.get("notes"), 10000),
            group_id=zendesk_id_value(data.get("group_id")),
            shared_tickets=zendesk_bool_value(data, "shared_tickets"),
            shared_comments=zendesk_bool_value(data, "shared_comments"),
            tags=zendesk_string_list_value(data.get("tags")),
            organization_fields=zendesk_dict_value(
                data.get("organization_fields")),
            created_at=crm_text_value(data.get("created_at"), 64),
            updated_at=crm_text_value(data.get("updated_at"), 64),
            external_id=crm_text_value(data.get("external_id"), 255),
            url=zendesk_url_value(data.get("url")),
            extra=crm_deep_copy(data),
        )

    def _parse_attachment(self, data):
        data = self._clean(data)
        width = zendesk_id_value(data.get("width"))
        height = zendesk_id_value(data.get("height"))
        return ZendeskAttachment(
            id=zendesk_id_value(data.get("id")),
            file_name=crm_text_value(data.get("file_name"), 255),
            content_url=zendesk_url_value(data.get("content_url")),
            content_type=crm_text_value(data.get("content_type"), 128),
            size=max(crm_int_value(data.get("size")), 0),
            width=width or None,
            height=height or None,
            inline=zendesk_bool_value(data, "inline"),
            created_at=crm_text_value(data.get("created_at"), 64),
            token=crm_text_value(data.get("token"), 255),
            extra=crm_deep_copy(data),
        )

    def _parse_ticket_field(self, data):
        data = self._clean(data)
        return ZendeskTicketField(
            id=zendesk_id_value(data.get("id")),
            title=crm_text_value(data.get("title"), 255),
            type_=crm_text_value(data.get("type"), 64),
            description=crm_text_value(data.get("description"), 10000),
            required=zendesk_bool_value(data, "required"),
            active=zendesk_bool_value(data, "active", True),
            position=crm_int_value(data.get("position")),
            custom_field_options=[crm_deep_copy(o) for o in zendesk_rows(
                {"r": data.get("custom_field_options")}, "r")],
            extra=crm_deep_copy(data),
        )

    def _parse_ticket_form(self, data):
        data = self._clean(data)
        return ZendeskTicketForm(
            id=zendesk_id_value(data.get("id")),
            name=crm_text_value(data.get("name"), 255),
            display_name=crm_text_value(data.get("display_name"), 255),
            description=crm_text_value(data.get("description"), 10000),
            active=zendesk_bool_value(data, "active", True),
            position=crm_int_value(data.get("position")),
            ticket_field_ids=zendesk_int_list_value(
                data.get("ticket_field_ids")),
            extra=crm_deep_copy(data),
        )

    def _parse_satisfaction_rating(self, data):
        data = self._clean(data)
        return ZendeskSatisfactionRating(
            id=zendesk_id_value(data.get("id")),
            score=crm_text_value(data.get("score"), 64),
            comment=crm_text_value(data.get("comment"), 10000),
            ticket_id=zendesk_id_value(data.get("ticket_id")),
            assignee_id=zendesk_id_value(data.get("assignee_id")),
            group_id=zendesk_id_value(data.get("group_id")),
            requester_id=zendesk_id_value(data.get("requester_id")),
            created_at=crm_text_value(data.get("created_at"), 64),
            updated_at=crm_text_value(data.get("updated_at"), 64),
            reason=crm_text_value(data.get("reason"), 255),
            reason_id=zendesk_id_value(data.get("reason_id")),
            extra=crm_deep_copy(data),
        )

    # -- Internal API helpers ----------------------------------------
    def _get_auth_header(self) -> str:
        username = self.config.username or ""
        password = self.config.api_key or self.config.password or ""
        credentials = f"{username}:{password}".encode("utf-8")
        encoded = base64.b64encode(credentials).decode("utf-8")
        return f"Basic {encoded}"

    def _make_request(self, method, path, params, json_body):
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(path)
        headers = {
            "Authorization": self._get_auth_header(),
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }
        # 空 dict 照发 {}（此前不发体）
        body_str = json.dumps(json_body) if json_body is not None else ""
        self._log_request(method, url, headers, body_str or params)
        try:
            import urllib.request
            from urllib.parse import urlencode
            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"
            data = body_str.encode("utf-8") \
                if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method)
            with credential_safe_urlopen(
                    req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(method, url, resp.status, resp_body)
                if resp.status == 204 or not resp_body:
                    return {}
                return json.loads(resp_body)
        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)
            if e.code == 429:
                retry_after = crm_retry_after(
                    e.headers.get("Retry-After", 10))
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"Zendesk rate limited, retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name)
            if e.code in (401, 403):
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    f"Authentication failed (HTTP {e.code})",
                    status_code=e.code, response_body=resp_body)
            raise self._handle_error(
                f"Zendesk API error {e.code}: {e.reason}",
                status_code=e.code, response_body=resp_body)
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request failed: {e}")
