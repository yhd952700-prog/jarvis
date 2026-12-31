"""
PagerDuty Integration Adapter for Jarvis AI OS.

Provides integration with PagerDuty incident management for incidents,
services, escalation policies, schedules, on-call, users and teams,
webhooks, and incident notes.

判定归唯一权威 src/common/pagerduty_value.py（pagerduty-check
20261228）：官方 https 主机锁定、空应答不假连接、写面垃圾
零调用拒绝、读面垃圾清洗不崩整表、传输严格 JSON 有界读。
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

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
)
from src.common.path_quote import quote_segment
from src.common.pagerduty_value import (
    crm_date_or_raise, crm_limit_or_raise, crm_offset_or_raise,
    crm_retry_after, pagerduty_assignments_or_raise,
    pagerduty_base_url_or_raise, pagerduty_bool_value,
    pagerduty_choice_or_raise, pagerduty_choice_value,
    pagerduty_count_value, pagerduty_dict_or_raise,
    pagerduty_dict_value, pagerduty_email_or_raise,
    pagerduty_events_or_raise,
    pagerduty_extra_clean, pagerduty_id_list_or_raise,
    pagerduty_id_or_raise, pagerduty_id_value,
    pagerduty_kwargs_or_raise, pagerduty_list_or_raise,
    pagerduty_num_loops_or_raise, pagerduty_optional_id_or_raise,
    pagerduty_optional_text_or_raise, pagerduty_page_value,
    pagerduty_ref_list_or_raise, pagerduty_rows,
    pagerduty_strict_json, pagerduty_string_list_or_raise,
    pagerduty_text_or_raise, pagerduty_text_value,
    pagerduty_timezone_or_raise, pagerduty_token_value,
    pagerduty_url_or_raise, pagerduty_url_value,
)

_INCIDENT_STATUSES = frozenset(
    {"triggered", "acknowledged", "resolved"})
_URGENCIES = frozenset({"high", "low"})
_INCIDENT_TYPES = frozenset({"incident", "alert"})
_SERVICE_STATUSES = frozenset({
    "active", "warning", "critical", "maintenance", "disabled"})
_ALERT_CREATION = frozenset({
    "create_alerts_and_incidents", "create_incidents"})
_SORT_BY = frozenset({
    "created_at:ASC", "created_at:DESC", "resolved_at:ASC",
    "resolved_at:DESC", "urgency:ASC", "urgency:DESC",
    "incident_number:ASC", "incident_number:DESC"})
_FILTER_TYPES = frozenset({
    "account", "service_reference", "team_reference",
    "user_reference"})
_ROLES = frozenset({
    "admin", "user", "limited_user", "observer", "read_only_user",
    "restricted_access", "owner", "manager", "responder",
    "stakeholder"})
_TEAM_ROLES = frozenset({"manager", "responder", "observer"})
_MAX_BODY = 16 * 1024 * 1024


class PagerDutyIncidentStatus(str, Enum):
    """Incident status values."""
    TRIGGERED = "triggered"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class PagerDutyUrgency(str, Enum):
    """Incident urgency levels."""
    HIGH = "high"
    LOW = "low"


class PagerDutySeverity(str, Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class PagerDutyIncidentType(str, Enum):
    """Incident type values."""
    INCIDENT = "incident"
    ALERT = "alert"


class PagerDutyServiceStatus(str, Enum):
    """Service status values."""
    ACTIVE = "active"
    WARNING = "warning"
    CRITICAL = "critical"
    MAINTENANCE = "maintenance"
    DISABLED = "disabled"


@dataclass
class PagerDutyIncident:
    """Represents a PagerDuty incident."""
    id: str = ""
    type: PagerDutyIncidentType = PagerDutyIncidentType.INCIDENT
    summary: str = ""
    self_url: str = ""
    html_url: str = ""
    incident_number: int = 0
    title: str = ""
    description: str = ""
    status: PagerDutyIncidentStatus = PagerDutyIncidentStatus.TRIGGERED
    urgency: PagerDutyUrgency = PagerDutyUrgency.HIGH
    created_at: str = ""
    updated_at: str = ""
    resolved_at: str = ""
    first_trigger_log_entry: Dict[str, Any] = field(default_factory=dict)
    alert_counts: Dict[str, Any] = field(default_factory=dict)
    service: Dict[str, Any] = field(default_factory=dict)
    escalation_policy: Dict[str, Any] = field(default_factory=dict)
    assignments: List[Dict[str, Any]] = field(default_factory=list)
    acknowledged_via: str = ""
    last_status_change_at: str = ""
    last_status_change_by: Dict[str, Any] = field(default_factory=dict)
    priority: Dict[str, Any] = field(default_factory=dict)
    teams: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyService:
    """Represents a PagerDuty service."""
    id: str = ""
    name: str = ""
    description: str = ""
    status: PagerDutyServiceStatus = PagerDutyServiceStatus.ACTIVE
    created_at: str = ""
    updated_at: str = ""
    self_url: str = ""
    html_url: str = ""
    escalation_policy: Dict[str, Any] = field(default_factory=dict)
    teams: List[Dict[str, Any]] = field(default_factory=list)
    integrations: List[Dict[str, Any]] = field(default_factory=list)
    incident_urgency_rule: Dict[str, Any] = field(default_factory=dict)
    support_hours: Dict[str, Any] = field(default_factory=dict)
    scheduled_maintenances: List[Dict[str, Any]] = field(default_factory=list)
    alert_creation: str = "create_alerts_and_incidents"
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyEscalationPolicy:
    """Represents a PagerDuty escalation policy."""
    id: str = ""
    name: str = ""
    description: str = ""
    escalation_rules: List[Dict[str, Any]] = field(default_factory=list)
    services: List[Dict[str, Any]] = field(default_factory=list)
    teams: List[Dict[str, Any]] = field(default_factory=list)
    num_loops: int = 0
    on_call_handoff_notifications: str = ""
    self_url: str = ""
    html_url: str = ""
    summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutySchedule:
    """Represents a PagerDuty schedule."""
    id: str = ""
    name: str = ""
    description: str = ""
    time_zone: str = "UTC"
    schedule_layers: List[Dict[str, Any]] = field(default_factory=list)
    teams: List[Dict[str, Any]] = field(default_factory=list)
    escalation_policies: List[Dict[str, Any]] = field(default_factory=list)
    users: List[Dict[str, Any]] = field(default_factory=list)
    self_url: str = ""
    html_url: str = ""
    summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyOnCall:
    """Represents a PagerDuty on-call entry."""
    user: Dict[str, Any] = field(default_factory=dict)
    schedule: Dict[str, Any] = field(default_factory=dict)
    escalation_policy: Dict[str, Any] = field(default_factory=dict)
    escalation_level: int = 0
    start: str = ""
    end: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyUser:
    """Represents a PagerDuty user."""
    id: str = ""
    name: str = ""
    email: str = ""
    time_zone: str = "UTC"
    color: str = ""
    avatar_url: str = ""
    billed: bool = True
    role: str = "user"
    description: str = ""
    job_title: str = ""
    teams: List[Dict[str, Any]] = field(default_factory=list)
    contact_methods: List[Dict[str, Any]] = field(default_factory=list)
    notification_rules: List[Dict[str, Any]] = field(default_factory=list)
    self_url: str = ""
    html_url: str = ""
    summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyTeam:
    """Represents a PagerDuty team."""
    id: str = ""
    name: str = ""
    description: str = ""
    default_role: str = "manager"
    self_url: str = ""
    html_url: str = ""
    summary: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyNote:
    """Represents a PagerDuty incident note."""
    id: str = ""
    content: str = ""
    user: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    incident_id: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PagerDutyWebhook:
    """Represents a PagerDuty webhook subscription."""
    id: str = ""
    type: str = "webhook_subscription"
    active: bool = True
    delivery_method: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    events: List[str] = field(default_factory=list)
    filter: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


def _nested(data: dict, key: str) -> Dict[str, Any]:
    value = data.get(key)
    return pagerduty_extra_clean(value) \
        if type(value) is dict else {}


def _nested_rows(data: dict, key: str) -> List[Dict[str, Any]]:
    value = data.get(key)
    if type(value) is not list:
        return []
    return [pagerduty_extra_clean(row) for row in value[:200]
            if type(row) is dict]


def _timezone_value(value: Any) -> str:
    try:
        return pagerduty_timezone_or_raise(value)
    except ValueError:
        return "UTC"


def _params_kwargs(named: Any, kwargs: dict) -> Dict[str, Any]:
    """列表额外参数：标量 only，不得覆盖具名参数。"""
    extra = pagerduty_kwargs_or_raise(named, kwargs)
    out: Dict[str, Any] = {}
    for key, value in extra.items():
        if type(value) is bool:
            out[key] = "true" if value else "false"
        elif type(value) in (str, int):
            out[key] = value
        else:
            raise ValueError("invalid pagerduty params")
    return out


class PagerDutyAdapter(BaseIntegrationAdapter):
    """PagerDuty integration adapter for Jarvis AI OS."""

    _repr_extras = (('user', '_user_name'),)

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.API_KEY
        config.base_url = pagerduty_base_url_or_raise(config.base_url)
        super().__init__(config)
        self._user_id: Optional[str] = None
        self._user_name: Optional[str] = None
        self._user_email: Optional[str] = None
        self._cached_incidents: Dict[str, PagerDutyIncident] = BoundedTtlDict()
        self._cached_services: Dict[str, PagerDutyService] = BoundedTtlDict()
        self._webhook_secret: str = pagerduty_token_value(
            config.webhook_secret)

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to PagerDuty API...")
        try:
            result = self._api_call("users/me")
            user = pagerduty_dict_value(result, "user")
            user_id = pagerduty_id_value(user.get("id"))
            name = pagerduty_text_value(user.get("name"), 255)
            if not user_id or not name:
                # 空/垃圾应答此前照读 CONNECTED 假连接。
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "PagerDuty connect: empty user identity")
            self._user_id = user_id
            self._user_name = name
            email = pagerduty_text_value(user.get("email"), 254)
            try:
                self._user_email = pagerduty_email_or_raise(email) \
                    if email else ""
            except ValueError:
                self._user_email = ""
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info("Connected to PagerDuty as %s", name)
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(
                f"Connection error: {type(e).__name__}")

    _disconnect_label = 'PagerDuty'
    _disconnect_resets = {"_user_id": None, "_user_name": None, "_user_email": None, "_cached_incidents": BoundedTtlDict, "_cached_services": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "user_name": self._user_name,
            "user_id": self._user_id,
            "user_email": self._user_email,
            "cached_incidents": len(self._cached_incidents),
            "cached_services": len(self._cached_services),
        })

    _probe_args = ('users/me',)
    _probe_key = 'user'

    # Incidents ------------------------------------------------------

    def trigger_incident(self, title: str,
                         service_id: str,
                         urgency: Any = PagerDutyUrgency.HIGH,
                         body: Dict[str, Any] = None,
                         incident_key: str = "",
                         priority_id: str = "",
                         escalation_policy_id: str = "",
                         assignments: Optional[List[Dict[str, Any]]] = None,
                         **kwargs: Any) -> PagerDutyIncident:
        incident_data: Dict[str, Any] = {
            "type": "incident",
            "title": pagerduty_text_or_raise(title, "title", 1024),
            "service": {
                "id": pagerduty_id_or_raise(service_id, "service_id"),
                "type": "service_reference",
            },
            "urgency": pagerduty_choice_or_raise(
                urgency, _URGENCIES, "urgency"),
        }
        judged_body = pagerduty_dict_or_raise(body, "body")
        if judged_body:
            incident_data["body"] = judged_body
        key = pagerduty_optional_text_or_raise(
            incident_key, "incident_key", 255, multiline=False)
        if key:
            incident_data["incident_key"] = key
        priority = pagerduty_optional_id_or_raise(
            priority_id, "priority_id")
        if priority:
            incident_data["priority"] = {
                "id": priority, "type": "priority_reference"}
        policy = pagerduty_optional_id_or_raise(
            escalation_policy_id, "escalation_policy_id")
        if policy:
            incident_data["escalation_policy"] = {
                "id": policy,
                "type": "escalation_policy_reference"}
        judged_assignments = pagerduty_assignments_or_raise(
            assignments)
        if judged_assignments:
            incident_data["assignments"] = judged_assignments
        incident_data.update(pagerduty_kwargs_or_raise(
            {"title", "service", "urgency", "body", "incident_key",
             "priority", "escalation_policy", "assignments"}, kwargs))
        result = self._api_call(
            "incidents", data={"incident": incident_data},
            http_method="POST")
        incident = self._parse_incident(
            pagerduty_dict_value(result, "incident"))
        if incident.id:
            self._cached_incidents[incident.id] = incident
        return incident

    def _update_incident_status(self, incident_id: str,
                                from_email: str, status: str,
                                resolution: str) -> PagerDutyIncident:
        ident = pagerduty_id_or_raise(incident_id, "incident_id")
        payload: Dict[str, Any] = {"incident": {
            "type": "incident_reference", "status": status}}
        judged = pagerduty_optional_text_or_raise(
            resolution, "resolution", 10000)
        if judged:
            payload["incident"]["resolution"] = judged
        result = self._api_call(
            f"incidents/{quote_segment(ident)}", data=payload, http_method="PUT",
            from_email=pagerduty_email_or_raise(from_email))
        incident = self._parse_incident(
            pagerduty_dict_value(result, "incident"))
        if incident.id:
            self._cached_incidents[incident.id] = incident
        return incident

    def acknowledge_incident(self, incident_id: str,
                             from_email: str,
                             resolution: str = "") -> PagerDutyIncident:
        return self._update_incident_status(
            incident_id, from_email, "acknowledged", resolution)

    def resolve_incident(self, incident_id: str,
                         from_email: str,
                         resolution: str = "Resolved") -> PagerDutyIncident:
        return self._update_incident_status(
            incident_id, from_email, "resolved", resolution)

    def get_incident(self, incident_id: str,
                     include: List[str] = None) -> PagerDutyIncident:
        ident = pagerduty_id_or_raise(incident_id, "incident_id")
        if ident in self._cached_incidents:
            return self._cached_incidents[ident]
        params: Dict[str, Any] = {}
        judged_include = pagerduty_string_list_or_raise(
            include, "include") if include is not None else []
        if judged_include:
            params["include[]"] = judged_include
        result = self._api_call(f"incidents/{quote_segment(ident)}", params=params)
        incident = self._parse_incident(
            pagerduty_dict_value(result, "incident"))
        if incident.id:
            self._cached_incidents[incident.id] = incident
        return incident

    def list_incidents(self, statuses: Optional[List[str]] = None,
                       urgencies: Optional[List[str]] = None,
                       service_ids: Optional[List[str]] = None,
                       team_ids: Optional[List[str]] = None,
                       since: str = "",
                       until: str = "",
                       limit: int = 25,
                       offset: int = 0,
                       sort_by: str = "created_at:DESC",
                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset),
            "sort_by": pagerduty_choice_or_raise(
                sort_by, _SORT_BY, "sort_by"),
        }
        for name, values, choices in (
                ("statuses", statuses, _INCIDENT_STATUSES),
                ("urgencies", urgencies, _URGENCIES)):
            if values is not None:
                for i, item in enumerate(
                        pagerduty_string_list_or_raise(
                            values, name, choices=choices)):
                    params[f"{name}[{i}]"] = item
        for name, values in (("service_ids", service_ids),
                             ("team_ids", team_ids)):
            if values is not None:
                for i, item in enumerate(
                        pagerduty_id_list_or_raise(values, name)):
                    params[f"{name}[{i}]"] = item
        if crm_date_or_raise(since, "since"):
            params["since"] = since.strip()
        if crm_date_or_raise(until, "until"):
            params["until"] = until.strip()
        params.update(_params_kwargs(
            {"limit", "offset", "sort_by", "statuses", "urgencies",
             "service_ids", "team_ids", "since", "until"}, kwargs))
        result = self._api_call("incidents", params=params)
        incidents = [self._parse_incident(row) for row in
                     pagerduty_rows(result, "incidents")]
        for incident in incidents:
            if incident.id:
                self._cached_incidents[incident.id] = incident
        return {"incidents": incidents,
                **pagerduty_page_value(result)}

    def _parse_incident(self, data: Any) -> PagerDutyIncident:
        if type(data) is not dict:
            data = {}
        return PagerDutyIncident(
            id=pagerduty_id_value(data.get("id")),
            type=PagerDutyIncidentType(pagerduty_choice_value(
                data.get("type"), _INCIDENT_TYPES, "incident")),
            summary=pagerduty_text_value(data.get("summary")),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            incident_number=pagerduty_count_value(
                data.get("incident_number")),
            title=pagerduty_text_value(data.get("title")),
            description=pagerduty_text_value(data.get("description")),
            status=PagerDutyIncidentStatus(pagerduty_choice_value(
                data.get("status"), _INCIDENT_STATUSES, "triggered")),
            urgency=PagerDutyUrgency(pagerduty_choice_value(
                data.get("urgency"), _URGENCIES, "high")),
            created_at=pagerduty_text_value(
                data.get("created_at"), 64),
            updated_at=pagerduty_text_value(
                data.get("updated_at"), 64),
            resolved_at=pagerduty_text_value(
                data.get("resolved_at"), 64),
            first_trigger_log_entry=_nested(
                data, "first_trigger_log_entry"),
            alert_counts=_nested(data, "alert_counts"),
            service=_nested(data, "service"),
            escalation_policy=_nested(data, "escalation_policy"),
            assignments=_nested_rows(data, "assignments"),
            acknowledged_via=pagerduty_text_value(
                data.get("acknowledged_via"), 255),
            last_status_change_at=pagerduty_text_value(
                data.get("last_status_change_at"), 64),
            last_status_change_by=_nested(
                data, "last_status_change_by"),
            priority=_nested(data, "priority"),
            teams=_nested_rows(data, "teams"),
            extra=pagerduty_extra_clean(data),
        )

    # Services -------------------------------------------------------

    def create_service(self, name: str,
                       escalation_policy_id: str,
                       description: str = "",
                       status: Any = PagerDutyServiceStatus.ACTIVE,
                       alert_creation: str = "create_alerts_and_incidents",
                       **kwargs: Any) -> PagerDutyService:
        service_data: Dict[str, Any] = {
            "type": "service",
            "name": pagerduty_text_or_raise(name, "name", 255),
            "description": pagerduty_optional_text_or_raise(
                description, "description", 10000),
            "status": pagerduty_choice_or_raise(
                status, _SERVICE_STATUSES, "status"),
            "escalation_policy": {
                "id": pagerduty_id_or_raise(
                    escalation_policy_id, "escalation_policy_id"),
                "type": "escalation_policy_reference",
            },
            "alert_creation": pagerduty_choice_or_raise(
                alert_creation, _ALERT_CREATION, "alert_creation"),
        }
        service_data.update(pagerduty_kwargs_or_raise(
            {"name", "description", "status", "escalation_policy",
             "alert_creation"}, kwargs))
        result = self._api_call(
            "services", data={"service": service_data},
            http_method="POST")
        service = self._parse_service(
            pagerduty_dict_value(result, "service"))
        if service.id:
            self._cached_services[service.id] = service
        return service

    def get_service(self, service_id: str) -> PagerDutyService:
        ident = pagerduty_id_or_raise(service_id, "service_id")
        if ident in self._cached_services:
            return self._cached_services[ident]
        result = self._api_call(f"services/{quote_segment(ident)}")
        service = self._parse_service(
            pagerduty_dict_value(result, "service"))
        if service.id:
            self._cached_services[service.id] = service
        return service

    def update_service(self, service_id: str,
                       name: Optional[str] = None,
                       description: Optional[str] = None,
                       status: Any = None,
                       **kwargs: Any) -> PagerDutyService:
        ident = pagerduty_id_or_raise(service_id, "service_id")
        service_data: Dict[str, Any] = {"type": "service"}
        if name is not None:
            service_data["name"] = pagerduty_text_or_raise(
                name, "name", 255)
        if description is not None:
            service_data["description"] = \
                pagerduty_optional_text_or_raise(
                    description, "description", 10000)
        if status is not None:
            service_data["status"] = pagerduty_choice_or_raise(
                status, _SERVICE_STATUSES, "status")
        service_data.update(pagerduty_kwargs_or_raise(
            {"name", "description", "status"}, kwargs))
        if len(service_data) == 1:
            raise ValueError("invalid pagerduty empty update")
        result = self._api_call(
            f"services/{quote_segment(ident)}", data={"service": service_data},
            http_method="PUT")
        service = self._parse_service(
            pagerduty_dict_value(result, "service"))
        if service.id:
            self._cached_services[service.id] = service
        return service

    def delete_service(self, service_id: str) -> bool:
        ident = pagerduty_id_or_raise(service_id, "service_id")
        self._api_call(f"services/{quote_segment(ident)}", http_method="DELETE")
        self._cached_services.pop(ident, None)
        return True

    def list_services(self, team_ids: Optional[List[str]] = None,
                      query: str = "",
                      limit: int = 25,
                      offset: int = 0,
                      statuses: Optional[List[str]] = None,
                      **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        if team_ids is not None:
            for i, item in enumerate(pagerduty_id_list_or_raise(
                    team_ids, "team_ids")):
                params[f"team_ids[{i}]"] = item
        judged_query = pagerduty_optional_text_or_raise(
            query, "query", 255, multiline=False)
        if judged_query:
            params["query"] = judged_query
        if statuses is not None:
            for i, item in enumerate(
                    pagerduty_string_list_or_raise(
                        statuses, "statuses",
                        choices=_SERVICE_STATUSES)):
                params[f"statuses[{i}]"] = item
        params.update(_params_kwargs(
            {"limit", "offset", "team_ids", "query", "statuses"},
            kwargs))
        result = self._api_call("services", params=params)
        services = [self._parse_service(row) for row in
                    pagerduty_rows(result, "services")]
        for service in services:
            if service.id:
                self._cached_services[service.id] = service
        return {"services": services, **pagerduty_page_value(result)}

    def _parse_service(self, data: Any) -> PagerDutyService:
        if type(data) is not dict:
            data = {}
        return PagerDutyService(
            id=pagerduty_id_value(data.get("id")),
            name=pagerduty_text_value(data.get("name"), 255),
            description=pagerduty_text_value(data.get("description")),
            status=PagerDutyServiceStatus(pagerduty_choice_value(
                data.get("status"), _SERVICE_STATUSES, "active")),
            created_at=pagerduty_text_value(
                data.get("created_at"), 64),
            updated_at=pagerduty_text_value(
                data.get("updated_at"), 64),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            escalation_policy=_nested(data, "escalation_policy"),
            teams=_nested_rows(data, "teams"),
            integrations=_nested_rows(data, "integrations"),
            incident_urgency_rule=_nested(
                data, "incident_urgency_rule"),
            support_hours=_nested(data, "support_hours"),
            scheduled_maintenances=_nested_rows(
                data, "scheduled_maintenances"),
            alert_creation=pagerduty_choice_value(
                data.get("alert_creation"), _ALERT_CREATION,
                "create_alerts_and_incidents"),
            extra=pagerduty_extra_clean(data),
        )

    # Escalation policies --------------------------------------------

    def create_escalation_policy(self, name: str,
                                 escalation_rules: List[Dict[str, Any]],
                                 num_loops: int = 0,
                                 description: str = "",
                                 teams: Optional[List[Dict[str, Any]]] = None,
                                 **kwargs: Any) -> PagerDutyEscalationPolicy:
        ep_data: Dict[str, Any] = {
            "type": "escalation_policy",
            "name": pagerduty_text_or_raise(name, "name", 255),
            "escalation_rules": pagerduty_list_or_raise(
                escalation_rules, "escalation_rules"),
            "num_loops": pagerduty_num_loops_or_raise(num_loops),
            "description": pagerduty_optional_text_or_raise(
                description, "description", 10000),
        }
        if not ep_data["escalation_rules"]:
            raise ValueError("invalid pagerduty escalation_rules")
        judged_teams = pagerduty_ref_list_or_raise(teams, "teams")
        if judged_teams:
            ep_data["teams"] = judged_teams
        ep_data.update(pagerduty_kwargs_or_raise(
            {"name", "escalation_rules", "num_loops", "description",
             "teams"}, kwargs))
        result = self._api_call(
            "escalation_policies",
            data={"escalation_policy": ep_data}, http_method="POST")
        return self._parse_escalation_policy(
            pagerduty_dict_value(result, "escalation_policy"))

    def get_escalation_policy(self, ep_id: str) -> PagerDutyEscalationPolicy:
        ident = pagerduty_id_or_raise(ep_id, "ep_id")
        result = self._api_call(f"escalation_policies/{quote_segment(ident)}")
        return self._parse_escalation_policy(
            pagerduty_dict_value(result, "escalation_policy"))

    def list_escalation_policies(self, user_ids: Optional[List[str]] = None,
                                 team_ids: Optional[List[str]] = None,
                                 query: str = "",
                                 limit: int = 25,
                                 offset: int = 0,
                                 **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        for name, values in (("user_ids", user_ids),
                             ("team_ids", team_ids)):
            if values is not None:
                for i, item in enumerate(
                        pagerduty_id_list_or_raise(values, name)):
                    params[f"{name}[{i}]"] = item
        judged_query = pagerduty_optional_text_or_raise(
            query, "query", 255, multiline=False)
        if judged_query:
            params["query"] = judged_query
        params.update(_params_kwargs(
            {"limit", "offset", "user_ids", "team_ids", "query"},
            kwargs))
        result = self._api_call("escalation_policies", params=params)
        return {
            "escalation_policies": [
                self._parse_escalation_policy(row) for row in
                pagerduty_rows(result, "escalation_policies")],
            **pagerduty_page_value(result)}

    def _parse_escalation_policy(self, data: Any
                                 ) -> PagerDutyEscalationPolicy:
        if type(data) is not dict:
            data = {}
        return PagerDutyEscalationPolicy(
            id=pagerduty_id_value(data.get("id")),
            name=pagerduty_text_value(data.get("name"), 255),
            description=pagerduty_text_value(data.get("description")),
            escalation_rules=_nested_rows(data, "escalation_rules"),
            services=_nested_rows(data, "services"),
            teams=_nested_rows(data, "teams"),
            num_loops=pagerduty_count_value(data.get("num_loops")),
            on_call_handoff_notifications=pagerduty_text_value(
                data.get("on_call_handoff_notifications"), 255),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            summary=pagerduty_text_value(data.get("summary")),
            extra=pagerduty_extra_clean(data),
        )

    # Schedules ------------------------------------------------------

    def create_schedule(self, name: str,
                        time_zone: str,
                        schedule_layers: List[Dict[str, Any]],
                        description: str = "",
                        **kwargs: Any) -> PagerDutySchedule:
        layers = pagerduty_list_or_raise(
            schedule_layers, "schedule_layers")
        if not layers:
            raise ValueError("invalid pagerduty schedule_layers")
        schedule_data: Dict[str, Any] = {
            "type": "schedule",
            "name": pagerduty_text_or_raise(name, "name", 255),
            "time_zone": pagerduty_timezone_or_raise(time_zone),
            "schedule_layers": layers,
            "description": pagerduty_optional_text_or_raise(
                description, "description", 10000),
        }
        schedule_data.update(pagerduty_kwargs_or_raise(
            {"name", "time_zone", "schedule_layers", "description"},
            kwargs))
        result = self._api_call(
            "schedules", data={"schedule": schedule_data},
            http_method="POST")
        return self._parse_schedule(
            pagerduty_dict_value(result, "schedule"))

    def get_schedule(self, schedule_id: str,
                     since: str = "",
                     until: str = "",
                     **kwargs: Any) -> PagerDutySchedule:
        ident = pagerduty_id_or_raise(schedule_id, "schedule_id")
        params: Dict[str, Any] = {}
        if crm_date_or_raise(since, "since"):
            params["since"] = since.strip()
        if crm_date_or_raise(until, "until"):
            params["until"] = until.strip()
        params.update(_params_kwargs({"since", "until"}, kwargs))
        result = self._api_call(f"schedules/{quote_segment(ident)}", params=params)
        return self._parse_schedule(
            pagerduty_dict_value(result, "schedule"))

    def list_schedules(self, query: str = "",
                       limit: int = 25,
                       offset: int = 0,
                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        judged_query = pagerduty_optional_text_or_raise(
            query, "query", 255, multiline=False)
        if judged_query:
            params["query"] = judged_query
        params.update(_params_kwargs(
            {"limit", "offset", "query"}, kwargs))
        result = self._api_call("schedules", params=params)
        return {
            "schedules": [self._parse_schedule(row) for row in
                          pagerduty_rows(result, "schedules")],
            **pagerduty_page_value(result)}

    def _parse_schedule(self, data: Any) -> PagerDutySchedule:
        if type(data) is not dict:
            data = {}
        return PagerDutySchedule(
            id=pagerduty_id_value(data.get("id")),
            name=pagerduty_text_value(data.get("name"), 255),
            description=pagerduty_text_value(data.get("description")),
            time_zone=_timezone_value(data.get("time_zone")),
            schedule_layers=_nested_rows(data, "schedule_layers"),
            teams=_nested_rows(data, "teams"),
            escalation_policies=_nested_rows(
                data, "escalation_policies"),
            users=_nested_rows(data, "users"),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            summary=pagerduty_text_value(data.get("summary")),
            extra=pagerduty_extra_clean(data),
        )

    # On-call --------------------------------------------------------

    def list_on_calls(self, time_zone: str = "UTC",
                      since: str = "",
                      until: str = "",
                      schedule_ids: Optional[List[str]] = None,
                      escalation_policy_ids: Optional[List[str]] = None,
                      user_ids: Optional[List[str]] = None,
                      team_ids: Optional[List[str]] = None,
                      limit: int = 25,
                      offset: int = 0,
                      **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "time_zone": pagerduty_timezone_or_raise(time_zone),
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset),
        }
        if crm_date_or_raise(since, "since"):
            params["since"] = since.strip()
        if crm_date_or_raise(until, "until"):
            params["until"] = until.strip()
        for name, values in (
                ("schedule_ids", schedule_ids),
                ("escalation_policy_ids", escalation_policy_ids),
                ("user_ids", user_ids), ("team_ids", team_ids)):
            if values is not None:
                for i, item in enumerate(
                        pagerduty_id_list_or_raise(values, name)):
                    params[f"{name}[{i}]"] = item
        params.update(_params_kwargs(
            {"time_zone", "limit", "offset", "since", "until",
             "schedule_ids", "escalation_policy_ids", "user_ids",
             "team_ids"}, kwargs))
        result = self._api_call("oncalls", params=params)
        oncalls = []
        for row in pagerduty_rows(result, "oncalls"):
            oncalls.append(PagerDutyOnCall(
                user=_nested(row, "user"),
                schedule=_nested(row, "schedule"),
                escalation_policy=_nested(row, "escalation_policy"),
                escalation_level=pagerduty_count_value(
                    row.get("escalation_level")),
                start=pagerduty_text_value(row.get("start"), 64),
                end=pagerduty_text_value(row.get("end"), 64),
                extra=pagerduty_extra_clean(row),
            ))
        return {"oncalls": oncalls, **pagerduty_page_value(result)}

    # Users and teams ------------------------------------------------

    def get_current_user(self) -> PagerDutyUser:
        result = self._api_call("users/me")
        return self._parse_user(pagerduty_dict_value(result, "user"))

    def get_user(self, user_id: str) -> PagerDutyUser:
        ident = pagerduty_id_or_raise(user_id, "user_id")
        result = self._api_call(f"users/{quote_segment(ident)}")
        return self._parse_user(pagerduty_dict_value(result, "user"))

    def list_users(self, query: str = "",
                   team_ids: Optional[List[str]] = None,
                   limit: int = 25,
                   offset: int = 0,
                   **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        judged_query = pagerduty_optional_text_or_raise(
            query, "query", 255, multiline=False)
        if judged_query:
            params["query"] = judged_query
        if team_ids is not None:
            for i, item in enumerate(pagerduty_id_list_or_raise(
                    team_ids, "team_ids")):
                params[f"team_ids[{i}]"] = item
        params.update(_params_kwargs(
            {"limit", "offset", "query", "team_ids"}, kwargs))
        result = self._api_call("users", params=params)
        return {
            "users": [self._parse_user(row) for row in
                      pagerduty_rows(result, "users")],
            **pagerduty_page_value(result)}

    def _parse_user(self, data: Any) -> PagerDutyUser:
        if type(data) is not dict:
            data = {}
        email = pagerduty_text_value(data.get("email"), 254)
        try:
            email = pagerduty_email_or_raise(email) if email else ""
        except ValueError:
            email = ""
        return PagerDutyUser(
            id=pagerduty_id_value(data.get("id")),
            name=pagerduty_text_value(data.get("name"), 255),
            email=email,
            time_zone=_timezone_value(data.get("time_zone")),
            color=pagerduty_text_value(data.get("color"), 64),
            avatar_url=pagerduty_url_value(data.get("avatar_url")),
            billed=pagerduty_bool_value(data.get("billed", True))
            if "billed" in data else True,
            role=pagerduty_choice_value(
                data.get("role"), _ROLES, "user"),
            description=pagerduty_text_value(data.get("description")),
            job_title=pagerduty_text_value(
                data.get("job_title"), 255),
            teams=_nested_rows(data, "teams"),
            contact_methods=_nested_rows(data, "contact_methods"),
            notification_rules=_nested_rows(
                data, "notification_rules"),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            summary=pagerduty_text_value(data.get("summary")),
            extra=pagerduty_extra_clean(data),
        )

    def _parse_team(self, data: Any) -> PagerDutyTeam:
        if type(data) is not dict:
            data = {}
        return PagerDutyTeam(
            id=pagerduty_id_value(data.get("id")),
            name=pagerduty_text_value(data.get("name"), 255),
            description=pagerduty_text_value(data.get("description")),
            default_role=pagerduty_choice_value(
                data.get("default_role"), _TEAM_ROLES, "manager"),
            self_url=pagerduty_url_value(data.get("self")),
            html_url=pagerduty_url_value(data.get("html_url")),
            summary=pagerduty_text_value(data.get("summary")),
            extra=pagerduty_extra_clean(data),
        )

    def list_teams(self, query: str = "",
                   limit: int = 25,
                   offset: int = 0,
                   **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        judged_query = pagerduty_optional_text_or_raise(
            query, "query", 255, multiline=False)
        if judged_query:
            params["query"] = judged_query
        params.update(_params_kwargs(
            {"limit", "offset", "query"}, kwargs))
        result = self._api_call("teams", params=params)
        return {
            "teams": [self._parse_team(row) for row in
                      pagerduty_rows(result, "teams")],
            **pagerduty_page_value(result)}

    def get_team(self, team_id: str) -> PagerDutyTeam:
        ident = pagerduty_id_or_raise(team_id, "team_id")
        result = self._api_call(f"teams/{quote_segment(ident)}")
        return self._parse_team(pagerduty_dict_value(result, "team"))

    # Incident notes -------------------------------------------------

    def _parse_note(self, data: Any, incident_id: str) -> PagerDutyNote:
        if type(data) is not dict:
            data = {}
        return PagerDutyNote(
            id=pagerduty_id_value(data.get("id")),
            content=pagerduty_text_value(data.get("content")),
            user=_nested(data, "user"),
            created_at=pagerduty_text_value(
                data.get("created_at"), 64),
            incident_id=incident_id,
            extra=pagerduty_extra_clean(data),
        )

    def create_note(self, incident_id: str,
                    content: str,
                    from_email: str = "") -> PagerDutyNote:
        ident = pagerduty_id_or_raise(incident_id, "incident_id")
        payload = {"note": {"content": pagerduty_text_or_raise(
            content, "content", 10000, multiline=True)}}
        result = self._api_call(
            f"incidents/{quote_segment(ident)}/notes", data=payload,
            http_method="POST",
            from_email=pagerduty_email_or_raise(
                from_email, required=False))
        return self._parse_note(
            pagerduty_dict_value(result, "note"), ident)

    def list_notes(self, incident_id: str,
                   limit: int = 25,
                   offset: int = 0) -> Dict[str, Any]:
        ident = pagerduty_id_or_raise(incident_id, "incident_id")
        params = {"limit": crm_limit_or_raise(limit, 100),
                  "offset": crm_offset_or_raise(offset)}
        result = self._api_call(
            f"incidents/{quote_segment(ident)}/notes", params=params)
        page = pagerduty_page_value(result)
        return {
            "notes": [self._parse_note(row, ident) for row in
                      pagerduty_rows(result, "notes")],
            "limit": page["limit"], "offset": page["offset"],
        }

    # Webhooks -------------------------------------------------------

    def _parse_webhook(self, data: Any) -> PagerDutyWebhook:
        if type(data) is not dict:
            data = {}
        events = data.get("events")
        judged_events = []
        if type(events) is list:
            for item in events[:200]:
                text = pagerduty_text_value(item, 255)
                if text and text not in judged_events:
                    judged_events.append(text)
        delivery = _nested(data, "delivery_method")
        if delivery.get("url"):
            delivery["url"] = pagerduty_url_value(delivery["url"])
        return PagerDutyWebhook(
            id=pagerduty_id_value(data.get("id")),
            type=pagerduty_choice_value(
                data.get("type"),
                frozenset({"webhook_subscription"}),
                "webhook_subscription"),
            active=pagerduty_bool_value(data.get("active", True))
            if "active" in data else True,
            delivery_method=delivery,
            description=pagerduty_text_value(data.get("description")),
            events=judged_events,
            filter=_nested(data, "filter"),
            extra=pagerduty_extra_clean(data),
        )

    def create_webhook(self, endpoint_url: str,
                       event_types: List[str],
                       description: str = "",
                       filter_type: str = "account",
                       filter_id: str = "",
                       **kwargs: Any) -> PagerDutyWebhook:
        judged_filter = pagerduty_choice_or_raise(
            filter_type, _FILTER_TYPES, "filter_type")
        judged_id = pagerduty_optional_id_or_raise(
            filter_id, "filter_id")
        if judged_filter != "account" and not judged_id:
            raise ValueError("invalid pagerduty filter_id")
        webhook_data: Dict[str, Any] = {
            "type": "webhook_subscription",
            "delivery_method": {
                "type": "http_delivery_method",
                "url": pagerduty_url_or_raise(
                    endpoint_url, "endpoint_url"),
            },
            "description": pagerduty_optional_text_or_raise(
                description, "description", 10000),
            "events": pagerduty_events_or_raise(event_types),
            "filter": {"type": judged_filter},
        }
        if judged_id:
            webhook_data["filter"]["id"] = judged_id
        webhook_data.update(pagerduty_kwargs_or_raise(
            {"delivery_method", "description", "events", "filter"},
            kwargs))
        result = self._api_call(
            "webhook_subscriptions",
            data={"webhook_subscription": webhook_data},
            http_method="POST")
        return self._parse_webhook(
            pagerduty_dict_value(result, "webhook_subscription"))

    def list_webhooks(self, limit: int = 25,
                      offset: int = 0,
                      **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100),
            "offset": crm_offset_or_raise(offset)}
        params.update(_params_kwargs({"limit", "offset"}, kwargs))
        result = self._api_call(
            "webhook_subscriptions", params=params)
        return {
            "webhooks": [self._parse_webhook(row) for row in
                         pagerduty_rows(
                             result, "webhook_subscriptions")],
            **pagerduty_page_value(result)}

    def delete_webhook(self, webhook_id: str) -> bool:
        ident = pagerduty_id_or_raise(webhook_id, "webhook_id")
        self._api_call(
            f"webhook_subscriptions/{quote_segment(ident)}", http_method="DELETE")
        return True

    def verify_webhook(self, request_body: Any,
                       signature: Any,
                       secret: str = "") -> bool:
        """Verify a PagerDuty webhook signature (v1=hex[,v1=hex]).

        多签名头此前整串比对永不命中；裸 hex/v2= 此前照收。
        """
        if type(request_body) is str:
            body = request_body.encode("utf-8")
        elif type(request_body) is bytes:
            body = request_body
        else:
            return False
        if len(body) > _MAX_BODY or type(signature) is not str \
                or not signature or len(signature) > 4096:
            return False
        signing_secret = pagerduty_token_value(
            secret) if secret else self._webhook_secret
        if not signing_secret:
            return False
        expected = hmac.new(
            signing_secret.encode("utf-8"), body,
            hashlib.sha256).hexdigest()
        matched = False
        for part in signature.split(","):
            part = part.strip()
            if not part.startswith("v1="):
                continue
            candidate = part[3:]
            if len(candidate) == 64 and all(
                    ch in "0123456789abcdef" for ch in candidate):
                matched = hmac.compare_digest(
                    candidate, expected) or matched
        return matched

    # Transport ------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET",
                  from_email: str = "") -> Dict[str, Any]:
        # 缺凭据先走统一预检人话报错（shelf S3-3），再复判
        # base/token：构造后篡改零发送。
        self._validate_credentials()
        self.config.base_url = pagerduty_base_url_or_raise(
            self.config.base_url)
        token = pagerduty_token_value(
            self.config.api_key) or pagerduty_token_value(
                self.config.access_token)
        if not token:
            raise ValueError("invalid pagerduty credential")
        method = pagerduty_choice_or_raise(
            http_method,
            frozenset({"GET", "POST", "PUT", "DELETE", "PATCH"}),
            "http_method")
        judged_from = pagerduty_email_or_raise(
            from_email, required=False)
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(path)
        if params:
            url = f"{url}?{urlencode(params, doseq=True)}"
        headers = {
            "Authorization": f"Token token={token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.pagerduty+json;version=2",
        }
        if judged_from:
            headers["From"] = judged_from
        body = json.dumps(data) if data else None
        self._log_request(method, url, headers, body)
        timeout = self.config.timeout
        if type(timeout) not in (int, float) \
                or isinstance(timeout, bool) \
                or not 0 < timeout <= 120:
            timeout = 30
        try:
            req = urllib.request.Request(
                url,
                data=body.encode("utf-8") if body else None,
                headers=headers, method=method)
            with credential_safe_urlopen(
                    req, timeout=timeout) as response:
                raw = response.read(_MAX_BODY + 1)
                if len(raw) > _MAX_BODY:
                    raise self._handle_error(
                        "PagerDuty response too large",
                        status_code=response.status)
                self._log_response(
                    method, url, response.status,
                    raw[:2000].decode("utf-8", errors="replace"))
                if not raw.strip():
                    return {}
                result = pagerduty_strict_json(raw)
                if type(result) is not dict:
                    raise self._handle_error(
                        "PagerDuty response is not an object",
                        status_code=response.status)
                return result
        except urllib.error.HTTPError as e:
            try:
                raw = e.read(_MAX_BODY + 1)
            except Exception:
                raw = b""
            self._log_response(
                method, url, e.code,
                raw[:2000].decode("utf-8", errors="replace"))
            if e.code == 429:
                self._rate_limit_hits += 1
                retry = crm_retry_after(
                    e.headers.get("Retry-After")
                    if e.headers else None, default=60.0)
                raise RateLimitError(
                    "Rate limited by PagerDuty",
                    retry_after=retry,
                    adapter_name=self.config.name)
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid PagerDuty API key",
                    status_code=e.code)
            raise self._handle_error(
                f"HTTP error {e.code}", status_code=e.code)
        except (IntegrationError, RateLimitError, ValueError):
            raise
        except Exception as e:
            raise self._handle_error(
                f"Request error: {type(e).__name__}")
