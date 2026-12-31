"""
HubSpot Integration Adapter for Jarvis AI OS.

Provides integration with HubSpot for contacts, companies, deals,
CRM objects, deals pipeline, email campaigns, tickets, analytics, and forms.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from .base_adapter import (
    credential_safe_urlopen,
    AuthType,
    AuthenticationError,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.crm_value import (
    crm_amount_or_raise, crm_analytics_or_raise, crm_bool_or_raise,
    crm_config_base_url, crm_config_text, crm_config_timeout,
    crm_config_token, crm_cursor_or_none, crm_date_or_raise,
    crm_deep_copy, crm_dict_rows,
    crm_email_or_raise, crm_error_message, crm_filter_groups_or_raise,
    crm_float_value, crm_form_or_raise, crm_id_or_raise, crm_int_value,
    crm_limit_or_raise, crm_named_properties_or_raise,
    crm_object_type_or_raise, crm_offset_or_raise,
    crm_optional_text_or_raise, crm_page, crm_properties_or_raise,
    crm_property_list_or_none, crm_query_or_raise, crm_record_fields,
    crm_retry_after, crm_sorts_or_none, crm_text_or_raise,
    crm_text_value, crm_token_or_raise, crm_total_value,
    crm_webhook_timestamp_ok,
)
from src.common.path_quote import quote_segment


class DealStage(str, Enum):
    """Common HubSpot deal pipeline stages."""
    APPOINTMENT_SCHEDULED = "appointmentscheduled"
    QUALIFIED_TO_BUY = "qualifiedtobuy"
    PRESENTATION_SCHEDULED = "presentationscheduled"
    DECISION_MAKER_BOUGHT_IN = "decisionmakerboughtin"
    CONTRACT_SENT = "contractsent"
    CLOSED_WON = "closedwon"
    CLOSED_LOST = "closedlost"


class ObjectType(str, Enum):
    """HubSpot CRM object types."""
    CONTACT = "contact"
    COMPANY = "company"
    DEAL = "deal"
    TICKET = "ticket"
    CALL = "call"
    EMAIL = "email"
    MEETING = "meeting"
    NOTE = "note"
    TASK = "task"


class TicketStage(str, Enum):
    """Common HubSpot ticket stages."""
    SUBMITTED = "submitted"
    IN_PROGRESS = "in_progress"
    WAITING_ON_CUSTOMER = "waiting_on_customer"
    ESCALATED = "escalated"
    CLOSED = "closed"


@dataclass
class HubSpotContact:
    """Represents a HubSpot contact."""
    id: str
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    phone: str = ""
    company: str = ""
    website: str = ""
    city: str = ""
    state: str = ""
    country: str = ""
    zip: str = ""
    job_title: str = ""
    hs_object_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    archived: bool = False
    properties: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotCompany:
    """Represents a HubSpot company."""
    id: str
    name: str = ""
    domain: str = ""
    description: str = ""
    industry: str = ""
    city: str = ""
    state: str = ""
    country: str = ""
    zip: str = ""
    phone: str = ""
    website: str = ""
    numberofemployees: int = 0
    revenue: float = 0.0
    hs_object_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    archived: bool = False
    properties: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotDeal:
    """Represents a HubSpot deal."""
    id: str
    dealname: str = ""
    amount: str = ""
    dealstage: str = ""
    pipeline: str = "default"
    closedate: str = ""
    description: str = ""
    priority: str = ""
    hs_object_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    archived: bool = False
    properties: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotTicket:
    """Represents a HubSpot ticket."""
    id: str
    subject: str = ""
    content: str = ""
    hs_pipeline: str = "0"
    hs_pipeline_stage: str = ""
    hs_ticket_priority: str = "MEDIUM"
    hs_object_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    archived: bool = False
    properties: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotEmail:
    """Represents a HubSpot marketing email."""
    id: int
    name: str = ""
    subject: str = ""
    type_: str = ""
    state: str = ""
    created: int = 0
    updated: int = 0
    publish_date: int = 0
    stats: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotForm:
    """Represents a HubSpot form."""
    id: str
    name: str = ""
    action: str = ""
    method: str = ""
    css_class: str = ""
    redirect: str = ""
    submit_text: str = ""
    form_field_groups: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotPipeline:
    """Represents a HubSpot deal or ticket pipeline."""
    id: str
    label: str
    stages: List[Dict[str, Any]] = field(default_factory=list)
    archived: bool = False
    created_at: str = ""
    updated_at: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotAnalyticsReport:
    """Represents an analytics report result."""
    report_type: str
    total: int = 0
    breakdowns: Dict[str, Any] = field(default_factory=dict)
    data: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HubSpotCRMObject:
    """Generic HubSpot CRM object."""
    id: str
    object_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    archived: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)


class HubSpotAdapter(BaseIntegrationAdapter):
    """
    HubSpot integration adapter for Jarvis AI OS.

    Supports HubSpot API v3 / CRM API with:
    - Contacts, companies, deals management
    - Generic CRM objects (tickets, calls, notes, tasks, etc.)
    - Deal pipelines and stages
    - Email marketing campaigns
    - Tickets (service hub)
    - Analytics and reporting
    - Forms
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize HubSpot adapter.

        Uses OAuth access token or private app token.

        Args:
            config: Integration config.
                    access_token: HubSpot access token (OAuth or private app)
                    base_url: https://api.hubapi.com/
                    auth_type: BEARER_TOKEN
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        # 配置形状判定（hubspot-check）：容器/垃圾不再 repr 骑行
        # 进请求头与 _build_url，超时有限钳制。
        config.name = crm_config_text(config.name, "hubspot", 64)
        config.base_url = crm_config_base_url(config.base_url)
        config.access_token = crm_config_token(config.access_token)
        config.api_key = crm_config_token(config.api_key)
        config.timeout = crm_config_timeout(config.timeout)
        super().__init__(config)
        self._hub_id: Optional[int] = None
        self._app_id: Optional[int] = None
        self._token_info: Optional[Dict[str, Any]] = None

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to HubSpot and validate token."""
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to HubSpot API...")

        connected = False
        primary_error: Optional[Exception] = None

        # Primary: validate token via access tokens info endpoint
        try:
            data = self._api_call("GET", "oauth/v1/access-tokens/info")
            if not isinstance(data, dict):
                raise IntegrationError("invalid HubSpot token response")
            self._hub_id = crm_int_value(data.get("hub_id")) or None
            self._app_id = crm_int_value(data.get("app_id")) or None
            self._token_info = crm_deep_copy(data)
            connected = True
        except Exception as e:
            primary_error = e

        # Fallback: try CRM API to validate token
        if not connected:
            try:
                self._api_call(
                    "GET", "crm/v3/objects/contacts",
                    params={"limit": 1},
                )
                connected = True
            except Exception:
                pass

        if connected:
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to HubSpot (Hub ID: %s)", self._hub_id,
            )
            return True

        self._status = ConnectionStatus.ERROR
        # S3-3 SHELF fix: do not mask an AuthenticationError (missing
        # credentials pre-flight or vendor 401) as a generic connection
        # error — callers distinguish auth failures by type/status_code.
        if isinstance(primary_error, AuthenticationError):
            raise primary_error
        raise self._handle_error(f"Connection error: {primary_error}")

    _disconnect_label = 'HubSpot'
    _disconnect_resets = {"_hub_id": None, "_app_id": None, "_token_info": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "hub_id": self._hub_id,
            "app_id": self._app_id,
        })

    _probe_args = ('GET', 'crm/v3/objects/contacts')
    _probe_kwargs = {'params': {'limit': 1}}
    _probe_key = 'results'

    # ------------------------------------------------------------------
    # Contacts
    # ------------------------------------------------------------------

    def list_contacts(self,
                      limit: int = 100,
                      after: Optional[str] = None,
                      properties: Optional[List[str]] = None,
                      properties_with_history: bool = False,
                      archived: bool = False,
                      ) -> Tuple[List[HubSpotContact], Optional[str], bool]:
        """
        List contacts.

        Returns:
            Tuple of (contacts list, next_cursor, has_more).
        """
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 100)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(properties_with_history, "properties_with_history"):
            params["propertiesWithHistory"] = "true"
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", "crm/v3/objects/contacts", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_contact(r) for r in rows], next_cursor, has_more

    def get_contact(self, contact_id: str,
                    properties: Optional[List[str]] = None,
                    id_property: str = "id",
                    archived: bool = False) -> HubSpotContact:
        """Get a contact by ID."""
        params: Dict[str, Any] = {}
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"
        id_prop = crm_token_or_raise(id_property, "id_property")
        if id_prop != "id":
            params["idProperty"] = id_prop

        path = f"crm/v3/objects/contacts/{quote_segment(crm_id_or_raise(contact_id))}"
        data = self._api_call("GET", path, params=params)
        return self._parse_contact(data)

    def get_contact_by_email(self, email: str,
                             properties: Optional[List[str]] = None
                             ) -> Optional[HubSpotContact]:
        """Get a contact by email address."""
        email = crm_email_or_raise(email)
        try:
            return self.get_contact(
                email, properties=properties, id_property="email",
            )
        except IntegrationError as e:
            if "404" in str(e) or "not found" in str(e).lower():
                return None
            raise

    def create_contact(self, email: str,
                       first_name: str = "",
                       last_name: str = "",
                       phone: str = "",
                       company: str = "",
                       **kwargs: Any) -> HubSpotContact:
        """Create a new contact."""
        properties = crm_named_properties_or_raise({
            "email": crm_email_or_raise(email),
            "firstname": crm_optional_text_or_raise(first_name, "first_name"),
            "lastname": crm_optional_text_or_raise(last_name, "last_name"),
            "phone": crm_optional_text_or_raise(phone, "phone", 64),
            "company": crm_optional_text_or_raise(company, "company"),
        }, kwargs)

        data = self._api_call(
            "POST", "crm/v3/objects/contacts",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_contact(data)

    def update_contact(self, contact_id: str,
                       properties: Dict[str, Any]) -> HubSpotContact:
        """Update a contact."""
        data = self._api_call(
            "PATCH", f"crm/v3/objects/contacts/{quote_segment(crm_id_or_raise(contact_id))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_contact(data)

    def delete_contact(self, contact_id: str) -> bool:
        """Archive (soft-delete) a contact. Returns True on success."""
        return self._delete_bool(f"crm/v3/objects/contacts/{quote_segment(crm_id_or_raise(contact_id))}")

    def search_contacts(self, query: str,
                        properties: Optional[List[str]] = None,
                        limit: int = 100
                        ) -> List[HubSpotContact]:
        """Search for contacts by name, email, etc."""
        filter_groups = [{
            "filters": [{
                "propertyName": "email",
                "operator": "CONTAINS_TOKEN",
                "value": crm_query_or_raise(query),
            }],
        }]

        payload: Dict[str, Any] = {
            "filterGroups": filter_groups,
            "limit": crm_limit_or_raise(limit, 100),
        }
        props = crm_property_list_or_none(properties)
        if props:
            payload["properties"] = props

        data = self._api_call(
            "POST", "crm/v3/objects/contacts/search",
            json_body=payload,
        )
        rows, _cursor, _more = crm_page(data)
        return [self._parse_contact(r) for r in rows]

    # ------------------------------------------------------------------
    # Companies
    # ------------------------------------------------------------------

    def list_companies(self,
                       limit: int = 100,
                       after: Optional[str] = None,
                       properties: Optional[List[str]] = None,
                       archived: bool = False,
                       ) -> Tuple[List[HubSpotCompany], Optional[str], bool]:
        """List companies."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 100)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", "crm/v3/objects/companies", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_company(r) for r in rows], next_cursor, has_more

    def get_company(self, company_id: str,
                    properties: Optional[List[str]] = None,
                    archived: bool = False) -> HubSpotCompany:
        """Get a company by ID."""
        params: Dict[str, Any] = {}
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", f"crm/v3/objects/companies/{quote_segment(crm_id_or_raise(company_id))}",
            params=params,
        )
        return self._parse_company(data)

    def create_company(self, name: str,
                       domain: str = "",
                       description: str = "",
                       industry: str = "",
                       phone: str = "",
                       website: str = "",
                       **kwargs: Any) -> HubSpotCompany:
        """Create a new company."""
        properties = crm_named_properties_or_raise({
            "name": crm_text_or_raise(name, "company name"),
            "domain": crm_optional_text_or_raise(domain, "domain"),
            "description": crm_optional_text_or_raise(
                description, "description", 10000),
            "industry": crm_optional_text_or_raise(industry, "industry"),
            "phone": crm_optional_text_or_raise(phone, "phone", 64),
            "website": crm_optional_text_or_raise(website, "website", 2048),
        }, kwargs)

        data = self._api_call(
            "POST", "crm/v3/objects/companies",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_company(data)

    def update_company(self, company_id: str,
                       properties: Dict[str, Any]) -> HubSpotCompany:
        """Update a company."""
        data = self._api_call(
            "PATCH", f"crm/v3/objects/companies/{quote_segment(crm_id_or_raise(company_id))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_company(data)

    def delete_company(self, company_id: str) -> bool:
        """Archive a company. Returns True on success."""
        return self._delete_bool(f"crm/v3/objects/companies/{quote_segment(crm_id_or_raise(company_id))}")

    # ------------------------------------------------------------------
    # Deals
    # ------------------------------------------------------------------

    def list_deals(self,
                   limit: int = 100,
                   after: Optional[str] = None,
                   properties: Optional[List[str]] = None,
                   archived: bool = False,
                   ) -> Tuple[List[HubSpotDeal], Optional[str], bool]:
        """List deals."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 100)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", "crm/v3/objects/deals", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_deal(r) for r in rows], next_cursor, has_more

    def get_deal(self, deal_id: str,
                 properties: Optional[List[str]] = None,
                 archived: bool = False) -> HubSpotDeal:
        """Get a deal by ID."""
        params: Dict[str, Any] = {}
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", f"crm/v3/objects/deals/{quote_segment(crm_id_or_raise(deal_id))}", params=params,
        )
        return self._parse_deal(data)

    def create_deal(self, dealname: str,
                    amount: str = "",
                    dealstage: str = DealStage.APPOINTMENT_SCHEDULED.value,
                    pipeline: str = "default",
                    closedate: str = "",
                    description: str = "",
                    **kwargs: Any) -> HubSpotDeal:
        """Create a new deal."""
        properties = crm_named_properties_or_raise({
            "dealname": crm_text_or_raise(dealname, "dealname"),
            "amount": crm_amount_or_raise(amount),
            "dealstage": crm_token_or_raise(dealstage, "dealstage"),
            "pipeline": crm_token_or_raise(pipeline, "pipeline"),
            "description": crm_optional_text_or_raise(
                description, "description", 10000),
            "closedate": crm_date_or_raise(closedate, "closedate"),
        }, kwargs)

        data = self._api_call(
            "POST", "crm/v3/objects/deals",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_deal(data)

    def update_deal(self, deal_id: str,
                    properties: Dict[str, Any]) -> HubSpotDeal:
        """Update a deal."""
        data = self._api_call(
            "PATCH", f"crm/v3/objects/deals/{quote_segment(crm_id_or_raise(deal_id))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_deal(data)

    def delete_deal(self, deal_id: str) -> bool:
        """Archive a deal. Returns True on success."""
        return self._delete_bool(f"crm/v3/objects/deals/{quote_segment(crm_id_or_raise(deal_id))}")

    def move_deal_stage(self, deal_id: str,
                        new_stage: str) -> HubSpotDeal:
        """Move a deal to a new pipeline stage."""
        return self.update_deal(
            deal_id, {"dealstage": crm_token_or_raise(new_stage, "dealstage")})

    # ------------------------------------------------------------------
    # Deal pipelines
    # ------------------------------------------------------------------

    def list_deal_pipelines(self,
                            archived: bool = False
                            ) -> List[HubSpotPipeline]:
        """List all deal pipelines."""
        params = {"archived": "true"} \
            if crm_bool_or_raise(archived, "archived") else {}
        data = self._api_call(
            "GET", "crm/v3/pipelines/deals",
            params=params if params else None,
        )
        rows, _c, _m = crm_page(data)
        return [self._parse_pipeline(r) for r in rows]

    def get_deal_pipeline(self, pipeline_id: str) -> HubSpotPipeline:
        """Get a specific deal pipeline."""
        data = self._api_call(
            "GET", f"crm/v3/pipelines/deals/{quote_segment(crm_id_or_raise(pipeline_id))}",
        )
        return self._parse_pipeline(data)

    def get_deal_stages(self, pipeline_id: str = "default"
                        ) -> List[Dict[str, Any]]:
        """Get all stages in a deal pipeline."""
        pipeline = self.get_deal_pipeline(pipeline_id)
        return pipeline.stages

    # ------------------------------------------------------------------
    # Generic CRM objects
    # ------------------------------------------------------------------

    def list_objects(self, object_type: str,
                     limit: int = 100,
                     after: Optional[str] = None,
                     properties: Optional[List[str]] = None,
                     archived: bool = False,
                     ) -> Tuple[List[HubSpotCRMObject], Optional[str], bool]:
        """List objects of a given CRM type."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 100)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_crm_object(r, object_type) for r in rows], next_cursor, has_more

    def get_object(self, object_type: str, object_id: str,
                   properties: Optional[List[str]] = None
                   ) -> HubSpotCRMObject:
        """Get a specific CRM object."""
        params: Dict[str, Any] = {}
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)

        data = self._api_call(
            "GET", f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}/{quote_segment(crm_id_or_raise(object_id))}",
            params=params if params else None,
        )
        return self._parse_crm_object(data, object_type)

    def create_object(self, object_type: str,
                      properties: Dict[str, Any]) -> HubSpotCRMObject:
        """Create a new CRM object."""
        data = self._api_call(
            "POST", f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_crm_object(data, object_type)

    def update_object(self, object_type: str, object_id: str,
                      properties: Dict[str, Any]) -> HubSpotCRMObject:
        """Update a CRM object."""
        data = self._api_call(
            "PATCH", f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}/{quote_segment(crm_id_or_raise(object_id))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_crm_object(data, object_type)

    def delete_object(self, object_type: str, object_id: str) -> bool:
        """Archive a CRM object. Returns True on success."""
        return self._delete_bool(f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}/{quote_segment(crm_id_or_raise(object_id))}")

    def search_objects(self, object_type: str,
                       filter_groups: List[Dict[str, Any]],
                       properties: Optional[List[str]] = None,
                       limit: int = 100,
                       sorts: Optional[List[Dict[str, Any]]] = None
                       ) -> List[HubSpotCRMObject]:
        """Search CRM objects with filter groups."""
        object_type = crm_object_type_or_raise(object_type)
        payload: Dict[str, Any] = {
            "filterGroups": crm_filter_groups_or_raise(filter_groups),
            "limit": crm_limit_or_raise(limit, 100),
        }
        props = crm_property_list_or_none(properties)
        if props:
            payload["properties"] = props
        clean_sorts = crm_sorts_or_none(sorts)
        if clean_sorts:
            payload["sorts"] = clean_sorts

        data = self._api_call(
            "POST", f"crm/v3/objects/{quote_segment(crm_object_type_or_raise(object_type))}/search",
            json_body=payload,
        )
        rows, _c, _m = crm_page(data)
        return [self._parse_crm_object(r, object_type) for r in rows]

    # ------------------------------------------------------------------
    # Tickets
    # ------------------------------------------------------------------

    def list_tickets(self,
                     limit: int = 100,
                     after: Optional[str] = None,
                     properties: Optional[List[str]] = None,
                     archived: bool = False,
                     ) -> Tuple[List[HubSpotTicket], Optional[str], bool]:
        """List tickets."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 100)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)
        if crm_bool_or_raise(archived, "archived"):
            params["archived"] = "true"

        data = self._api_call(
            "GET", "crm/v3/objects/tickets", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_ticket(r) for r in rows], next_cursor, has_more

    def get_ticket(self, ticket_id: str,
                   properties: Optional[List[str]] = None
                   ) -> HubSpotTicket:
        """Get a ticket by ID."""
        params: Dict[str, Any] = {}
        props = crm_property_list_or_none(properties)
        if props:
            params["properties"] = ",".join(props)

        data = self._api_call(
            "GET", f"crm/v3/objects/tickets/{quote_segment(crm_id_or_raise(ticket_id))}",
            params=params if params else None,
        )
        return self._parse_ticket(data)

    def create_ticket(self, subject: str,
                      content: str = "",
                      pipeline: str = "0",
                      stage: str = TicketStage.SUBMITTED.value,
                      priority: str = "MEDIUM",
                      **kwargs: Any) -> HubSpotTicket:
        """Create a new ticket."""
        properties = crm_named_properties_or_raise({
            "subject": crm_text_or_raise(subject, "ticket subject"),
            "content": crm_optional_text_or_raise(content, "content", 10000),
            "hs_pipeline": crm_token_or_raise(pipeline, "pipeline"),
            "hs_pipeline_stage": crm_token_or_raise(stage, "ticket stage"),
            "hs_ticket_priority": crm_token_or_raise(priority, "priority", 64),
        }, kwargs)

        data = self._api_call(
            "POST", "crm/v3/objects/tickets",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_ticket(data)

    def update_ticket(self, ticket_id: str,
                      properties: Dict[str, Any]) -> HubSpotTicket:
        """Update a ticket."""
        data = self._api_call(
            "PATCH", f"crm/v3/objects/tickets/{quote_segment(crm_id_or_raise(ticket_id))}",
            json_body={"properties": crm_properties_or_raise(properties)},
        )
        return self._parse_ticket(data)

    def close_ticket(self, ticket_id: str) -> HubSpotTicket:
        """Close a ticket."""
        return self.update_ticket(
            ticket_id, {"hs_pipeline_stage": TicketStage.CLOSED.value},
        )

    def list_ticket_pipelines(self) -> List[HubSpotPipeline]:
        """List all ticket pipelines."""
        data = self._api_call("GET", "crm/v3/pipelines/tickets")
        rows, _c, _m = crm_page(data)
        return [self._parse_pipeline(r) for r in rows]

    # ------------------------------------------------------------------
    # Email campaigns
    # ------------------------------------------------------------------

    def list_emails(self, limit: int = 20,
                    offset: int = 0,
                    campaign_type: Optional[str] = None
                    ) -> Tuple[List[HubSpotEmail], int]:
        """List marketing email campaigns."""
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 250),
            "offset": crm_offset_or_raise(offset),
        }
        if campaign_type is not None and campaign_type != "":
            params["campaignType"] = crm_token_or_raise(
                campaign_type, "campaign_type", 64)

        data = self._api_call(
            "GET", "marketing/v3/emails", params=params,
        )
        rows, _c, _m = crm_page(data, "emails")
        return [self._parse_email(r) for r in rows], crm_total_value(data)

    def get_email(self, email_id: int) -> HubSpotEmail:
        """Get a specific email."""
        data = self._api_call("GET", f"marketing/v3/emails/{quote_segment(crm_id_or_raise(email_id))}")
        return self._parse_email(data)

    def get_email_stats(self, email_id: int) -> Dict[str, Any]:
        """Get statistics for an email campaign."""
        data = self._api_call(
            "GET", f"marketing/v3/emails/{quote_segment(crm_id_or_raise(email_id))}/stats",
        )
        return crm_deep_copy(data) if isinstance(data, dict) else {}

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------

    def get_analytics_report(self, report_type: str,
                             start_date: str,
                             end_date: str,
                             metrics: Optional[List[str]] = None,
                             dimensions: Optional[List[str]] = None,
                             filters: Optional[List[Dict[str, Any]]] = None,
                             limit: int = 100
                             ) -> HubSpotAnalyticsReport:
        """
        Get an analytics report.

        Args:
            report_type: Report type (e.g., "sessions", "contacts").
            start_date: Start date (YYYY-MM-DD).
            end_date: End date (YYYY-MM-DD).
            metrics: List of metrics to include.
            dimensions: List of dimensions to break down by.
            filters: List of filter objects.
            limit: Max results.

        Returns:
            HubSpotAnalyticsReport with data.
        """
        (report_type, start_date, end_date, metrics,
         dimensions, filters) = crm_analytics_or_raise(
            report_type, start_date, end_date, metrics, dimensions, filters)
        payload: Dict[str, Any] = {
            "startDate": start_date,
            "endDate": end_date,
            "limit": crm_limit_or_raise(limit, 1000),
        }
        if metrics:
            payload["metrics"] = metrics
        if dimensions:
            payload["dimensions"] = dimensions
        if filters:
            payload["filters"] = filters

        try:
            data = self._api_call(
                "POST",
                f"analytics/v3/reports/{quote_segment(report_type)}",
                json_body=payload,
            )
            rows = crm_dict_rows(data, "results")
            return HubSpotAnalyticsReport(
                report_type=report_type,
                total=len(rows),
                data=rows,
                extra=crm_deep_copy(data) if isinstance(data, dict) else {},
            )
        except AuthenticationError:
            raise
        except Exception:
            # Fallback: try alternative endpoint
            return HubSpotAnalyticsReport(
                report_type=report_type,
                total=0,
                data=[],
                extra={"error": "analytics unavailable"},
            )

    # ------------------------------------------------------------------
    # Forms
    # ------------------------------------------------------------------

    def list_forms(self,
                   limit: int = 20,
                   after: Optional[str] = None,
                   form_types: Optional[List[str]] = None
                   ) -> Tuple[List[HubSpotForm], Optional[str], bool]:
        """List all forms."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 200)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor
        types = crm_property_list_or_none(form_types)
        if types:
            params["formTypes"] = ",".join(types)

        data = self._api_call(
            "GET", "marketing/v3/forms", params=params,
        )
        rows, next_cursor, has_more = crm_page(data)
        return [self._parse_form(r) for r in rows], next_cursor, has_more

    def get_form(self, form_id: str) -> HubSpotForm:
        """Get a specific form."""
        data = self._api_call("GET", f"marketing/v3/forms/{quote_segment(crm_id_or_raise(form_id))}")
        return self._parse_form(data)

    def create_form(self, name: str,
                    fields: List[Dict[str, Any]],
                    action: str = "",
                    submit_text: str = "Submit",
                    redirect: str = "",
                    **kwargs: Any) -> HubSpotForm:
        """Create a new form."""
        form = crm_form_or_raise(
            name, fields, action, submit_text, redirect, kwargs)

        data = self._api_call(
            "POST", "marketing/v3/forms", json_body=form,
        )
        return self._parse_form(data)

    def delete_form(self, form_id: str) -> bool:
        """Delete a form. Returns True on success."""
        return self._delete_bool(f"marketing/v3/forms/{quote_segment(crm_id_or_raise(form_id))}")

    def get_form_submissions(self, form_id: str,
                             limit: int = 20,
                             after: Optional[str] = None
                             ) -> Dict[str, Any]:
        """Get submissions for a form."""
        params: Dict[str, Any] = {"limit": crm_limit_or_raise(limit, 50)}
        cursor = crm_cursor_or_none(after)
        if cursor:
            params["after"] = cursor

        data = self._api_call(
            "GET", f"marketing/v3/forms/{quote_segment(crm_id_or_raise(form_id))}/submissions",
            params=params,
        )
        return crm_deep_copy(data) if isinstance(data, dict) else {}

    # ------------------------------------------------------------------
    # Webhook verification
    # ------------------------------------------------------------------

    def verify_webhook_signature(self, body: str,
                                 signature: str,
                                 request_timestamp: str) -> bool:
        """
        Verify HubSpot webhook signature.

        HubSpot uses HMAC-SHA256 with the app secret,
        combining timestamp + request body.

        Args:
            body: Raw request body.
            signature: X-HubSpot-Signature-v3 header.
            request_timestamp: X-HubSpot-Request-Timestamp header.

        Returns:
            True if signature is valid.
        """
        # Slack 硬化模式：畸形签名（None/bytes/非ASCII/空）返回 False 不抛异常。
        if not isinstance(body, str) or not isinstance(signature, str) or not signature or not isinstance(request_timestamp, str):
            return False
        secret = self.config.webhook_secret or ""
        if not isinstance(secret, str) or not secret:
            return False

        # Replay protection: garbage/NaN timestamp rejects, never passes.
        if not crm_webhook_timestamp_ok(request_timestamp, time.time()):
            return False

        source_string = f"{request_timestamp}{body}"
        computed = hmac.new(
            secret.encode("utf-8"),
            source_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(
            computed.encode("utf-8"), signature.encode("utf-8"))

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    def _parse_contact(self, data: Dict[str, Any]) -> HubSpotContact:
        rec = crm_record_fields(data)
        props = rec["properties"]
        return HubSpotContact(
            id=rec["id"],
            email=crm_text_value(props.get("email")),
            first_name=crm_text_value(props.get("firstname")),
            last_name=crm_text_value(props.get("lastname")),
            phone=crm_text_value(props.get("phone")),
            company=crm_text_value(props.get("company")),
            website=crm_text_value(props.get("website")),
            city=crm_text_value(props.get("city")),
            state=crm_text_value(props.get("state")),
            country=crm_text_value(props.get("country")),
            zip=crm_text_value(props.get("zip")),
            job_title=crm_text_value(props.get("jobtitle")),
            hs_object_id=crm_text_value(props.get("hs_object_id")),
            created_at=rec["created_at"],
            updated_at=rec["updated_at"],
            archived=rec["archived"],
            properties=props,
            extra=rec["extra"],
        )

    def _parse_company(self, data: Dict[str, Any]) -> HubSpotCompany:
        rec = crm_record_fields(data)
        props = rec["properties"]
        return HubSpotCompany(
            id=rec["id"],
            name=crm_text_value(props.get("name")),
            domain=crm_text_value(props.get("domain")),
            description=crm_text_value(props.get("description")),
            industry=crm_text_value(props.get("industry")),
            city=crm_text_value(props.get("city")),
            state=crm_text_value(props.get("state")),
            country=crm_text_value(props.get("country")),
            zip=crm_text_value(props.get("zip")),
            phone=crm_text_value(props.get("phone")),
            website=crm_text_value(props.get("website")),
            numberofemployees=crm_int_value(props.get("numberofemployees")),
            revenue=crm_float_value(props.get("revenue")),
            hs_object_id=crm_text_value(props.get("hs_object_id")),
            created_at=rec["created_at"],
            updated_at=rec["updated_at"],
            archived=rec["archived"],
            properties=props,
            extra=rec["extra"],
        )

    def _parse_deal(self, data: Dict[str, Any]) -> HubSpotDeal:
        rec = crm_record_fields(data)
        props = rec["properties"]
        return HubSpotDeal(
            id=rec["id"],
            dealname=crm_text_value(props.get("dealname")),
            amount=crm_text_value(props.get("amount")),
            dealstage=crm_text_value(props.get("dealstage")),
            pipeline=crm_text_value(props.get("pipeline")) or "default",
            closedate=crm_text_value(props.get("closedate")),
            description=crm_text_value(props.get("description")),
            priority=crm_text_value(props.get("priority")),
            hs_object_id=crm_text_value(props.get("hs_object_id")),
            created_at=rec["created_at"],
            updated_at=rec["updated_at"],
            archived=rec["archived"],
            properties=props,
            extra=rec["extra"],
        )

    def _parse_ticket(self, data: Dict[str, Any]) -> HubSpotTicket:
        rec = crm_record_fields(data)
        props = rec["properties"]
        return HubSpotTicket(
            id=rec["id"],
            subject=crm_text_value(props.get("subject")),
            content=crm_text_value(props.get("content")),
            hs_pipeline=crm_text_value(props.get("hs_pipeline")) or "0",
            hs_pipeline_stage=crm_text_value(props.get("hs_pipeline_stage")),
            hs_ticket_priority=crm_text_value(
                props.get("hs_ticket_priority")) or "MEDIUM",
            hs_object_id=crm_text_value(props.get("hs_object_id")),
            created_at=rec["created_at"],
            updated_at=rec["updated_at"],
            archived=rec["archived"],
            properties=props,
            extra=rec["extra"],
        )

    def _parse_email(self, data: Dict[str, Any]) -> HubSpotEmail:
        if not isinstance(data, dict):
            data = {}
        stats = data.get("stats")
        return HubSpotEmail(
            id=crm_int_value(data.get("id")),
            name=crm_text_value(data.get("name")),
            subject=crm_text_value(data.get("subject")),
            type_=crm_text_value(data.get("type")),
            state=crm_text_value(data.get("state")),
            created=crm_int_value(data.get("created")),
            updated=crm_int_value(data.get("updated")),
            publish_date=crm_int_value(data.get("publishDate")),
            stats=crm_deep_copy(stats) if isinstance(stats, dict) else {},
            extra=crm_deep_copy(data),
        )

    def _parse_form(self, data: Dict[str, Any]) -> HubSpotForm:
        if not isinstance(data, dict):
            data = {}
        return HubSpotForm(
            id=crm_text_value(data.get("id"), 320),
            name=crm_text_value(data.get("name")),
            action=crm_text_value(data.get("action"), 2048),
            method=crm_text_value(data.get("method"), 16) or "POST",
            css_class=crm_text_value(data.get("cssClass")),
            redirect=crm_text_value(data.get("redirect"), 2048),
            submit_text=crm_text_value(data.get("submitText")),
            form_field_groups=crm_dict_rows(data, "formFieldGroups"),
            created_at=crm_text_value(data.get("createdAt"), 64),
            updated_at=crm_text_value(data.get("updatedAt"), 64),
            extra=crm_deep_copy(data),
        )

    def _parse_pipeline(self, data: Dict[str, Any]) -> HubSpotPipeline:
        if not isinstance(data, dict):
            data = {}
        return HubSpotPipeline(
            id=crm_text_value(data.get("id"), 320),
            label=crm_text_value(data.get("label")),
            stages=crm_dict_rows(data, "stages"),
            archived=data.get("archived") is True,
            created_at=crm_text_value(data.get("createdAt"), 64),
            updated_at=crm_text_value(data.get("updatedAt"), 64),
            extra=crm_deep_copy(data),
        )

    def _parse_crm_object(self, data: Dict[str, Any],
                          object_type: str) -> HubSpotCRMObject:
        rec = crm_record_fields(data)
        return HubSpotCRMObject(
            id=rec["id"],
            object_type=crm_text_value(object_type, 128),
            properties=rec["properties"],
            created_at=rec["created_at"],
            updated_at=rec["updated_at"],
            archived=rec["archived"],
            extra=rec["extra"],
        )

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]]) -> Any:
        """Execute a single HubSpot API request."""
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        token = self.config.access_token or self.config.api_key or ""
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }

        body_str = json.dumps(json_body, allow_nan=False) \
            if json_body is not None else ""
        self._log_request(method, url, headers, body_str or params)

        try:
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"

            data = body_str.encode("utf-8") if body_str and method != "GET" else None
            req = urllib.request.Request(
                full_url, data=data, headers=headers, method=method,
            )

            with credential_safe_urlopen(req, timeout=self.config.timeout) as resp:
                resp_body = resp.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(method, url, resp.status, resp_body)

                if resp.status == 204:
                    return {}
                if not resp_body:
                    return {}
                return json.loads(resp_body)

        except urllib.error.HTTPError as e:
            resp_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(method, url, e.code, resp_body)

            if e.code == 429:
                retry_after = crm_retry_after(e.headers.get("Retry-After", 10))
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"HubSpot rate limited, retry after {retry_after}s",
                    retry_after=retry_after,
                    adapter_name=self.config.name,
                )

            if e.code in (401, 403):
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    f"Authentication failed (HTTP {e.code})",
                    status_code=e.code,
                    response_body=resp_body,
                )

            # Parse HubSpot error message
            error_msg = f"HubSpot API error {e.code}"
            try:
                error_msg = crm_error_message(
                    json.loads(resp_body), error_msg)
            except Exception:
                pass

            raise self._handle_error(
                error_msg,
                status_code=e.code,
                response_body=resp_body,
            )
        except (RateLimitError, IntegrationError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request failed: {e}")
