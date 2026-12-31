"""
Salesforce Integration Adapter for Jarvis AI OS.

Provides integration with Salesforce for object CRUD (Accounts, Contacts,
Opportunities, Cases), SOQL queries, bulk operations, Chatter,
user management, and metadata interface.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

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
from src.common.bulk_value import (
    TERMINAL_JOB_STATES, bulk_close_state_or_raise, bulk_job_fields,
    bulk_job_id_or_raise, bulk_job_payload, bulk_records_or_raise,
    bulk_wait_or_raise,
)
from src.common.path_quote import quote_segment
from src.common.salesforce_value import (
    sf_amount_or_raise, sf_api_version_or_raise, sf_bool_or_raise,
    sf_count_value, sf_create_result, sf_date_or_raise, sf_dict_list,
    sf_dict_or_empty, sf_error_message, sf_feed_item_fields, sf_feed_items,
    sf_feed_params_or_raise, sf_field_list_or_none, sf_field_name_or_raise,
    sf_fields_or_raise, sf_max_pages_or_raise,
    sf_next_records_url_or_raise, sf_object_type_or_raise,
    sf_optional_id_or_none, sf_picklist_values, sf_post_payload_or_raise,
    sf_query_filter_or_raise, sf_query_result_fields, sf_record_id_or_raise,
    sf_retry_after, sf_search_term_or_raise, sf_sobject_fields,
    sf_soql_or_raise, sf_text_or_raise, sf_upsert_result, sf_user_fields,
)
from src.common.query_text import like_escape


def _escape_soql_literal(value: Any) -> str:
    """把用户输入变成可安全放进 SOQL 单引号字面量里的文本。

    SOQL 用反斜杠转义；先处理反斜杠自身，再处理引号与 LIKE 通配符，
    顺序不能颠倒（否则 ``\\'`` 会被二次解码）。
    """
    return like_escape(value).replace("'", "\\'")


class SObjectType(str, Enum):
    """Common Salesforce object types."""
    ACCOUNT = "Account"
    CONTACT = "Contact"
    OPPORTUNITY = "Opportunity"
    CASE = "Case"
    LEAD = "Lead"
    TASK = "Task"
    EVENT = "Event"
    USER = "User"
    OPPORTUNITY_LINE_ITEM = "OpportunityLineItem"
    CAMPAIGN = "Campaign"


class SalesforceCaseStatus(str, Enum):
    """Case status values."""
    NEW = "New"
    WORKING = "Working"
    ESCALATED = "Escalated"
    CLOSED = "Closed"


class OpportunityStage(str, Enum):
    """Common opportunity stages."""
    PROSPECTING = "Prospecting"
    QUALIFICATION = "Qualification"
    NEEDS_ANALYSIS = "Needs Analysis"
    VALUE_PROPOSITION = "Value Proposition"
    ID_DECISION_MAKERS = "Id. Decision Makers"
    PERCEPTION_ANALYSIS = "Perception Analysis"
    PROPOSAL_PRICE_QUOTE = "Proposal/Price Quote"
    NEGOTIATION_REVIEW = "Negotiation/Review"
    CLOSED_WON = "Closed Won"
    CLOSED_LOST = "Closed Lost"


@dataclass
class SObjectRecord:
    """Represents a generic Salesforce object record."""
    id: str
    object_type: str
    fields: Dict[str, Any] = field(default_factory=dict)
    attributes: Dict[str, Any] = field(default_factory=dict)

    def get(self, field: str, default: Any = None) -> Any:
        return self.fields.get(field, default)

    def __getitem__(self, field: str) -> Any:
        return self.fields[field]

    def __contains__(self, field: str) -> bool:
        return field in self.fields


@dataclass
class SalesforceUser:
    """Represents a Salesforce user."""
    id: str
    username: str
    name: str = ""
    email: str = ""
    profile_id: str = ""
    user_type: str = ""
    is_active: bool = True
    last_login_date: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SOQLQueryResult:
    """Result from a SOQL query."""
    records: List[SObjectRecord]
    total_size: int
    done: bool
    next_records_url: Optional[str] = None
    query_locator: Optional[str] = None


@dataclass
class BulkJob:
    """Represents a Bulk API job."""
    id: str
    object_type: str
    operation: str
    state: str = ""
    created_date: str = ""
    system_modstamp: str = ""
    number_records_processed: int = 0
    number_records_failed: int = 0
    number_records_successful: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatterFeedItem:
    """Represents a Chatter feed item (post)."""
    id: str
    feed_item_type: str
    body: str = ""
    parent_id: str = ""
    parent_type: str = ""
    created_by_id: str = ""
    created_by_name: str = ""
    created_date: str = ""
    url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


class SalesforceAdapter(BaseIntegrationAdapter):
    """
    Salesforce integration adapter for Jarvis AI OS.

    Supports Salesforce REST API v59.0 with:
    - Standard object CRUD (Accounts, Contacts, Opportunities, Cases, etc.)
    - SOQL query execution with automatic pagination
    - Bulk API 2.0 for large data operations
    - Chatter feeds and posts
    - User management and querying
    - Metadata API (describe objects, fields)
    - OAuth token-based authentication
    """

    def __init__(self, config: IntegrationConfig):
        """
        Initialize Salesforce adapter.

        Args:
            config: Integration config.
                    base_url: Salesforce instance URL
                              (e.g., https://na1.salesforce.com/)
                    access_token: OAuth access token
                    api_version: Salesforce API version (default v59.0)
        """
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        super().__init__(config)
        extra = config.extra if isinstance(config.extra, dict) else {}
        self._api_version: str = sf_api_version_or_raise(
            extra.get("api_version", "59.0"))
        self._instance_url: str = ""
        self._user_id: Optional[str] = None
        self._username: Optional[str] = None
        self._org_id: Optional[str] = None

    @property
    def _api_base(self) -> str:
        """Base URL for REST API calls."""
        base = self._instance_url or self.config.base_url
        return f"{base.rstrip('/')}/services/data/v{quote_segment(self._api_version)}/"

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """Connect to Salesforce and validate token."""
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Salesforce API...")

        try:
            # Use the identity endpoint to validate token
            # First, try to get limits info (requires valid token)
            self._api_call("GET", "limits")
            # Get user info via SOQL
            result = self.query(
                "SELECT Id, Username, Name, Email FROM User WHERE IsActive = true LIMIT 1"
            )
            if result.records:
                # This isn't the current user, just a test
                pass

            # Use identity URL from response headers if available
            # For now, set a basic connected state
            self._instance_url = self.config.base_url.rstrip("/")
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Salesforce (API v%s)", self._api_version,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Salesforce'
    _disconnect_resets = {"_user_id": None, "_username": None, "_org_id": None, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "api_version": self._api_version,
            "instance_url": self._instance_url,
            "user_id": self._user_id,
            "org_id": self._org_id,
        })

    _probe_args = ('GET', 'limits')
    _probe_key = 'ConcurrentAsyncGetReportInstances'

    # ------------------------------------------------------------------
    # Object CRUD
    # ------------------------------------------------------------------

    def get_record(self, object_type: str, record_id: str,
                   fields: Optional[List[str]] = None) -> SObjectRecord:
        """
        Get a record by ID.

        Args:
            object_type: Object type (e.g., "Account", "Contact").
            record_id: Salesforce record ID.
            fields: List of fields to retrieve (None = all).

        Returns:
            SObjectRecord with requested fields.
        """
        object_type = sf_object_type_or_raise(object_type)
        record_id = sf_record_id_or_raise(record_id)
        field_list = sf_field_list_or_none(fields)
        params: Dict[str, Any] = {}
        if field_list:
            params["fields"] = ",".join(field_list)

        data = self._api_call(
            "GET", f"sobjects/{quote_segment(object_type)}/{quote_segment(record_id)}", params=params,
        )
        return self._parse_sobject(data, object_type)

    def create_record(self, object_type: str,
                      fields: Dict[str, Any]) -> str:
        """
        Create a new record.

        Args:
            object_type: Object type name.
            fields: Field name -> value mapping.

        Returns:
            ID of the created record.
        """
        object_type = sf_object_type_or_raise(object_type)
        fields = sf_fields_or_raise(fields)
        data = self._api_call(
            "POST", f"sobjects/{quote_segment(object_type)}", json_body=fields,
        )
        ok, record_id, error_text = sf_create_result(data)
        if not ok:
            raise self._handle_error(
                f"Failed to create {object_type}: {error_text}",
            )
        return record_id

    def update_record(self, object_type: str, record_id: str,
                      fields: Dict[str, Any]) -> bool:
        """
        Update a record.

        Args:
            object_type: Object type name.
            record_id: Record ID to update.
            fields: Fields to update.

        Returns:
            True on success.
        """
        object_type = sf_object_type_or_raise(object_type)
        record_id = sf_record_id_or_raise(record_id)
        fields = sf_fields_or_raise(fields)
        return self._call_bool(
            "PATCH", f"sobjects/{quote_segment(object_type)}/{quote_segment(record_id)}",
            json_body=fields,
        )

    def delete_record(self, object_type: str, record_id: str) -> bool:
        """Delete a record. Returns True on success."""
        object_type = sf_object_type_or_raise(object_type)
        record_id = sf_record_id_or_raise(record_id)
        return self._delete_bool(f"sobjects/{quote_segment(object_type)}/{quote_segment(record_id)}")

    def upsert_record(self, object_type: str,
                      external_id_field: str,
                      external_id_value: str,
                      fields: Dict[str, Any]) -> Tuple[str, bool]:
        """
        Upsert a record using an external ID field.

        Args:
            object_type: Object type name.
            external_id_field: Name of the external ID field.
            external_id_value: Value of the external ID.
            fields: Fields to set.

        Returns:
            Tuple of (record_id, created_flag).
        """
        object_type = sf_object_type_or_raise(object_type)
        external_id_field = sf_field_name_or_raise(external_id_field)
        external_id_value = sf_record_id_or_raise(
            external_id_value, "external_id_value")
        fields = sf_fields_or_raise(fields)
        path = f"sobjects/{quote_segment(object_type)}/{quote_segment(external_id_field)}/{quote_segment(external_id_value)}"
        data = self._api_call("PATCH", path, json_body=fields)
        return sf_upsert_result(data)

    # ------------------------------------------------------------------
    # Convenience methods for common objects
    # ------------------------------------------------------------------

    def create_account(self, name: str,
                       **kwargs: Any) -> str:
        """Create an Account record."""
        if "Name" in kwargs:
            raise ValueError("Name given twice")
        fields = {"Name": sf_text_or_raise(name, "name"), **kwargs}
        return self.create_record("Account", fields)

    def get_account(self, account_id: str,
                    fields: Optional[List[str]] = None) -> SObjectRecord:
        """Get an Account by ID."""
        return self.get_record("Account", account_id, fields)

    def update_account(self, account_id: str,
                       fields: Dict[str, Any]) -> bool:
        """Update an Account."""
        return self.update_record("Account", account_id, fields)

    def create_contact(self, last_name: str,
                       account_id: Optional[str] = None,
                       **kwargs: Any) -> str:
        """Create a Contact record."""
        if {"LastName", "AccountId"} & kwargs.keys():
            raise ValueError("contact field given twice")
        fields = {"LastName": sf_text_or_raise(last_name, "last_name"),
                  **kwargs}
        account_id = sf_optional_id_or_none(account_id, "account_id")
        if account_id:
            fields["AccountId"] = account_id
        return self.create_record("Contact", fields)

    def create_opportunity(self, name: str,
                           close_date: str,
                           stage_name: str = OpportunityStage.PROSPECTING.value,
                           amount: Optional[float] = None,
                           account_id: Optional[str] = None,
                           **kwargs: Any) -> str:
        """Create an Opportunity record."""
        if {"Name", "CloseDate", "StageName", "Amount",
                "AccountId"} & kwargs.keys():
            raise ValueError("opportunity field given twice")
        fields = {
            "Name": sf_text_or_raise(name, "name"),
            "CloseDate": sf_date_or_raise(close_date),
            "StageName": sf_text_or_raise(stage_name, "stage_name"),
            **kwargs,
        }
        if amount is not None:
            fields["Amount"] = sf_amount_or_raise(amount)
        account_id = sf_optional_id_or_none(account_id, "account_id")
        if account_id:
            fields["AccountId"] = account_id
        return self.create_record("Opportunity", fields)

    def create_case(self, subject: str,
                    status: str = SalesforceCaseStatus.NEW.value,
                    contact_id: Optional[str] = None,
                    account_id: Optional[str] = None,
                    priority: str = "Medium",
                    description: str = "",
                    **kwargs: Any) -> str:
        """Create a Case record."""
        if {"Subject", "Status", "Priority", "Description",
                "ContactId", "AccountId"} & kwargs.keys():
            raise ValueError("case field given twice")
        fields = {
            "Subject": sf_text_or_raise(subject, "subject"),
            "Status": sf_text_or_raise(status, "status"),
            "Priority": sf_text_or_raise(priority, "priority"),
            "Description": sf_text_or_raise(
                description, "description", 10000)
            if description != "" else "",
            **kwargs,
        }
        contact_id = sf_optional_id_or_none(contact_id, "contact_id")
        account_id = sf_optional_id_or_none(account_id, "account_id")
        if contact_id:
            fields["ContactId"] = contact_id
        if account_id:
            fields["AccountId"] = account_id
        return self.create_record("Case", fields)

    # ------------------------------------------------------------------
    # SOQL Query
    # ------------------------------------------------------------------

    def query(self, soql: str,
              include_all: bool = False) -> SOQLQueryResult:
        """
        Execute a SOQL query.

        Args:
            soql: SOQL query string.
            include_all: If True, include deleted/archived records.

        Returns:
            SOQLQueryResult with records and pagination info.
        """
        soql = sf_soql_or_raise(soql)
        include_all = sf_bool_or_raise(include_all, "include_all")
        path = "queryAll" if include_all else "query"
        data = self._api_call("GET", path, params={"q": soql})
        return self._parse_query_result(data)

    def query_more(self, next_records_url: str) -> SOQLQueryResult:
        """
        Get next page of query results.

        Args:
            next_records_url: The nextRecordsUrl from a previous query.

        Returns:
            Next page of results.
        """
        # next_records_url 只认规范分页路径，拒穿越/外链带凭证请求
        next_records_url = sf_next_records_url_or_raise(next_records_url)
        data = self._api_call("GET", "", full_path=next_records_url)
        return self._parse_query_result(data)

    def query_all(self, soql: str,
                  max_pages: int = 100) -> List[SObjectRecord]:
        """
        Execute a query and fetch all pages of results.

        Args:
            soql: SOQL query string.
            max_pages: Maximum pages to fetch.

        Returns:
            List of all matching records.
        """
        max_pages = sf_max_pages_or_raise(max_pages)
        all_records: List[SObjectRecord] = []
        result = self.query(soql)
        all_records.extend(result.records)
        pages = 1

        while not result.done and result.next_records_url and pages < max_pages:
            result = self.query_more(result.next_records_url)
            all_records.extend(result.records)
            pages += 1

        return all_records

    def count_query(self, soql: str) -> int:
        """
        Get the count of records matching a query.

        Args:
            soql: Query string (should use COUNT()).

        Returns:
            Total count.
        """
        result = self.query(soql)
        if result.records:
            return sf_count_value(result.records[0].fields.get("expr0", 0))
        return 0

    # ------------------------------------------------------------------
    # Bulk operations
    # ------------------------------------------------------------------

    def create_bulk_job(self, object_type: str,
                        operation: str,
                        external_id_field: Optional[str] = None,
                        content_type: str = "JSON") -> BulkJob:
        """
        Create a Bulk API 2.0 job.

        Args:
            object_type: Object type.
            operation: "insert", "update", "upsert", "delete", "hardDelete".
            external_id_field: Required for upsert operations.
            content_type: "JSON" or "CSV".

        Returns:
            BulkJob object.
        """
        payload = bulk_job_payload(object_type, operation,
                                   external_id_field, content_type)

        data = self._api_call(
            "POST", "jobs/ingest", json_body=payload,
        )
        return self._parse_bulk_job(data)

    def upload_bulk_data(self, job_id: str, records: List[Dict[str, Any]]) -> bool:
        """
        Upload data to a bulk job.

        Args:
            job_id: Bulk job ID.
            records: List of record dicts.

        Returns:
            True on success.
        """
        job_id = bulk_job_id_or_raise(job_id)
        records = bulk_records_or_raise(records)
        # Each record on its own line (NDJSON format for JSON content type)
        body = "\n".join(json.dumps(r) for r in records)

        return self._call_bool(
            "PUT", f"jobs/ingest/{quote_segment(job_id)}/batches",
            raw_body=body,
            content_type="application/json",
        )

    def close_bulk_job(self, job_id: str,
                       state: str = "UploadComplete") -> BulkJob:
        """
        Close/start a bulk job by setting its state.

        Args:
            job_id: Job ID.
            state: New state ("UploadComplete" to start processing).

        Returns:
            Updated BulkJob.
        """
        job_id = bulk_job_id_or_raise(job_id)
        state = bulk_close_state_or_raise(state)
        data = self._api_call(
            "PATCH", f"jobs/ingest/{quote_segment(job_id)}",
            json_body={"state": state},
        )
        return self._parse_bulk_job(data)

    def get_bulk_job(self, job_id: str) -> BulkJob:
        """Get status of a bulk job."""
        job_id = bulk_job_id_or_raise(job_id)
        data = self._api_call("GET", f"jobs/ingest/{quote_segment(job_id)}")
        return self._parse_bulk_job(data)

    def get_bulk_job_results(self, job_id: str) -> Dict[str, Any]:
        """Get successful/failed results of a completed bulk job."""
        job_id = bulk_job_id_or_raise(job_id)
        return self._api_call("GET", f"jobs/ingest/{quote_segment(job_id)}/successfulResults")

    def bulk_insert(self, object_type: str,
                    records: List[Dict[str, Any]],
                    wait_for_completion: bool = True,
                    max_wait_seconds: int = 300) -> BulkJob:
        """
        Perform a bulk insert operation.

        Args:
            object_type: Object type name.
            records: List of record field dicts.
            wait_for_completion: Whether to wait for job to finish.
            max_wait_seconds: Max time to wait.

        Returns:
            Final BulkJob state.
        """
        wait_for_completion, max_wait_seconds = bulk_wait_or_raise(
            wait_for_completion, max_wait_seconds)
        records = bulk_records_or_raise(records)
        job = self.create_bulk_job(object_type, "insert")
        if not job.id:
            raise RuntimeError("bulk job created without id")
        if not self.upload_bulk_data(job.id, records):
            raise RuntimeError("bulk upload failed")
        job = self.close_bulk_job(job.id)

        if wait_for_completion:
            start = time.time()
            while job.state not in TERMINAL_JOB_STATES:
                if time.time() - start > max_wait_seconds:
                    break
                time.sleep(5)
                job = self.get_bulk_job(job.id)

        return job

    # ------------------------------------------------------------------
    # Chatter (Feeds/Posts)
    # ------------------------------------------------------------------

    def get_feed_items(self, feed_type: str = "news",
                       page_size: int = 20,
                       sort: str = "LastModifiedDateDesc") -> List[ChatterFeedItem]:
        """
        Get Chatter feed items.

        Args:
            feed_type: Feed type ("news", "record", "user", etc.).
            page_size: Number of items.
            sort: Sort order.

        Returns:
            List of ChatterFeedItem objects.
        """
        feed_type, page_size, sort = sf_feed_params_or_raise(
            feed_type, page_size, sort)
        params = {"pageSize": page_size, "sort": sort}
        data = self._api_call(
            "GET", f"chatter/feed-elements/{quote_segment(feed_type)}", params=params,
        )
        return [ChatterFeedItem(**item) for item in sf_feed_items(data)]

    def post_to_feed(self, parent_id: str,
                     text: str,
                     feed_type: str = "record") -> ChatterFeedItem:
        """
        Post a message to a record/user feed.

        Args:
            parent_id: ID of the record or user to post to.
            text: Post text body.
            feed_type: Type of feed ("record", "user", "group").

        Returns:
            Created feed item.
        """
        payload = sf_post_payload_or_raise(parent_id, text, feed_type)

        data = self._api_call(
            "POST", "chatter/feed-elements", json_body=payload,
        )
        return self._parse_feed_item(data)

    def post_to_record_feed(self, record_id: str, text: str) -> ChatterFeedItem:
        """Post to a record's Chatter feed."""
        return self.post_to_feed(record_id, text, feed_type="record")

    def get_record_feed(self, record_id: str,
                        page_size: int = 20) -> List[ChatterFeedItem]:
        """Get Chatter feed for a specific record."""
        record_id = sf_record_id_or_raise(record_id)
        _, page_size, _ = sf_feed_params_or_raise("record", page_size)
        data = self._api_call(
            "GET", f"chatter/feed-elements/record/{quote_segment(record_id)}",
            params={"pageSize": page_size},
        )
        return [ChatterFeedItem(**item) for item in sf_feed_items(data)]

    # ------------------------------------------------------------------
    # User management
    # ------------------------------------------------------------------

    def get_user(self, user_id: str,
                 fields: Optional[List[str]] = None) -> SalesforceUser:
        """Get a user by ID."""
        record = self.get_record("User", user_id, fields)
        return self._parse_user(record)

    def query_users(self, query_filter: str = "",
                    fields: Optional[List[str]] = None) -> List[SalesforceUser]:
        """
        Query users with optional filter.

        Args:
            query_filter: WHERE clause (without "WHERE").
            fields: Fields to retrieve.

        Returns:
            List of SalesforceUser objects.
        """
        validated = sf_field_list_or_none(fields)
        field_list = ",".join(validated) if validated else (
            "Id, Username, Name, Email, ProfileId, UserType, "
            "IsActive, LastLoginDate"
        )
        soql = f"SELECT {field_list} FROM User"
        query_filter = sf_query_filter_or_raise(query_filter)
        if query_filter:
            soql += f" WHERE {query_filter}"

        records = self.query_all(soql)
        return [self._parse_user(r) for r in records]

    def search_users(self, search_term: str,
                     fields: Optional[List[str]] = None) -> List[SalesforceUser]:
        """Search users by name or email."""
        needle = _escape_soql_literal(sf_search_term_or_raise(search_term))
        qfilter = (f"Name LIKE '%{needle}%' "
                   f"OR Username LIKE '%{needle}%' "
                   f"OR Email LIKE '%{needle}%'")
        return self.query_users(qfilter, fields)

    # ------------------------------------------------------------------
    # Metadata interface
    # ------------------------------------------------------------------

    def describe_global(self) -> List[Dict[str, Any]]:
        """List all available sObjects."""
        data = self._api_call("GET", "sobjects")
        return sf_dict_list(data, "sobjects")

    def describe_object(self, object_type: str) -> Dict[str, Any]:
        """
        Get metadata for an sObject (fields, relationships, etc.).

        Args:
            object_type: Object type name.

        Returns:
            Full describe result with fields and metadata.
        """
        object_type = sf_object_type_or_raise(object_type)
        data = self._api_call(
            "GET", f"sobjects/{quote_segment(object_type)}/describe")
        return sf_dict_or_empty(data)

    def get_object_fields(self, object_type: str) -> List[Dict[str, Any]]:
        """Get list of fields for an sObject."""
        data = self.describe_object(object_type)
        return sf_dict_list(data, "fields")

    def get_picklist_values(self, object_type: str,
                            field_name: str) -> List[Dict[str, Any]]:
        """Get picklist options for a field."""
        fields = self.get_object_fields(object_type)
        return sf_picklist_values(fields, field_name)

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    def _parse_sobject(self, data: Dict[str, Any],
                       object_type: str) -> SObjectRecord:
        return SObjectRecord(**sf_sobject_fields(data, object_type))

    def _parse_query_result(self, data: Dict[str, Any]) -> SOQLQueryResult:
        parsed = sf_query_result_fields(data)
        parsed["records"] = [SObjectRecord(**rec)
                             for rec in parsed["records"]]
        return SOQLQueryResult(**parsed)

    def _parse_bulk_job(self, data: Dict[str, Any]) -> BulkJob:
        return BulkJob(**bulk_job_fields(data))

    def _parse_feed_item(self, data: Dict[str, Any]) -> ChatterFeedItem:
        return ChatterFeedItem(**sf_feed_item_fields(data))

    def _parse_user(self, record: SObjectRecord) -> SalesforceUser:
        return SalesforceUser(**sf_user_fields(record.id, record.fields))

    # ------------------------------------------------------------------
    # Internal API helper
    # ------------------------------------------------------------------

    def _api_call(self, method: str, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  json_body: Optional[Dict[str, Any]] = None,
                  raw_body: Optional[str] = None,
                  content_type: str = "application/json",
                  full_path: Optional[str] = None,
                  _retry_count: int = 0) -> Any:
        """Make a Salesforce API call with retry."""
        return self._call_with_rate_limit_retry(
            lambda: self._make_request(
                method, path, params, json_body, raw_body,
                content_type, full_path,
            ),
            _retry_count,
        )

    def _make_request(self, method: str, path: str,
                      params: Optional[Dict[str, Any]],
                      json_body: Optional[Dict[str, Any]],
                      raw_body: Optional[str],
                      content_type: str,
                      full_path: Optional[str]) -> Any:
        """Execute a single Salesforce API request."""
        self._check_rate_limit()
        self._mark_request()

        if full_path:
            # Use the full path directly (for query_more etc.)
            if full_path.startswith("/services/data/"):
                base = self._instance_url or self.config.base_url
                url = f"{base.rstrip('/')}{full_path}"
            else:
                url = full_path
        else:
            url = f"{self._api_base}{path}"

        token = self.config.access_token or self.config.api_key or ""
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "Accept": "application/json",
            "User-Agent": "Jarvis-AI-OS",
        }

        if raw_body is not None:
            body = raw_body
        elif json_body is not None:
            body = json.dumps(json_body, allow_nan=False)
        else:
            body = ""

        self._log_request(method, url, headers, body or params)

        try:
            import urllib.request
            from urllib.parse import urlencode

            full_url = url
            if params and method == "GET":
                full_url = f"{url}?{urlencode(params)}"

            data = body.encode("utf-8") if body and method != "GET" else None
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
                retry_after = sf_retry_after(e.headers.get("Retry-After", 10))
                self._rate_limit_hits += 1
                raise RateLimitError(
                    f"Salesforce rate limited, retry after {retry_after}s",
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

            # Parse Salesforce error response
            error_msg = f"Salesforce API error {e.code}"
            try:
                error_msg = sf_error_message(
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
