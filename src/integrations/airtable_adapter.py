"""
Airtable Integration Adapter for Jarvis AI OS.

Provides integration with Airtable API for bases and tables, records (CRUD),
field types, views, formulas, attachments, and webhooks.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    BoundedTtlDict,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    HmacHexWebhookMixin,
)
from src.common.airtable_value import (
    airtable_bool_value, airtable_cursor_or_none,
    airtable_dict_rows, airtable_dict_value,
    airtable_fields_or_raise, airtable_formula_field,
    airtable_formula_text, airtable_id_or_raise,
    airtable_kwargs_or_raise, airtable_optional_text,
    airtable_records_or_raise, airtable_sort_or_none,
    airtable_spec_or_raise, airtable_string_list,
    airtable_table_fields_or_raise, airtable_text_or_raise,
    airtable_url_or_raise, airtable_url_value,
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise,
)
from src.common.path_quote import quote_segment


class AirtableFieldType(str, Enum):
    """Airtable field types."""
    SINGLE_LINE_TEXT = "singleLineText"
    MULTILINE_TEXT = "multilineText"
    RICH_TEXT = "richText"
    NUMBER = "number"
    CURRENCY = "currency"
    PERCENT = "percent"
    DURATION = "duration"
    SINGLE_SELECT = "singleSelect"
    MULTIPLE_SELECTS = "multipleSelects"
    SINGLE_COLLABORATOR = "singleCollaborator"
    MULTIPLE_COLLABORATORS = "multipleCollaborators"
    DATE = "date"
    DATE_TIME = "dateTime"
    CHECKBOX = "checkbox"
    EMAIL = "email"
    URL = "url"
    PHONE_NUMBER = "phoneNumber"
    MULTIPLE_ATTACHMENTS = "multipleAttachments"
    LINK_TO_ANOTHER_RECORD = "multipleRecordLinks"
    ROLLUP = "rollup"
    COUNT = "count"
    LOOKUP = "multipleLookupValues"
    FORMULA = "formula"
    CREATED_TIME = "createdTime"
    LAST_MODIFIED_TIME = "lastModifiedTime"
    CREATED_BY = "createdBy"
    LAST_MODIFIED_BY = "lastModifiedBy"
    BARCODE = "barcode"
    BUTTON = "button"
    RATING = "rating"
    AUTO_NUMBER = "autoNumber"
    AI_TEXT = "aiText"


class AirtableSortDirection(str, Enum):
    """Sort directions."""
    ASC = "asc"
    DESC = "desc"


class AirtableWebhookAction(str, Enum):
    """Webhook action types."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"


def _text(value: Any, limit: int = 1000) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def _count(value: Any) -> int:
    return max(0, crm_int_value(value))


@dataclass
class AirtableBase:
    """Represents an Airtable base."""
    id: str
    name: str = ""
    permission_level: str = ""
    tables: List[Dict[str, Any]] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.name = _text(self.name)
        self.permission_level = _text(self.permission_level, 64)
        self.tables = airtable_dict_rows(self.tables)
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableTable:
    """Represents an Airtable table schema."""
    id: str
    name: str = ""
    primary_field_id: str = ""
    fields: List[Dict[str, Any]] = field(default_factory=list)
    views: List[Dict[str, Any]] = field(default_factory=list)
    base_id: str = ""
    description: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.name = _text(self.name)
        self.primary_field_id = _text(self.primary_field_id, 255)
        self.fields = airtable_dict_rows(self.fields)
        self.views = airtable_dict_rows(self.views)
        self.base_id = _text(self.base_id, 255)
        self.description = _text(self.description, 10000)
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableRecord:
    """Represents an Airtable record."""
    id: str = ""
    fields: Dict[str, Any] = field(default_factory=dict)
    created_time: str = ""
    table_id: str = ""
    base_id: str = ""
    view_id: str = ""
    comment_count: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.fields = airtable_dict_value(self.fields)
        self.created_time = _text(self.created_time, 64)
        self.table_id = _text(self.table_id, 255)
        self.base_id = _text(self.base_id, 255)
        self.view_id = _text(self.view_id, 255)
        self.comment_count = _count(self.comment_count)
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableView:
    """Represents an Airtable view."""
    id: str
    name: str = ""
    type: str = ""
    table_id: str = ""
    visible_field_ids: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.name = _text(self.name)
        self.type = _text(self.type, 64)
        self.table_id = _text(self.table_id, 255)
        raw = self.visible_field_ids
        self.visible_field_ids = [
            _text(v, 255) for v in raw[:1000]
            if isinstance(v, str) and _text(v, 255)
        ] if isinstance(raw, list) else []
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableAttachment:
    """Represents an Airtable attachment."""
    id: str
    url: str = ""
    filename: str = ""
    size: int = 0
    type: str = ""
    width: int = 0
    height: int = 0
    thumbnails: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.url = airtable_url_value(self.url)
        self.filename = _text(self.filename)
        self.size = _count(self.size)
        self.type = _text(self.type, 255)
        self.width = _count(self.width)
        self.height = _count(self.height)
        self.thumbnails = airtable_dict_value(self.thumbnails)
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableWebhook:
    """Represents an Airtable webhook."""
    id: str
    base_id: str = ""
    notification_url: str = ""
    specification: Dict[str, Any] = field(default_factory=dict)
    are_notifications_enabled: bool = True
    cursor_for_next_payload: int = 1
    expiration_time: str = ""
    last_successful_notification_time: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.id = _text(self.id, 255)
        self.base_id = _text(self.base_id, 255)
        self.notification_url = airtable_url_value(
            self.notification_url)
        self.specification = airtable_dict_value(
            self.specification)
        self.are_notifications_enabled = airtable_bool_value(
            self.are_notifications_enabled, default=True)
        cursor = crm_int_value(self.cursor_for_next_payload)
        self.cursor_for_next_payload = cursor if cursor >= 1 else 1
        self.expiration_time = _text(self.expiration_time, 64)
        self.last_successful_notification_time = _text(
            self.last_successful_notification_time, 64)
        self.extra = airtable_dict_value(self.extra)


@dataclass
class AirtableSort:
    """Represents a sort specification for list records."""
    field: str
    direction: AirtableSortDirection = AirtableSortDirection.ASC

    def __post_init__(self):
        self.field = airtable_text_or_raise(self.field,
                                            "sort field")
        raw = getattr(self.direction, "value", self.direction)
        if raw not in ("asc", "desc"):
            raise ValueError("invalid airtable sort direction")
        self.direction = AirtableSortDirection(raw)


class AirtableAdapter(HmacHexWebhookMixin, BaseIntegrationAdapter):
    """
    Airtable integration adapter for Jarvis AI OS.

    Supports:
    - Bases and tables management
    - Records (list, create, update, delete)
    - Field types and schema
    - Views
    - Formulas and filtering
    - Attachments
    - Webhooks
    """

    _repr_extras = (('user', '_user_email'),)

    def __init__(self, config: IntegrationConfig):
        if not isinstance(config, IntegrationConfig):
            raise ValueError("invalid airtable config")
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://api.airtable.com/v0"
        super().__init__(config)
        self._user_id: Optional[str] = None
        self._user_email: Optional[str] = None
        self._cached_bases: Dict[str, AirtableBase] = BoundedTtlDict()
        self._cached_tables: Dict[str, AirtableTable] = BoundedTtlDict()
        self._webhooks: List[AirtableWebhook] = []

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Airtable API...")

        try:
            result = self._api_call("meta/whoami")
            self._user_id = _text(result.get("id"), 255)
            self._user_email = _text(result.get("email"), 320)
            if not self._user_id:
                self._status = ConnectionStatus.ERROR
                raise self._handle_error(
                    "Airtable whoami returned no user id")
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Airtable as %s",
                self._user_email or self._user_id,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Airtable'
    _disconnect_resets = {"_user_id": None, "_user_email": None, "_cached_bases": BoundedTtlDict, "_cached_tables": BoundedTtlDict, "_webhooks": list, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "user_email": self._user_email,
            "user_id": self._user_id,
            "cached_bases": len(self._cached_bases),
            "cached_tables": len(self._cached_tables),
            "webhooks": len(self._webhooks),
        })

    _probe_args = ('meta/whoami',)
    _probe_key = 'id'

    # ------------------------------------------------------------------
    # Bases and tables
    # ------------------------------------------------------------------

    def list_bases(self, offset: str = "",
                   limit: int = 100) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": crm_limit_or_raise(limit, 100)}
        cursor = airtable_cursor_or_none(offset)
        if cursor:
            params["offset"] = cursor

        result = self._api_call("meta/bases", params=params)
        bases = [
            AirtableBase(
                id=b.get("id", ""),
                name=b.get("name", ""),
                permission_level=b.get("permissionLevel", ""),
                extra=b,
            )
            for b in airtable_dict_rows(result.get("bases"))
            if _text(b.get("id"), 255)
        ]
        for base in bases:
            self._cached_bases[base.id] = base

        return {
            "bases": bases,
            "offset": _text(result.get("offset"), 1024),
        }

    def get_base_schema(self, base_id: str) -> AirtableBase:
        base_id = airtable_id_or_raise(base_id, "base id")
        result = self._api_call(f"meta/bases/{quote_segment(base_id)}/tables")
        tables_data = [
            t for t in airtable_dict_rows(result.get("tables"))
            if _text(t.get("id"), 255)
        ]
        base = AirtableBase(
            id=base_id,
            tables=tables_data,
            extra=result,
        )
        self._cached_bases[base_id] = base

        for t in tables_data:
            table = AirtableTable(
                id=t.get("id", ""),
                name=t.get("name", ""),
                primary_field_id=t.get("primaryFieldId", ""),
                fields=t.get("fields", []),
                views=t.get("views", []),
                base_id=base_id,
                description=t.get("description", ""),
                extra=t,
            )
            self._cached_tables[f"{quote_segment(base_id)}/{quote_segment(table.id)}"] = table

        return base

    def create_table(self, base_id: str,
                     name: str,
                     fields: List[Dict[str, Any]],
                     description: str = "",
                     **kwargs: Any) -> AirtableTable:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        payload: Dict[str, Any] = {
            "name": airtable_text_or_raise(name, "table name"),
            "fields": airtable_table_fields_or_raise(fields),
        }
        description = airtable_optional_text(
            description, "description", 10000, multiline=True)
        if description:
            payload["description"] = description

        result = self._api_call(
            f"meta/bases/{quote_segment(base_id)}/tables",
            data=payload,
            http_method="POST",
        )
        table = AirtableTable(
            id=result.get("id", ""),
            name=result.get("name", ""),
            primary_field_id=result.get("primaryFieldId", ""),
            fields=result.get("fields", []),
            views=result.get("views", []),
            base_id=base_id,
            description=result.get("description", ""),
            extra=result,
        )
        self._cached_tables[f"{quote_segment(base_id)}/{quote_segment(table.id)}"] = table
        return table

    def update_table(self, base_id: str,
                     table_id: str,
                     name: Optional[str] = None,
                     description: Optional[str] = None,
                     fields: Optional[List[Dict[str, Any]]] = None,
                     **kwargs: Any) -> AirtableTable:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        payload: Dict[str, Any] = {}
        if name is not None:
            payload["name"] = airtable_text_or_raise(
                name, "table name")
        if description is not None:
            payload["description"] = airtable_optional_text(
                description, "description", 10000, multiline=True)
        if fields is not None:
            payload["fields"] = airtable_table_fields_or_raise(
                fields)
        if not payload:
            raise ValueError("airtable update_table needs a change")

        result = self._api_call(
            f"meta/bases/{quote_segment(base_id)}/tables/{quote_segment(table_id)}",
            data=payload,
            http_method="PATCH",
        )
        table = AirtableTable(
            id=result.get("id", table_id),
            name=result.get("name", ""),
            primary_field_id=result.get("primaryFieldId", ""),
            fields=result.get("fields", []),
            views=result.get("views", []),
            base_id=base_id,
            description=result.get("description", ""),
            extra=result,
        )
        self._cached_tables[f"{quote_segment(base_id)}/{quote_segment(table.id)}"] = table
        return table

    def list_fields(self, base_id: str,
                    table_id: str) -> List[Dict[str, Any]]:
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        key = f"{quote_segment(base_id)}/{quote_segment(table_id)}"
        if key in self._cached_tables:
            return crm_deep_copy(
                self._cached_tables[key].fields)

        schema = self.get_base_schema(base_id)
        for t in schema.tables:
            if t.get("id") == table_id:
                return airtable_dict_rows(t.get("fields"))
        return []

    # ------------------------------------------------------------------
    # Records
    # ------------------------------------------------------------------

    def list_records(self, base_id: str,
                     table_id: str,
                     view: str = "",
                     fields: Optional[List[str]] = None,
                     filter_by_formula: str = "",
                     max_records: int = 100,
                     offset: str = "",
                     sort: Optional[List[AirtableSort]] = None,
                     cell_format: str = "json",
                     time_zone: str = "",
                     user_locale: str = "",
                     return_fields_by_field_id: bool = False,
                     **kwargs: Any) -> Dict[str, Any]:
        extra = airtable_kwargs_or_raise(kwargs, ("pageSize",))
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        view = airtable_optional_text(view, "view")
        if cell_format not in ("json", "string"):
            raise ValueError("invalid airtable cell_format")
        params: Dict[str, Any] = {
            "maxRecords": crm_limit_or_raise(max_records, 100000),
            "cellFormat": cell_format,
            "returnFieldsByFieldId": str(crm_bool_or_raise(
                return_fields_by_field_id,
                "return_fields_by_field_id")).lower(),
        }
        if "pageSize" in extra:
            params["pageSize"] = crm_limit_or_raise(
                extra["pageSize"], 100)
        if view:
            params["view"] = view
        field_list = airtable_string_list(fields, "fields")
        if field_list:
            for i, f in enumerate(field_list):
                params[f"fields[{i}]"] = f
        formula = airtable_optional_text(
            filter_by_formula, "filter_by_formula", 10000,
            multiline=True)
        if formula:
            params["filterByFormula"] = formula
        cursor = airtable_cursor_or_none(offset)
        if cursor:
            params["offset"] = cursor
        sort_list = airtable_sort_or_none(sort)
        if sort_list:
            for i, item in enumerate(sort_list):
                params[f"sort[{i}][field]"] = item["field"]
                params[f"sort[{i}][direction]"] = item["direction"]
        time_zone = airtable_optional_text(
            time_zone, "time_zone", 64)
        if time_zone:
            params["timeZone"] = time_zone
        if user_locale:
            # 可选 locale 走 locale_value 唯一判定（locale-sweep
            # 2026-12-26）：合法标签规范化，垃圾标签省略不外发，
            # 不因可选参数打断列表读取。
            from src.common.locale_value import language_tag_or_none

            normalized_locale = language_tag_or_none(user_locale)
            if normalized_locale is not None:
                params["userLocale"] = normalized_locale

        result = self._api_call(f"{quote_segment(base_id)}/{quote_segment(table_id)}", params=params)
        records = [
            self._parse_record(r, base_id, table_id, view)
            for r in airtable_dict_rows(result.get("records"))
            if _text(r.get("id"), 255)
        ]

        return {
            "records": records,
            "offset": _text(result.get("offset"), 1024),
        }

    def get_record(self, base_id: str,
                   table_id: str,
                   record_id: str,
                   cell_format: str = "json",
                   **kwargs: Any) -> AirtableRecord:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        record_id = airtable_id_or_raise(record_id, "record id")
        if cell_format not in ("json", "string"):
            raise ValueError("invalid airtable cell_format")
        params: Dict[str, Any] = {"cellFormat": cell_format}

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}/{quote_segment(record_id)}", params=params
        )
        return self._parse_record(result, base_id, table_id)

    def create_record(self, base_id: str,
                      table_id: str,
                      fields: Dict[str, Any],
                      typecast: bool = False,
                      **kwargs: Any) -> AirtableRecord:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        payload: Dict[str, Any] = {
            "fields": airtable_fields_or_raise(fields),
            "typecast": crm_bool_or_raise(typecast, "typecast"),
        }

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}",
            data=payload,
            http_method="POST",
        )
        return self._parse_record(result, base_id, table_id)

    def create_records(self, base_id: str,
                       table_id: str,
                       records: List[Dict[str, Any]],
                       typecast: bool = False,
                       **kwargs: Any) -> List[AirtableRecord]:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        payload: Dict[str, Any] = {
            "records": airtable_records_or_raise(records),
            "typecast": crm_bool_or_raise(typecast, "typecast"),
        }

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}",
            data=payload,
            http_method="POST",
        )
        return [
            self._parse_record(r, base_id, table_id)
            for r in airtable_dict_rows(result.get("records"))
            if _text(r.get("id"), 255)
        ]

    def update_record(self, base_id: str,
                      table_id: str,
                      record_id: str,
                      fields: Dict[str, Any],
                      typecast: bool = False,
                      destructive: bool = False,
                      **kwargs: Any) -> AirtableRecord:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        record_id = airtable_id_or_raise(record_id, "record id")
        payload: Dict[str, Any] = {
            "fields": airtable_fields_or_raise(fields),
            "typecast": crm_bool_or_raise(typecast, "typecast"),
        }
        method = "PUT" if crm_bool_or_raise(
            destructive, "destructive") else "PATCH"

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}/{quote_segment(record_id)}",
            data=payload,
            http_method=method,
        )
        return self._parse_record(result, base_id, table_id)

    def update_records(self, base_id: str,
                       table_id: str,
                       records: List[Dict[str, Any]],
                       typecast: bool = False,
                       destructive: bool = False,
                       **kwargs: Any) -> List[AirtableRecord]:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        payload: Dict[str, Any] = {
            "records": airtable_records_or_raise(
                records, require_id=True),
            "typecast": crm_bool_or_raise(typecast, "typecast"),
        }
        method = "PUT" if crm_bool_or_raise(
            destructive, "destructive") else "PATCH"

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}",
            data=payload,
            http_method=method,
        )
        return [
            self._parse_record(r, base_id, table_id)
            for r in airtable_dict_rows(result.get("records"))
            if _text(r.get("id"), 255)
        ]

    def delete_record(self, base_id: str,
                      table_id: str,
                      record_id: str,
                      **kwargs: Any) -> bool:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        record_id = airtable_id_or_raise(record_id, "record id")
        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}/{quote_segment(record_id)}",
            http_method="DELETE",
        )
        return airtable_bool_value(result.get("deleted"))

    def delete_records(self, base_id: str,
                       table_id: str,
                       record_ids: List[str],
                       **kwargs: Any) -> Dict[str, Any]:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        ids = airtable_string_list(record_ids, "record ids")
        if not ids or len(ids) > 10:
            raise ValueError("invalid airtable record ids")
        params = {}
        for i, rid in enumerate(ids):
            params[f"records[{i}]"] = airtable_id_or_raise(
                rid, "record id")

        result = self._api_call(
            f"{quote_segment(base_id)}/{quote_segment(table_id)}",
            params=params,
            http_method="DELETE",
        )
        return {"records": [
            {"id": _text(r.get("id"), 255),
             "deleted": airtable_bool_value(r.get("deleted"))}
            for r in airtable_dict_rows(result.get("records"))
            if _text(r.get("id"), 255)
        ]}

    def _parse_record(self, data: Dict[str, Any],
                      base_id: str,
                      table_id: str,
                      view_id: str = "") -> AirtableRecord:
        if not isinstance(data, dict):
            data = {}
        return AirtableRecord(
            id=data.get("id", ""),
            fields=data.get("fields", {}),
            created_time=data.get("createdTime", ""),
            table_id=table_id,
            base_id=base_id,
            view_id=view_id,
            comment_count=data.get("commentCount", 0),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Views
    # ------------------------------------------------------------------

    def list_views(self, base_id: str,
                   table_id: str) -> List[AirtableView]:
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        result = self._api_call(f"meta/bases/{quote_segment(base_id)}/tables/{quote_segment(table_id)}/views")
        return [
            AirtableView(
                id=v.get("id", ""),
                name=v.get("name", ""),
                type=v.get("type", ""),
                table_id=table_id,
                visible_field_ids=v.get("visibleFieldIds", []),
                extra=v,
            )
            for v in airtable_dict_rows(result.get("views"))
            if _text(v.get("id"), 255)
        ]

    def get_view(self, base_id: str,
                 table_id: str,
                 view_id: str) -> AirtableView:
        base_id = airtable_id_or_raise(base_id, "base id")
        table_id = airtable_id_or_raise(table_id, "table id")
        view_id = airtable_id_or_raise(view_id, "view id")
        result = self._api_call(
            f"meta/bases/{quote_segment(base_id)}/tables/{quote_segment(table_id)}/views/{quote_segment(view_id)}"
        )
        return AirtableView(
            id=result.get("id", view_id),
            name=result.get("name", ""),
            type=result.get("type", ""),
            table_id=table_id,
            visible_field_ids=result.get("visibleFieldIds", []),
            extra=result,
        )

    # ------------------------------------------------------------------
    # Formulas
    # ------------------------------------------------------------------

    @staticmethod
    def _build_formula_join(operator: str, formulas) -> str:
        """AND/OR 公式拼接唯一判定（backend-five23）。"""
        cleaned = [airtable_formula_text(f) for f in formulas]
        if len(cleaned) > 100:
            raise ValueError("too many airtable formulas")
        if len(cleaned) == 0:
            return ""
        if len(cleaned) == 1:
            return cleaned[0]
        return f"{operator}({', '.join(cleaned)})"

    @staticmethod
    def build_formula_and(*formulas: str) -> str:
        """Build an AND formula from multiple conditions."""
        return AirtableAdapter._build_formula_join("AND", formulas)

    @staticmethod
    def build_formula_or(*formulas: str) -> str:
        """Build an OR formula from multiple conditions."""
        return AirtableAdapter._build_formula_join("OR", formulas)

    @staticmethod
    def build_formula_equals(field: str, value: str) -> str:
        """Build an equals comparison formula."""
        field = airtable_formula_field(field)
        value = airtable_text_or_raise(
            value, "formula value", 10000, multiline=True) \
            if value != "" else ""
        escaped_value = value.replace("\\", "\\\\") \
            .replace('"', '\\"')
        return '{{{field}}}="{value}"'.format(
            field=field, value=escaped_value
        )

    @staticmethod
    def build_formula_contains(field: str, value: str) -> str:
        """Build a FIND formula for substring matching."""
        field = airtable_formula_field(field)
        value = airtable_text_or_raise(
            value, "formula value", 10000, multiline=True) \
            if value != "" else ""
        escaped_value = value.replace("\\", "\\\\") \
            .replace("'", "\\'")
        return "FIND('{value}', {{{field}}}) > 0".format(
            value=escaped_value, field=field
        )

    @staticmethod
    def build_formula_is_blank(field: str) -> str:
        """Build a BLANK check formula."""
        return f"BLANK()={{{airtable_formula_field(field)}}}"

    # ------------------------------------------------------------------
    # Attachments
    # ------------------------------------------------------------------

    @staticmethod
    def build_attachment_upload(url: str,
                                filename: str = "") -> Dict[str, Any]:
        """
        Build an attachment field value from a URL.

        Args:
            url: URL of the file to attach.
            filename: Optional filename override.

        Returns:
            Dictionary suitable for attachment field value.
        """
        att: Dict[str, Any] = {
            "url": airtable_url_or_raise(url, "attachment url")}
        filename = airtable_optional_text(filename, "filename")
        if filename:
            if any(ch in "/\\" for ch in filename):
                raise ValueError("invalid airtable filename")
            att["filename"] = filename
        return [att]

    @staticmethod
    def parse_attachments(field_value: Any) -> List[AirtableAttachment]:
        """
        Parse attachment field value into attachment objects.

        Args:
            field_value: Raw attachment field value (list of dicts).

        Returns:
            List of AirtableAttachment objects.
        """
        return [
            AirtableAttachment(
                id=a.get("id", ""),
                url=a.get("url", ""),
                filename=a.get("filename", ""),
                size=a.get("size", 0),
                type=a.get("type", ""),
                width=a.get("width", 0),
                height=a.get("height", 0),
                thumbnails=a.get("thumbnails", {}),
                extra=a,
            )
            for a in airtable_dict_rows(field_value)
            if _text(a.get("id"), 255)
        ]

    # ------------------------------------------------------------------
    # Webhooks
    # ------------------------------------------------------------------

    def create_webhook(self, base_id: str,
                       notification_url: str,
                       specification: Dict[str, Any],
                       **kwargs: Any) -> AirtableWebhook:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        notification_url = airtable_url_or_raise(
            notification_url, "notification url")
        specification = airtable_spec_or_raise(specification)
        payload: Dict[str, Any] = {
            "notificationUrl": notification_url,
            "specification": specification,
        }

        result = self._api_call(
            f"bases/{quote_segment(base_id)}/webhooks",
            data=payload,
            http_method="POST",
        )
        webhook = AirtableWebhook(
            id=result.get("id", ""),
            base_id=base_id,
            notification_url=notification_url,
            specification=specification,
            expiration_time=result.get("expirationTime", ""),
            extra=result,
        )
        if webhook.id:
            self._webhooks.append(webhook)
        return webhook

    def list_webhooks(self, base_id: str) -> List[AirtableWebhook]:
        base_id = airtable_id_or_raise(base_id, "base id")
        result = self._api_call(f"bases/{quote_segment(base_id)}/webhooks")
        webhooks_data = [
            w for w in airtable_dict_rows(result.get("webhooks"))
            if _text(w.get("id"), 255)
        ]
        webhooks = [
            AirtableWebhook(
                id=w.get("id", ""),
                base_id=base_id,
                notification_url=w.get("notificationUrl", ""),
                specification=w.get("specification", {}),
                are_notifications_enabled=w.get(
                    "areNotificationsEnabled", True
                ),
                cursor_for_next_payload=w.get("cursorForNextPayload", 1),
                expiration_time=w.get("expirationTime", ""),
                last_successful_notification_time=w.get(
                    "lastSuccessfulNotificationTime", ""
                ),
                extra=w,
            )
            for w in webhooks_data
        ]
        return webhooks

    def delete_webhook(self, base_id: str, webhook_id: str,
                       **kwargs: Any) -> bool:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        webhook_id = airtable_id_or_raise(webhook_id,
                                          "webhook id")
        self._api_call(
            f"bases/{quote_segment(base_id)}/webhooks/{quote_segment(webhook_id)}",
            http_method="DELETE",
        )
        self._webhooks = [
            w for w in self._webhooks if w.id != webhook_id
        ]
        return True

    def get_webhook_payloads(self, base_id: str,
                             webhook_id: str,
                             cursor: int = 1,
                             limit: int = 50) -> Dict[str, Any]:
        base_id = airtable_id_or_raise(base_id, "base id")
        webhook_id = airtable_id_or_raise(webhook_id,
                                          "webhook id")
        params = {
            "cursor": crm_limit_or_raise(cursor, 10 ** 9),
            "limit": crm_limit_or_raise(limit, 100),
        }
        result = self._api_call(
            f"bases/{quote_segment(base_id)}/webhooks/{quote_segment(webhook_id)}/payloads",
            params=params,
        )
        out = airtable_dict_value(result)
        out["payloads"] = airtable_dict_rows(
            result.get("payloads"))
        cursor_value = crm_int_value(result.get("cursor"))
        out["cursor"] = cursor_value if cursor_value >= 1 else 1
        out["mightHaveMore"] = airtable_bool_value(
            result.get("mightHaveMore"))
        return out

    def refresh_webhook(self, base_id: str,
                        webhook_id: str,
                        **kwargs: Any) -> AirtableWebhook:
        airtable_kwargs_or_raise(kwargs)
        base_id = airtable_id_or_raise(base_id, "base id")
        webhook_id = airtable_id_or_raise(webhook_id,
                                          "webhook id")
        result = self._api_call(
            f"bases/{quote_segment(base_id)}/webhooks/{quote_segment(webhook_id)}/refresh",
            http_method="POST",
        )
        return AirtableWebhook(
            id=webhook_id,
            base_id=base_id,
            expiration_time=result.get("expirationTime", ""),
            extra=result,
        )

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        return self._path_json_api_call(
            path, params, data, http_method,
            label="Airtable", rate_limit_retry_after=30)
