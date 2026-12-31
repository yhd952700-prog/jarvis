"""
Brevo (Sendinblue) Integration Adapter for Jarvis AI OS.

Provides integration with Brevo (formerly Sendinblue) for transactional email,
email campaigns, contacts management, lists and folders, SMS sending,
templates, webhooks, and statistics.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    credential_safe_urlopen,
    BoundedTtlDict,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
    HmacHexWebhookMixin,
)
from src.common.path_quote import quote_segment
from src.common.sms_value import (
    sms_content_or_raise, sms_count_or_raise, sms_credits_or_raise,
    sms_events_value, sms_extra_value, sms_recipient_or_raise,
    sms_response_fields, sms_scheduled_or_raise, sms_sender_or_raise,
    sms_tag_or_raise, sms_type_or_raise, sms_web_url_or_raise,
)
from src.common.mail_value import (
    mail_attachments_or_raise, mail_body_or_raise,
    mail_date_or_raise, mail_dict_value,
    mail_email_or_raise, mail_email_value, mail_extra_or_raise,
    mail_flag_or_raise, mail_flag_value, mail_headers_or_raise,
    mail_id_list_or_raise, mail_id_list_value, mail_id_or_raise,
    mail_int_value, mail_json_or_raise, mail_limit_or_raise,
    mail_name_or_raise, mail_offset_or_raise,
    mail_optional_text_or_raise,
    mail_recipient_or_raise,
    mail_recipients_or_raise, mail_rows,
    mail_scheduled_or_raise, mail_str_list_or_raise,
    mail_str_list_value, mail_subject_or_raise,
    mail_text_or_raise, mail_text_value, mail_url_or_raise,
)


class BrevoEmailEventType(str, Enum):
    """Email event types."""
    SENT = "sent"
    DELIVERED = "delivered"
    OPENED = "opened"
    CLICKED = "clicked"
    SOFT_BOUNCE = "soft_bounce"
    HARD_BOUNCE = "hard_bounce"
    COMPLAINT = "complaint"
    UNIQUE_OPEN = "unique_opened"
    UNSUBSCRIPTION = "unsubscribed"
    BLOCKED = "blocked"
    ERROR = "error"
    DEFERRED = "deferred"
    INVALID_EMAIL = "invalid_email"


class BrevoSmsEventType(str, Enum):
    """SMS event types."""
    SENT = "sent"
    DELIVERED = "delivered"
    ANSWERED = "answered"
    SOFT_BOUNCE = "soft_bounce"
    HARD_BOUNCE = "hard_bounce"
    UNSUBSCRIPTION = "unsubscribed"
    REJECTED = "rejected"
    NOT_DELIVERED = "not_delivered"


class BrevoContactStatus(str, Enum):
    """Contact subscription status."""
    SUBSCRIBED = "subscribed"
    UNSUBSCRIBED = "unsubscribed"


@dataclass
class BrevoSender:
    """Represents a Brevo sender identity."""
    name: str = ""
    email: str = ""
    id: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # mail-check-b：直构同判定，容器/repr 不骑行。
        self.name = mail_name_or_raise(self.name)
        if self.email:
            self.email = mail_email_or_raise(self.email)
        if isinstance(self.id, bool) or not isinstance(self.id, int) \
                or self.id < 0:
            raise ValueError("invalid mail sender id")
        self.extra = mail_extra_or_raise(self.extra)


@dataclass
class BrevoEmailRecipient:
    """Represents an email recipient."""
    email: str
    name: str = ""

    def __post_init__(self):
        self.email = mail_email_or_raise(self.email)
        self.name = mail_name_or_raise(self.name)


@dataclass
class BrevoSendEmailRequest:
    """Represents a transactional email request."""
    to: List[BrevoEmailRecipient]
    sender: BrevoSender
    subject: str = ""
    html_content: str = ""
    text_content: str = ""
    cc: List[BrevoEmailRecipient] = field(default_factory=list)
    bcc: List[BrevoEmailRecipient] = field(default_factory=list)
    reply_to: Optional[BrevoEmailRecipient] = None
    attachment: List[Dict[str, Any]] = field(default_factory=list)
    headers: Dict[str, str] = field(default_factory=dict)
    params: Dict[str, Any] = field(default_factory=dict)
    template_id: int = 0
    tags: List[str] = field(default_factory=list)
    scheduled_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        mail_recipients_or_raise(self.to, "to", required=True)
        mail_recipient_or_raise(self.sender)
        self.subject = mail_subject_or_raise(self.subject)
        self.html_content = mail_body_or_raise(
            self.html_content, "html_content")
        self.text_content = mail_body_or_raise(
            self.text_content, "text_content")
        mail_recipients_or_raise(self.cc, "cc")
        mail_recipients_or_raise(self.bcc, "bcc")
        if self.reply_to is not None:
            mail_recipient_or_raise(self.reply_to)
        self.attachment = mail_attachments_or_raise(self.attachment)
        self.headers = mail_headers_or_raise(self.headers)
        if not isinstance(self.params, dict):
            raise ValueError("invalid mail params")
        self.params = mail_json_or_raise(self.params, "params")
        if isinstance(self.template_id, bool) \
                or not isinstance(self.template_id, int) \
                or self.template_id < 0:
            raise ValueError("invalid mail template_id")
        self.tags = mail_str_list_or_raise(self.tags, "tags")
        self.scheduled_at = mail_scheduled_or_raise(self.scheduled_at)
        self.extra = mail_extra_or_raise(self.extra)


@dataclass
class BrevoEmailResponse:
    """Represents a transactional email response."""
    message_id: str = ""
    message_ids: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoContact:
    """Represents a Brevo contact."""
    id: int = 0
    email: str = ""
    attributes: Dict[str, Any] = field(default_factory=dict)
    email_blacklisted: bool = False
    sms_blacklisted: bool = False
    list_ids: List[int] = field(default_factory=list)
    list_unsubscribed: List[int] = field(default_factory=list)
    created_at: str = ""
    modified_at: str = ""
    statistics: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoList:
    """Represents a Brevo contacts list."""
    id: int = 0
    name: str = ""
    total_blacklisted: int = 0
    total_subscribers: int = 0
    folder_id: int = 0
    created_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoFolder:
    """Represents a Brevo folder."""
    id: int = 0
    name: str = ""
    total_blacklisted: int = 0
    total_subscribers: int = 0
    unique_subscribers: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoEmailCampaign:
    """Represents an email campaign."""
    id: int = 0
    name: str = ""
    subject: str = ""
    status: str = "draft"
    sender: Dict[str, Any] = field(default_factory=dict)
    html_content: str = ""
    text_content: str = ""
    reply_to: str = ""
    to_field: str = ""
    recipients: Dict[str, Any] = field(default_factory=dict)
    scheduled_at: str = ""
    sent_at: str = ""
    stats: Dict[str, Any] = field(default_factory=dict)
    template_id: int = 0
    tag: str = ""
    created_at: str = ""
    modified_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoTemplate:
    """Represents an email template."""
    id: int = 0
    name: str = ""
    subject: str = ""
    html_content: str = ""
    text_content: str = ""
    sender: Dict[str, Any] = field(default_factory=dict)
    reply_to: str = ""
    to_field: str = ""
    status: bool = True
    created_at: str = ""
    modified_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoSmsMessage:
    """Represents an SMS message to send."""
    sender: str
    recipient: str
    content: str
    type: str = "transactional"
    tag: str = ""
    web_url: str = ""
    scheduled_at: str = ""

    def __post_init__(self):
        # sms-check：直构同判定，容器/repr 不骑行。
        self.sender = sms_sender_or_raise(self.sender)
        self.recipient = sms_recipient_or_raise(self.recipient)
        self.content = sms_content_or_raise(self.content)
        self.type = sms_type_or_raise(self.type)
        self.tag = sms_tag_or_raise(self.tag)
        self.web_url = sms_web_url_or_raise(self.web_url)
        self.scheduled_at = sms_scheduled_or_raise(self.scheduled_at)


@dataclass
class BrevoSmsResponse:
    """Represents an SMS send response."""
    reference: str = ""
    message_id: int = 0
    sms_count: int = 0
    used_credits: int = 0
    remaining_credits: float = 0.0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not isinstance(self.reference, str) \
                or len(self.reference) > 512:
            raise ValueError("invalid sms reference")
        self.message_id = sms_count_or_raise(
            self.message_id, "message_id")
        self.sms_count = sms_count_or_raise(self.sms_count, "sms_count")
        self.used_credits = sms_count_or_raise(
            self.used_credits, "used_credits")
        self.remaining_credits = sms_credits_or_raise(
            self.remaining_credits)
        if not isinstance(self.extra, dict):
            raise ValueError("invalid sms extra")
        self.extra = sms_extra_value(self.extra)


@dataclass
class BrevoWebhook:
    """Represents a Brevo webhook."""
    id: int = 0
    url: str = ""
    description: str = ""
    events: List[str] = field(default_factory=list)
    type: str = "transactional"
    domain: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrevoAccountStats:
    """Represents Brevo account statistics."""
    plan: Dict[str, Any] = field(default_factory=dict)
    relay: Dict[str, Any] = field(default_factory=dict)
    marketing: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


class BrevoAdapter(HmacHexWebhookMixin, BaseIntegrationAdapter):
    """
    Brevo (Sendinblue) integration adapter for Jarvis AI OS.

    Supports:
    - Send transactional email
    - Email campaigns management
    - Contacts management (CRUD)
    - Lists and folders
    - SMS sending
    - Templates
    - Webhooks
    - Statistics
    """

    _repr_extras = (('account', '_account_email'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.API_KEY
        if not config.base_url:
            config.base_url = "https://api.brevo.com/v3"
        super().__init__(config)
        self._account_first_name: Optional[str] = None
        self._account_last_name: Optional[str] = None
        self._account_email: Optional[str] = None
        self._cached_contacts: Dict[str, BrevoContact] = BoundedTtlDict()
        self._cached_lists: Dict[int, BrevoList] = BoundedTtlDict()
        self._webhooks: List[BrevoWebhook] = []

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Brevo API...")

        try:
            result = self._api_call("account")
            if not isinstance(result, dict):
                raise ValueError("invalid mail account response")
            email = mail_email_value(result.get("email"))
            if not email:
                raise ValueError("invalid mail account identity")
            self._account_first_name = mail_text_value(
                result.get("firstName"), 255)
            self._account_last_name = mail_text_value(
                result.get("lastName"), 255)
            self._account_email = email
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Brevo as %s %s (%s)",
                self._account_first_name,
                self._account_last_name,
                self._account_email,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Brevo'
    _disconnect_resets = {"_account_first_name": None, "_account_last_name": None, "_account_email": None, "_cached_contacts": BoundedTtlDict, "_cached_lists": BoundedTtlDict, "_webhooks": list, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "account_email": self._account_email,
            "account_name": f"{self._account_first_name or ''} {self._account_last_name or ''}".strip(),
            "cached_contacts": len(self._cached_contacts),
            "cached_lists": len(self._cached_lists),
            "webhooks": len(self._webhooks),
        })

    _probe_args = ('account',)
    _probe_key = 'email'

    # ------------------------------------------------------------------
    # Transactional email
    # ------------------------------------------------------------------

    def send_email(self, request: BrevoSendEmailRequest) -> BrevoEmailResponse:
        # mail-check-b：写面全判定，extra 保留键拒绝零调用。
        if not isinstance(request, BrevoSendEmailRequest):
            raise ValueError("invalid mail send request")
        request.__post_init__()
        payload: Dict[str, Any] = {
            "to": mail_recipients_or_raise(
                request.to, "to", required=True),
            "sender": mail_recipient_or_raise(request.sender),
        }

        if request.subject:
            payload["subject"] = request.subject
        if request.html_content:
            payload["htmlContent"] = request.html_content
        if request.text_content:
            payload["textContent"] = request.text_content
        if request.cc:
            payload["cc"] = mail_recipients_or_raise(request.cc, "cc")
        if request.bcc:
            payload["bcc"] = mail_recipients_or_raise(
                request.bcc, "bcc")
        if request.reply_to:
            payload["replyTo"] = mail_recipient_or_raise(
                request.reply_to)
        if request.attachment:
            payload["attachment"] = request.attachment
        if request.headers:
            payload["headers"] = request.headers
        if request.params:
            payload["params"] = request.params
        if request.template_id > 0:
            payload["templateId"] = request.template_id
        if request.tags:
            payload["tags"] = request.tags
        if request.scheduled_at:
            payload["scheduledAt"] = request.scheduled_at
        payload.update(request.extra)

        result = self._api_call(
            "smtp/email", data=payload, http_method="POST"
        )
        if not isinstance(result, dict):
            raise ValueError("invalid mail send response")
        return BrevoEmailResponse(
            message_id=mail_text_value(result.get("messageId"), 512),
            message_ids=mail_str_list_value(result.get("messageIds")),
            extra=mail_dict_value(result),
        )

    def send_email_simple(self, to: str, sender_email: str,
                          subject: str, html_content: str = "",
                          text_content: str = "",
                          sender_name: str = "") -> BrevoEmailResponse:
        request = BrevoSendEmailRequest(
            to=[BrevoEmailRecipient(email=to)],
            sender=BrevoSender(email=sender_email, name=sender_name),
            subject=subject,
            html_content=html_content,
            text_content=text_content,
        )
        return self.send_email(request)

    def get_email_status(self, message_id: str) -> Dict[str, Any]:
        mid = mail_text_or_raise(message_id, "message_id", 512)
        result = self._api_call(f"smtp/emailStatus/{quote_segment(mid)}")
        return mail_dict_value(result)

    def get_transactional_email_events(self,
                                       limit: int = 50,
                                       offset: int = 0,
                                       email: str = "",
                                       message_id: str = "",
                                       event: Optional[BrevoEmailEventType] = None,
                                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset)}
        if email:
            params["email"] = mail_email_or_raise(email)
        if message_id:
            params["messageId"] = mail_text_or_raise(
                message_id, "message_id", 512)
        if event:
            if not isinstance(event, BrevoEmailEventType):
                raise ValueError("invalid mail event")
            params["event"] = event.value
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("smtp/emailEvent", params=params)
        return mail_dict_value(result)

    def get_account_stats(self) -> BrevoAccountStats:
        result = self._api_call("account")
        if not isinstance(result, dict):
            raise ValueError("invalid mail account response")
        plan = result.get("plan")
        if isinstance(plan, dict):
            plan = mail_dict_value(plan)
        elif isinstance(plan, list):
            plan = mail_dict_value({"plan": plan}).get("plan", [])
        else:
            plan = []
        return BrevoAccountStats(
            plan=plan,
            relay=mail_dict_value(result.get("relay")),
            marketing=mail_dict_value(result.get("marketing")),
            extra=mail_dict_value(result),
        )

    # ------------------------------------------------------------------
    # Contacts
    # ------------------------------------------------------------------

    def create_contact(self, email: str,
                       attributes: Optional[Dict[str, Any]] = None,
                       list_ids: Optional[List[int]] = None,
                       update_enabled: bool = False,
                       **kwargs: Any) -> BrevoContact:
        payload: Dict[str, Any] = {
            "email": mail_email_or_raise(email)}
        if attributes:
            if not isinstance(attributes, dict):
                raise ValueError("invalid mail attributes")
            payload["attributes"] = mail_json_or_raise(
                attributes, "attributes")
        if list_ids:
            payload["listIds"] = mail_id_list_or_raise(list_ids)
        if mail_flag_or_raise(update_enabled, "update_enabled"):
            payload["updateEnabled"] = True
        payload.update(mail_extra_or_raise(kwargs))

        result = self._api_call(
            "contacts", data=payload, http_method="POST"
        )
        contact = self._parse_contact(result)
        if contact.email:
            self._cached_contacts[contact.email] = contact
        return contact

    def get_contact(self, identifier: str) -> BrevoContact:
        identifier = mail_text_or_raise(identifier, "identifier", 512)
        if identifier in self._cached_contacts:
            return self._cached_contacts[identifier]

        result = self._api_call(f"contacts/{quote_segment(identifier)}")
        contact = self._parse_contact(result)
        if contact.email:
            self._cached_contacts[contact.email] = contact
        return contact

    def update_contact(self, identifier: str,
                       attributes: Optional[Dict[str, Any]] = None,
                       email_blacklisted: Optional[bool] = None,
                       sms_blacklisted: Optional[bool] = None,
                       list_ids: Optional[List[int]] = None,
                       unlink_list_ids: Optional[List[int]] = None,
                       **kwargs: Any) -> bool:
        identifier = mail_text_or_raise(identifier, "identifier", 512)
        payload: Dict[str, Any] = {}
        if attributes:
            if not isinstance(attributes, dict):
                raise ValueError("invalid mail attributes")
            payload["attributes"] = mail_json_or_raise(
                attributes, "attributes")
        if email_blacklisted is not None:
            payload["emailBlacklisted"] = mail_flag_or_raise(
                email_blacklisted, "email_blacklisted")
        if sms_blacklisted is not None:
            payload["smsBlacklisted"] = mail_flag_or_raise(
                sms_blacklisted, "sms_blacklisted")
        if list_ids:
            payload["listIds"] = mail_id_list_or_raise(list_ids)
        if unlink_list_ids:
            payload["unlinkListIds"] = mail_id_list_or_raise(
                unlink_list_ids, "unlink_list_ids")
        payload.update(mail_extra_or_raise(kwargs))
        if not payload:
            raise ValueError("invalid mail empty update")

        self._api_call(
            f"contacts/{quote_segment(identifier)}", data=payload, http_method="PUT"
        )
        if identifier in self._cached_contacts:
            del self._cached_contacts[identifier]
        return True

    def delete_contact(self, identifier: str) -> bool:
        identifier = mail_text_or_raise(identifier, "identifier", 512)
        self._api_call(f"contacts/{quote_segment(identifier)}", http_method="DELETE")
        if identifier in self._cached_contacts:
            del self._cached_contacts[identifier]
        return True

    def list_contacts(self, limit: int = 50,
                      offset: int = 0,
                      sort: str = "desc",
                      **kwargs: Any) -> Dict[str, Any]:
        if sort not in ("asc", "desc"):
            raise ValueError("invalid mail sort")
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset), "sort": sort}
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("contacts", params=params)
        contacts = [self._parse_contact(c)
                    for c in mail_rows(result, "contacts")]
        for c in contacts:
            if c.email:
                self._cached_contacts[c.email] = c

        return {
            "contacts": contacts,
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    def import_contacts(self, list_ids: List[int],
                        file_body: str = "",
                        file_url: str = "",
                        **kwargs: Any) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "listIds": mail_id_list_or_raise(list_ids)}
        if not payload["listIds"]:
            raise ValueError("invalid mail list_ids")
        if file_body:
            payload["fileBody"] = mail_body_or_raise(
                file_body, "file_body")
        if file_url:
            payload["fileUrl"] = mail_url_or_raise(file_url)
        if bool(file_body) == bool(file_url):
            raise ValueError("invalid mail import file source")
        payload.update(mail_extra_or_raise(kwargs))

        result = self._api_call(
            "contacts/import", data=payload, http_method="POST"
        )
        return mail_dict_value(result)

    def _parse_contact(self, data: Dict[str, Any]) -> BrevoContact:
        if not isinstance(data, dict):
            data = {}
        return BrevoContact(
            id=mail_int_value(data.get("id")),
            email=mail_email_value(data.get("email")),
            attributes=mail_dict_value(data.get("attributes")),
            email_blacklisted=mail_flag_value(
                data.get("emailBlacklisted")),
            sms_blacklisted=mail_flag_value(
                data.get("smsBlacklisted")),
            list_ids=mail_id_list_value(data.get("listIds")),
            list_unsubscribed=mail_id_list_value(
                data.get("listUnsubscribed")),
            created_at=mail_text_value(data.get("createdAt"), 128),
            modified_at=mail_text_value(data.get("modifiedAt"), 128),
            statistics=mail_dict_value(data.get("statistics")),
            extra=mail_dict_value(data),
        )

    # ------------------------------------------------------------------
    # Lists and folders
    # ------------------------------------------------------------------

    def create_list(self, name: str,
                    folder_id: int = 0) -> BrevoList:
        name = mail_text_or_raise(name, "name", 255)
        if isinstance(folder_id, bool) \
                or not isinstance(folder_id, int) or folder_id < 0:
            raise ValueError("invalid mail folder_id")
        payload: Dict[str, Any] = {"name": name}
        if folder_id:
            payload["folderId"] = folder_id

        result = self._api_call(
            "contacts/lists", data=payload, http_method="POST"
        )
        if not isinstance(result, dict):
            raise ValueError("invalid mail list response")
        lst = BrevoList(
            id=mail_int_value(result.get("id")),
            name=name,
            folder_id=folder_id,
            extra=mail_dict_value(result),
        )
        if lst.id:
            self._cached_lists[lst.id] = lst
        return lst

    def get_list(self, list_id: int) -> BrevoList:
        list_id = mail_id_or_raise(list_id, "list_id")
        if list_id in self._cached_lists:
            return self._cached_lists[list_id]

        result = self._api_call(f"contacts/lists/{quote_segment(list_id)}")
        if not isinstance(result, dict):
            raise ValueError("invalid mail list response")
        lst = BrevoList(
            id=mail_int_value(result.get("id")) or list_id,
            name=mail_text_value(result.get("name"), 255),
            total_blacklisted=mail_int_value(
                result.get("totalBlacklisted")),
            total_subscribers=mail_int_value(
                result.get("totalSubscribers")),
            folder_id=mail_int_value(result.get("folderId")),
            created_at=mail_text_value(result.get("createdAt"), 128),
            extra=mail_dict_value(result),
        )
        self._cached_lists[list_id] = lst
        return lst

    def update_list(self, list_id: int,
                    name: Optional[str] = None,
                    folder_id: Optional[int] = None) -> bool:
        list_id = mail_id_or_raise(list_id, "list_id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = mail_text_or_raise(name, "name", 255)
        if folder_id is not None:
            payload["folderId"] = mail_id_or_raise(
                folder_id, "folder_id")
        if not payload:
            raise ValueError("invalid mail empty update")

        self._api_call(
            f"contacts/lists/{quote_segment(list_id)}", data=payload, http_method="PUT"
        )
        if list_id in self._cached_lists:
            del self._cached_lists[list_id]
        return True

    def delete_list(self, list_id: int) -> bool:
        list_id = mail_id_or_raise(list_id, "list_id")
        self._api_call(f"contacts/lists/{quote_segment(list_id)}", http_method="DELETE")
        if list_id in self._cached_lists:
            del self._cached_lists[list_id]
        return True

    def list_lists(self, limit: int = 50,
                   offset: int = 0,
                   sort: str = "desc",
                   **kwargs: Any) -> Dict[str, Any]:
        if sort not in ("asc", "desc"):
            raise ValueError("invalid mail sort")
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset), "sort": sort}
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("contacts/lists", params=params)
        lists = [
            BrevoList(
                id=mail_int_value(item.get("id")),
                name=mail_text_value(item.get("name"), 255),
                total_blacklisted=mail_int_value(
                    item.get("totalBlacklisted")),
                total_subscribers=mail_int_value(
                    item.get("totalSubscribers")),
                folder_id=mail_int_value(item.get("folderId")),
                created_at=mail_text_value(
                    item.get("createdAt"), 128),
                extra=mail_dict_value(item),
            )
            for item in mail_rows(result, "lists")
        ]
        for lst in lists:
            if lst.id:
                self._cached_lists[lst.id] = lst

        return {
            "lists": lists,
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    def list_contacts_in_list(self, list_id: int,
                              limit: int = 50,
                              offset: int = 0,
                              **kwargs: Any) -> Dict[str, Any]:
        list_id = mail_id_or_raise(list_id, "list_id")
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset)}
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call(
            f"contacts/lists/{quote_segment(list_id)}/contacts", params=params
        )
        contacts = [self._parse_contact(c)
                    for c in mail_rows(result, "contacts")]
        return {
            "contacts": contacts,
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    def _list_contact_action(self, action: str, list_id: int,
                             emails: List[str]) -> bool:
        """add/remove_contact_from_list 唯一判定（backend-five23）。"""
        list_id = mail_id_or_raise(list_id, "list_id")
        if action not in ("add", "remove"):
            raise ValueError("invalid mail list action")
        if not isinstance(emails, (list, tuple)) or not emails \
                or len(emails) > 500:
            raise ValueError("invalid mail emails")
        judged = [mail_email_or_raise(e) for e in emails]
        self._api_call(
            f"contacts/lists/{quote_segment(list_id)}/contacts/{quote_segment(action)}",
            data={"emails": judged},
            http_method="POST",
        )
        return True

    def add_contact_to_list(self, list_id: int,
                            emails: List[str]) -> bool:
        return self._list_contact_action("add", list_id, emails)

    def remove_contact_from_list(self, list_id: int,
                                 emails: List[str]) -> bool:
        return self._list_contact_action("remove", list_id, emails)

    def create_folder(self, name: str) -> BrevoFolder:
        name = mail_text_or_raise(name, "name", 255)
        result = self._api_call(
            "contacts/folders", data={"name": name}, http_method="POST"
        )
        if not isinstance(result, dict):
            raise ValueError("invalid mail folder response")
        return BrevoFolder(
            id=mail_int_value(result.get("id")),
            name=name,
            extra=mail_dict_value(result),
        )

    def list_folders(self, limit: int = 50,
                     offset: int = 0,
                     **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset)}
        params.update(mail_extra_or_raise(kwargs))
        result = self._api_call("contacts/folders", params=params)
        return {
            "folders": [
                BrevoFolder(
                    id=mail_int_value(f.get("id")),
                    name=mail_text_value(f.get("name"), 255),
                    total_blacklisted=mail_int_value(
                        f.get("totalBlacklisted")),
                    total_subscribers=mail_int_value(
                        f.get("totalSubscribers")),
                    unique_subscribers=mail_int_value(
                        f.get("uniqueSubscribers")),
                    extra=mail_dict_value(f),
                )
                for f in mail_rows(result, "folders")
            ],
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    # ------------------------------------------------------------------
    # SMS
    # ------------------------------------------------------------------

    def send_sms(self, message: BrevoSmsMessage) -> BrevoSmsResponse:
        if not isinstance(message, BrevoSmsMessage):
            raise ValueError("invalid mail sms message")
        # sms-check：发送面再判定（构造后改字段同拦）。
        payload: Dict[str, Any] = {
            "sender": sms_sender_or_raise(message.sender),
            "recipient": sms_recipient_or_raise(message.recipient),
            "content": sms_content_or_raise(message.content),
            "type": sms_type_or_raise(message.type),
        }
        tag = sms_tag_or_raise(message.tag)
        if tag:
            payload["tag"] = tag
        web_url = sms_web_url_or_raise(message.web_url)
        if web_url:
            payload["webUrl"] = web_url
        scheduled = sms_scheduled_or_raise(message.scheduled_at)
        if scheduled:
            payload["scheduledAt"] = scheduled

        result = self._api_call(
            "transactionalSMS/sms", data=payload, http_method="POST"
        )
        return BrevoSmsResponse(**sms_response_fields(result))

    def send_sms_simple(self, sender: str, recipient: str,
                        content: str, tag: str = "") -> BrevoSmsResponse:
        message = BrevoSmsMessage(
            sender=sender,
            recipient=recipient,
            content=content,
            tag=tag,
        )
        return self.send_sms(message)

    def get_sms_events(self, limit: int = 50,
                       offset: int = 0,
                       phone_number: str = "",
                       event: Optional[BrevoSmsEventType] = None,
                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset)}
        if phone_number:
            params["phoneNumber"] = sms_recipient_or_raise(
                phone_number)
        if event:
            if not isinstance(event, BrevoSmsEventType):
                raise ValueError("invalid mail sms event")
            params["event"] = event.value
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("transactionalSMS/history", params=params)
        return sms_events_value(result)

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def get_template(self, template_id: int) -> BrevoTemplate:
        template_id = mail_id_or_raise(template_id, "template_id")
        result = self._api_call(f"smtp/templates/{quote_segment(template_id)}")
        if not isinstance(result, dict):
            raise ValueError("invalid mail template response")
        return BrevoTemplate(
            id=mail_int_value(result.get("id")) or template_id,
            name=mail_text_value(result.get("name"), 255),
            subject=mail_text_value(result.get("subject"), 998),
            html_content=mail_text_value(
                result.get("htmlContent"), 200000),
            text_content=mail_text_value(
                result.get("textContent"), 200000),
            sender=mail_dict_value(result.get("sender")),
            reply_to=mail_text_value(result.get("replyTo"), 320),
            to_field=mail_text_value(result.get("toField"), 255),
            status=mail_flag_value(result.get("isActive")),
            created_at=mail_text_value(result.get("createdAt"), 128),
            modified_at=mail_text_value(result.get("modifiedAt"), 128),
            extra=mail_dict_value(result),
        )

    def list_templates(self, limit: int = 50,
                       offset: int = 0,
                       status: bool = True,
                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset),
            "status": "true" if mail_flag_or_raise(
                status, "status") else "false",
        }
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("smtp/templates", params=params)
        return {
            "templates": [
                BrevoTemplate(
                    id=mail_int_value(t.get("id")),
                    name=mail_text_value(t.get("name"), 255),
                    subject=mail_text_value(t.get("subject"), 998),
                    sender=mail_dict_value(t.get("sender")),
                    status=mail_flag_value(t.get("isActive")),
                    created_at=mail_text_value(
                        t.get("createdAt"), 128),
                    extra=mail_dict_value(t),
                )
                for t in mail_rows(result, "templates")
            ],
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    # ------------------------------------------------------------------
    # Email campaigns
    # ------------------------------------------------------------------

    def create_email_campaign(self, name: str,
                              subject: str,
                              sender_name: str,
                              sender_email: str,
                              html_content: str = "",
                              text_content: str = "",
                              list_ids: Optional[List[int]] = None,
                              **kwargs: Any) -> BrevoEmailCampaign:
        name = mail_text_or_raise(name, "name", 255)
        subject = mail_subject_or_raise(subject, required=True)
        payload: Dict[str, Any] = {
            "name": name,
            "subject": subject,
            "sender": {"name": mail_name_or_raise(sender_name),
                       "email": mail_email_or_raise(sender_email)},
            "htmlContent": mail_body_or_raise(
                html_content, "html_content"),
        }
        if text_content:
            payload["textContent"] = mail_body_or_raise(
                text_content, "text_content")
        if not payload["htmlContent"] and not payload.get("textContent"):
            raise ValueError("invalid mail campaign content")
        if list_ids:
            payload["recipients"] = {
                "listIds": mail_id_list_or_raise(list_ids)}
        payload.update(mail_extra_or_raise(kwargs))

        result = self._api_call(
            "emailCampaigns", data=payload, http_method="POST"
        )
        if not isinstance(result, dict):
            raise ValueError("invalid mail campaign response")
        return BrevoEmailCampaign(
            id=mail_int_value(result.get("id")),
            name=name,
            subject=subject,
            html_content=payload["htmlContent"],
            extra=mail_dict_value(result),
        )

    def get_email_campaign(self, campaign_id: int) -> BrevoEmailCampaign:
        campaign_id = mail_id_or_raise(campaign_id, "campaign_id")
        result = self._api_call(f"emailCampaigns/{quote_segment(campaign_id)}")
        if not isinstance(result, dict):
            raise ValueError("invalid mail campaign response")
        return BrevoEmailCampaign(
            id=mail_int_value(result.get("id")) or campaign_id,
            name=mail_text_value(result.get("name"), 255),
            subject=mail_text_value(result.get("subject"), 998),
            status=mail_text_value(result.get("status"), 64),
            sender=mail_dict_value(result.get("sender")),
            html_content=mail_text_value(
                result.get("htmlContent"), 200000),
            text_content=mail_text_value(
                result.get("textContent"), 200000),
            reply_to=mail_text_value(result.get("replyTo"), 320),
            recipients=mail_dict_value(result.get("recipients")),
            scheduled_at=mail_text_value(
                result.get("scheduledAt"), 128),
            sent_at=mail_text_value(result.get("sentAt"), 128),
            stats=mail_dict_value(result.get("statistics")),
            created_at=mail_text_value(result.get("createdAt"), 128),
            modified_at=mail_text_value(result.get("modifiedAt"), 128),
            extra=mail_dict_value(result),
        )

    def send_email_campaign_now(self, campaign_id: int) -> bool:
        campaign_id = mail_id_or_raise(campaign_id, "campaign_id")
        self._api_call(
            f"emailCampaigns/{quote_segment(campaign_id)}/sendNow", http_method="POST"
        )
        return True

    def list_email_campaigns(self, limit: int = 50,
                             offset: int = 0,
                             status: str = "",
                             **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": mail_limit_or_raise(limit),
            "offset": mail_offset_or_raise(offset)}
        if status:
            params["status"] = mail_text_or_raise(status, "status", 64)
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("emailCampaigns", params=params)
        return {
            "campaigns": [
                BrevoEmailCampaign(
                    id=mail_int_value(c.get("id")),
                    name=mail_text_value(c.get("name"), 255),
                    subject=mail_text_value(c.get("subject"), 998),
                    status=mail_text_value(c.get("status"), 64),
                    sender=mail_dict_value(c.get("sender")),
                    recipients=mail_dict_value(c.get("recipients")),
                    scheduled_at=mail_text_value(
                        c.get("scheduledAt"), 128),
                    sent_at=mail_text_value(c.get("sentAt"), 128),
                    stats=mail_dict_value(c.get("statistics")),
                    created_at=mail_text_value(c.get("createdAt"), 128),
                    modified_at=mail_text_value(
                        c.get("modifiedAt"), 128),
                    extra=mail_dict_value(c),
                )
                for c in mail_rows(result, "campaigns")
            ],
            "count": mail_int_value(
                result.get("count") if isinstance(result, dict)
                else None),
        }

    # ------------------------------------------------------------------
    # Webhooks
    # ------------------------------------------------------------------

    def create_webhook(self, url: str,
                       events: List[str],
                       description: str = "",
                       webhook_type: str = "transactional",
                       **kwargs: Any) -> BrevoWebhook:
        if webhook_type not in ("transactional", "marketing"):
            raise ValueError("invalid mail webhook type")
        allowed = {e.value for e in BrevoEmailEventType} | {
            e.value for e in BrevoSmsEventType}
        payload: Dict[str, Any] = {
            "url": mail_url_or_raise(url),
            "events": mail_str_list_or_raise(
                events, "events", allowed),
            "description": mail_optional_text_or_raise(
                description, "description", 512),
            "type": webhook_type,
        }
        if not payload["events"]:
            raise ValueError("invalid mail events")
        payload.update(mail_extra_or_raise(kwargs))

        result = self._api_call(
            "webhooks", data=payload, http_method="POST"
        )
        if not isinstance(result, dict):
            raise ValueError("invalid mail webhook response")
        webhook = BrevoWebhook(
            id=mail_int_value(result.get("id")),
            url=payload["url"],
            description=payload["description"],
            events=payload["events"],
            type=webhook_type,
            extra=mail_dict_value(result),
        )
        self._webhooks.append(webhook)
        return webhook

    def list_webhooks(self, webhook_type: str = "transactional"
                      ) -> List[BrevoWebhook]:
        if webhook_type not in ("transactional", "marketing"):
            raise ValueError("invalid mail webhook type")
        params = {"type": webhook_type}
        result = self._api_call("webhooks", params=params)
        webhooks = []
        for w in mail_rows(result, "webhooks"):
            try:
                url = mail_url_or_raise(w.get("url"))
            except ValueError:
                url = ""
            webhooks.append(BrevoWebhook(
                id=mail_int_value(w.get("id")),
                url=url,
                description=mail_text_value(w.get("description"), 512),
                events=mail_str_list_value(w.get("events")),
                type=mail_text_value(w.get("type"), 64),
                domain=mail_text_value(w.get("domain"), 253),
                extra=mail_dict_value(w),
            ))
        return webhooks

    def delete_webhook(self, webhook_id: int) -> bool:
        webhook_id = mail_id_or_raise(webhook_id, "webhook_id")
        self._api_call(f"webhooks/{quote_segment(webhook_id)}", http_method="DELETE")
        self._webhooks = [w for w in self._webhooks if w.id != webhook_id]
        return True

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_aggregated_report(self, start_date: str,
                              end_date: str,
                              tag: str = "",
                              **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "startDate": mail_date_or_raise(start_date, "start_date"),
            "endDate": mail_date_or_raise(end_date, "end_date"),
        }
        if params["startDate"] > params["endDate"]:
            raise ValueError("invalid mail report date range")
        if tag:
            params["tag"] = mail_text_or_raise(tag, "tag", 128)
        params.update(mail_extra_or_raise(kwargs))

        result = self._api_call("smtp/statistics/aggregatedReport", params=params)
        return mail_dict_value(result)

    def get_list_stats(self, list_id: int) -> Dict[str, Any]:
        list_id = mail_id_or_raise(list_id, "list_id")
        result = self._api_call(f"contacts/lists/{quote_segment(list_id)}/stats")
        return mail_dict_value(result)

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"

        headers = {
            "api-key": self.config.api_key or self.config.access_token or "",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        body = json.dumps(data) if data else None
        self._log_request(http_method, url, headers, body)

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body else None,
                headers=headers,
                method=http_method,
            )

            with credential_safe_urlopen(
                req, timeout=self.config.timeout
            ) as response:
                response_body = response.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body
                )
                if response_body:
                    parsed = json.loads(response_body)
                    if not isinstance(parsed, dict):
                        raise self._handle_error(
                            "Brevo response is not an object")
                    return parsed
                return {}

        except urllib.error.HTTPError as e:
            response_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Brevo",
                    retry_after=60,
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid Brevo API key",
                    status_code=e.code,
                    response_body=response_body,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request error: {e}")
