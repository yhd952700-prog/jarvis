"""
GDPR compliance module for Jarvis AI OS.

Implements GDPR (General Data Protection Regulation) compliance features
including data subject rights, consent management, data processing
records, DPIA templates, right to be forgotten workflow, data breach
notification procedures, and privacy by design checklists.
"""

from __future__ import annotations

import time
from src.common.deadline_value import derived_epoch_deadline, epoch_deadline_or_none
from src.common.expiry import epoch_expired
from src.common.grant_value import (
    consent_epoch_or_none, consent_evidence_or_none,
    consent_scope_or_none, expires_seconds_or_none,
    grant_id_or_none, grant_reason_or_none)
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar, Optional

from .breach import BreachDeadlineMixin, BreachWindowMixin
from src.common.export_value import clean_export_value
from src.common.compliance_value import (
    compliance_answer, compliance_category_key, compliance_details,
    compliance_erased_count, compliance_exact_count,
    compliance_exact_enum_list, compliance_exact_enum_list_or_empty,
    compliance_exact_enum_or_raise,
    compliance_exact_epoch, compliance_exact_id, compliance_exact_optional, compliance_exact_scope_list,
    compliance_exact_store_rows, compliance_exact_str_list,
    compliance_exact_str_list_or_empty, compliance_exact_text,
    compliance_exact_text_or_none, compliance_identity_or_none,
    compliance_risk_level, compliance_scope_key,
    compliance_stored_identity_key, exact_row_fields, exact_store_get,
    valid_enum_member,
)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class DataSubjectRight(str, Enum):
    """GDPR data subject rights."""

    ACCESS = "access"  # Right of access
    RECTIFICATION = "rectification"  # Right to rectification
    ERASURE = "erasure"  # Right to erasure (right to be forgotten)
    RESTRICTION = "restriction"  # Right to restriction of processing
    DATA_PORTABILITY = "data_portability"  # Right to data portability
    OBJECT = "object"  # Right to object
    AUTOMATED_DECISION = "automated_decision"  # Rights related to automated decision-making


class ConsentStatus(str, Enum):
    """Status of a consent record."""

    GRANTED = "granted"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    PENDING = "pending"


class ProcessingActivityType(str, Enum):
    """Types of data processing activities."""

    COLLECTION = "collection"
    STORAGE = "storage"
    PROCESSING = "processing"
    SHARING = "sharing"
    TRANSFER = "transfer"
    DELETION = "deletion"
    ANALYSIS = "analysis"
    PROFILING = "profiling"


class DataCategory(str, Enum):
    """Categories of personal data."""

    IDENTIFICATION = "identification"  # Name, ID, etc.
    CONTACT = "contact"  # Email, phone, address
    FINANCIAL = "financial"  # Payment info, bank details
    HEALTH = "health"  # Medical/health data (special category)
    BIOMETRIC = "biometric"  # Fingerprints, face data (special category)
    LOCATION = "location"  # GPS, IP-based location
    USAGE = "usage"  # Usage patterns, behavior
    SENSITIVE = "sensitive"  # Racial, political, religious (special category)


class DpiaStatus(str, Enum):
    """Status of a Data Protection Impact Assessment."""

    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REQUIRES_CONSULTATION = "requires_consultation"
    HIGH_RISK = "high_risk"


class BreachStatus(str, Enum):
    """Status of a data breach notification."""

    DETECTED = "detected"
    ASSESSING = "assessing"
    NOTIFIED = "notified"
    RESOLVED = "resolved"
    CLOSED = "closed"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class ConsentRecord:
    """Represents a user consent record."""

    consent_id: str
    user_id: str
    purpose: str  # What the consent is for
    status: ConsentStatus
    granted_at: float
    withdrawn_at: Optional[float] = None
    expires_at: Optional[float] = None
    scope: list[str] = field(default_factory=list)  # Specific data types
    method: str = "explicit"  # How consent was obtained
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    version: str = "1.0"  # Consent form version
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DataProcessingRecord:
    """Record of a data processing activity (Article 30)."""

    record_id: str
    controller: str
    processor: Optional[str]
    activity_type: ProcessingActivityType
    data_categories: list[DataCategory]
    data_subjects: list[str]  # Categories of data subjects
    purposes: list[str]
    recipients: list[str] = field(default_factory=list)
    transfers_to_third_countries: list[str] = field(default_factory=list)
    retention_period: Optional[str] = None
    security_measures: list[str] = field(default_factory=list)
    legal_basis: str = ""
    started_at: float = field(default_factory=lambda: time.time())
    ended_at: Optional[float] = None
    description: str = ""
    risk_level: str = "medium"


@dataclass
class DataSubjectRequest:
    """A request from a data subject exercising their rights."""

    request_id: str
    user_id: str
    right: DataSubjectRight
    status: str = "pending"  # pending, processing, completed, rejected
    submitted_at: float = field(default_factory=lambda: time.time())
    completed_at: Optional[float] = None
    deadline: float = 0.0  # Response deadline (1 month from submission)
    details: dict[str, Any] = field(default_factory=dict)
    response: Optional[str] = None
    rejection_reason: Optional[str] = None
    handler: Optional[str] = None  # Who is handling the request

    def __post_init__(self) -> None:
        submitted = epoch_deadline_or_none(self.submitted_at)
        self.submitted_at = submitted if submitted is not None else time.time()
        deadline = epoch_deadline_or_none(self.deadline)
        if deadline is None:
            deadline = derived_epoch_deadline(
                self.submitted_at, 30 * 24 * 60 * 60)  # 1 month
        self.deadline = deadline if deadline is not None else (
            self.submitted_at + 30 * 24 * 60 * 60)


@dataclass
class DpiaAssessment:
    """Data Protection Impact Assessment (Article 35)."""

    dpia_id: str
    project_name: str
    status: DpiaStatus
    description: str = ""
    data_categories: list[DataCategory] = field(default_factory=list)
    processing_purposes: list[str] = field(default_factory=list)
    necessity_proportionality: str = ""
    risk_assessment: dict[str, str] = field(default_factory=dict)
    mitigation_measures: list[str] = field(default_factory=list)
    data_protection_officer_consulted: bool = False
    created_at: float = field(default_factory=lambda: time.time())
    completed_at: Optional[float] = None
    assessor: Optional[str] = None
    prior_consultation_required: bool = False


@dataclass
class DataBreachRecord(BreachDeadlineMixin):
    """Personal data breach record (Article 33/34)."""

    _notification_window_seconds: ClassVar[float] = 72 * 60 * 60

    breach_id: str
    detected_at: float
    status: BreachStatus
    description: str = ""
    nature_of_breach: str = ""  # What data was involved
    categories_of_data: list[DataCategory] = field(default_factory=list)
    approx_data_subjects: int = 0  # Approximate number affected
    likely_consequences: str = ""
    measures_taken: list[str] = field(default_factory=list)
    controller_notified: bool = False
    controller_notified_at: Optional[float] = None
    supervisory_authority_notified: bool = False
    supervisory_authority_notified_at: Optional[float] = None
    subjects_notified: bool = False
    subjects_notified_at: Optional[float] = None
    notification_deadline: float = 0.0  # 72 hours from detection
    risk_level: str = "medium"  # low, medium, high


@dataclass
class PrivacyByDesignChecklist:
    """Privacy by design checklist (Article 25)."""

    checklist_id: str
    project_name: str
    items: dict[str, bool] = field(default_factory=dict)
    completed: bool = False
    last_reviewed_at: Optional[float] = None
    reviewer: Optional[str] = None


# ---------------------------------------------------------------------------
# Data Subject Rights Manager
# ---------------------------------------------------------------------------


def _required_identity(user_id: Any) -> str:
    """Data-subject identity or ValueError (gdpr-check-f):
    a namespace second identity never registers/submits."""
    uid = compliance_identity_or_none(user_id)
    if uid is None:
        raise ValueError("invalid compliance user id")
    return uid


class DataSubjectRightsManager:
    """Manages data subject rights requests under GDPR.

    Handles the full lifecycle of access, rectification, erasure,
    portability, and other data subject rights requests.
    """

    def __init__(self) -> None:
        self._requests: dict[str, DataSubjectRequest] = {}
        self._user_data: dict[str, dict[str, Any]] = {}  # user_id -> data catalog

    # ---- Request management ----

    def submit_request(
        self,
        user_id: str,
        right: DataSubjectRight,
        details: Optional[dict[str, Any]] = None,
    ) -> DataSubjectRequest:
        """Submit a new data subject rights request.

        Args:
            user_id: The data subject's ID.
            right: The right being exercised.
            details: Additional request details.

        Returns:
            The created DataSubjectRequest.
        """
        request = DataSubjectRequest(
            request_id=str(uuid.uuid4()),
            user_id=_required_identity(user_id),
            right=compliance_exact_enum_or_raise(right, DataSubjectRight, "right"),
            details=compliance_details(details),
        )
        if type(self._requests) is not dict:
            self._requests = {}
        self._requests[request.request_id] = request
        return request

    def get_request(self, request_id: str) -> Optional[DataSubjectRequest]:
        """Get a request by ID."""
        rid = compliance_exact_id(request_id)
        return exact_store_get(
            self._requests, rid, DataSubjectRequest, "request_id")

    def list_requests(
        self,
        user_id: Optional[str] = None,
        status: Optional[str] = None,
        right: Optional[DataSubjectRight] = None,
    ) -> list[DataSubjectRequest]:
        """List data subject requests with optional filters."""
        requests = compliance_exact_store_rows(
            self._requests, DataSubjectRequest, "request_id")
        if user_id is not None:
            uid = compliance_identity_or_none(user_id)
            if uid is None:
                return []
            requests = [r for r in requests
                        if compliance_stored_identity_key(
                            exact_row_fields(r, DataSubjectRequest).get("user_id")) == uid.casefold()]
        if status is not None:
            text = compliance_exact_id(status)
            if text is None:
                return []
            requests = [r for r in requests
                        if exact_row_fields(
                            r, DataSubjectRequest).get("status") == text
                        and type(exact_row_fields(
                            r, DataSubjectRequest).get("status")) is str]
        if right is not None:
            try:
                member = compliance_exact_enum_or_raise(right, DataSubjectRight, "right")
            except ValueError:
                return []
            requests = [r for r in requests if exact_row_fields(
                        r, DataSubjectRequest).get("right") is member]
        return requests

    @staticmethod
    def _submitted_ok(request: DataSubjectRequest) -> bool:
        """Future-dated (tampered) submission proves nothing yet:
        no processing/completion/rejection/overdue before it."""
        submitted = compliance_exact_epoch(exact_row_fields(
            request, DataSubjectRequest).get("submitted_at"))
        return submitted is not None and submitted <= time.time() + 300

    def process_request(self, request_id: str, handler: str) -> bool:
        """Mark a request as being processed."""
        request = self.get_request(request_id)
        if request is None or not self._submitted_ok(request) \
                or exact_row_fields(
                request, DataSubjectRequest).get("status") != "pending" \
                or type(exact_row_fields(
                    request, DataSubjectRequest).get("status")) is not str:
            return False
        try:
            text = compliance_exact_text(handler, "handler")
        except ValueError:
            return False
        request.status = "processing"
        request.handler = text
        return True

    def complete_request(
        self,
        request_id: str,
        response: str,
        data: Optional[Any] = None,
    ) -> bool:
        """Complete a data subject request.

        Args:
            request_id: The request ID.
            response: Human-readable response text.
            data: Exported data (for access/portability requests).

        Returns:
            True if the request was found and completed.
        """
        request = self.get_request(request_id)
        if request is None or not self._submitted_ok(request) \
                or type(exact_row_fields(
                request, DataSubjectRequest).get("status")) is not str \
                or exact_row_fields(
                request, DataSubjectRequest).get("status") not in (
                "pending", "processing"):
            return False
        try:
            text = compliance_exact_text(response, "response")
            exported = compliance_details(
                {"exported_data": data}).get("exported_data") \
                if data is not None else None
        except Exception:
            return False
        request.status = "completed"
        request.completed_at = time.time()
        request.response = text
        if data is not None:
            details = exact_row_fields(
                request, DataSubjectRequest).get("details")
            if type(details) is not dict:
                details = {}
                request.details = details
            details["exported_data"] = exported
        return True

    def reject_request(
        self, request_id: str, reason: str
    ) -> bool:
        """Reject a request with a reason.

        Under GDPR, requests can be rejected if they are manifestly
        unfounded or excessive.
        """
        request = self.get_request(request_id)
        if request is None or not self._submitted_ok(request) \
                or type(exact_row_fields(
                request, DataSubjectRequest).get("status")) is not str \
                or exact_row_fields(
                request, DataSubjectRequest).get("status") not in (
                "pending", "processing"):
            return False
        try:
            text = compliance_exact_text(reason, "rejection reason")
        except ValueError:
            return False
        request.status = "rejected"
        request.completed_at = time.time()
        request.rejection_reason = text
        return True

    # ---- Right-specific operations ----

    def _stored_user_keys(self, uid: str) -> list:
        """Stored keys for a canonical user id (gdpr-check-d):
        stock shadow spellings (NFD/NBSP) are the same person,
        so access/erasure never miss personal data behind a
        shadow spelling -- an empty canonical row must not
        shadow a stock row holding the data."""
        if type(self._user_data) is not dict:
            return []
        from itertools import islice

        return [key for key in islice(dict.keys(self._user_data), 100000)
                if compliance_stored_identity_key(key) == uid.casefold()]

    def _clean_user_data(self, user_id: Any) -> dict[str, Any]:
        """导出读面唯一清洗（export-check e）：存量篡改表读空、
        敏感键剥离、非 JSON 值读 None、深拷贝绝不活别名。"""
        uid = compliance_identity_or_none(user_id)
        if uid is None or type(self._user_data) is not dict:
            return {}
        merged: dict[str, Any] = {}
        for stored in self._stored_user_keys(uid):
            raw = dict.get(self._user_data, stored)
            if type(raw) is not dict:
                continue
            from itertools import islice

            for key, value in islice(dict.items(raw), 100000):
                judged_key = compliance_scope_key(key)
                if judged_key is None:
                    continue
                if judged_key not in merged \
                        and len(merged) >= 10000:
                    break
                merged[judged_key] = value
        cleaned = clean_export_value(merged)
        return cleaned if type(cleaned) is dict else {}

    def get_data_for_access(self, user_id: str) -> dict[str, Any]:
        """Compile all personal data for a data subject access request.

        Returns a structured dictionary of all data categories held
        about the user.
        """
        uid = compliance_identity_or_none(user_id)
        user_data = self._clean_user_data(user_id)
        return {
            "user_id": uid,
            "data_categories": list(user_data),
            "data": user_data,
            "generated_at": time.time(),
            "format": "json",
        }

    def export_for_portability(self, user_id: str, format: str = "json") -> dict[str, Any]:
        """Export data in a machine-readable format for portability.

        Includes data the user has provided and data derived from
        their activities.
        """
        uid = compliance_identity_or_none(user_id)
        user_data = self._clean_user_data(user_id)
        try:
            fmt = compliance_exact_optional(format, "format") or "json"
        except ValueError:
            fmt = "json"
        return {
            "user_id": uid,
            "export_format": fmt,
            "exported_at": time.time(),
            "data": user_data,
            "portable_fields": list(user_data),
        }

    def erase_data(
        self, user_id: str, scope: Optional[list[str]] = None
    ) -> dict[str, int]:
        """Erase personal data (right to be forgotten).

        Args:
            user_id: The user whose data to erase.
            scope: Specific data categories to erase. None = all.

        Returns:
            Dictionary with counts of erased items per category.
        """
        erased: dict[str, int] = {}
        uid = compliance_identity_or_none(user_id)
        if uid is None or type(self._user_data) is not dict:
            return erased
        stored_keys = self._stored_user_keys(uid)
        if not stored_keys:
            return erased
        judged_scope = compliance_exact_scope_list(scope) \
            if scope is not None else []
        if judged_scope is None:
            return erased  # garbage scope must never widen to erase-all
        from itertools import islice

        for stored_key in stored_keys:
            user_data = dict.get(self._user_data, stored_key)
            if type(user_data) is not dict:
                continue
            if judged_scope:
                for category in judged_scope:
                    # Every shadow spelling of the category erases,
                    # not only the exact stored spelling.
                    for stored_cat in list(islice(
                            dict.keys(user_data), 100000)):
                        if compliance_scope_key(stored_cat) != category:
                            continue
                        key = compliance_category_key(stored_cat)
                        count = compliance_erased_count(
                            dict.get(user_data, stored_cat))
                        if key is not None:
                            erased[key] = erased.get(key, 0) + count
                        del user_data[stored_cat]
            else:
                for category in list(islice(
                        dict.keys(user_data), 100000)):
                    key = compliance_category_key(category)
                    if key is not None:
                        erased[key] = erased.get(key, 0) + \
                            compliance_erased_count(
                                dict.get(user_data, category))
                self._user_data[stored_key] = {}

        return erased
        user_id = uid
        user_data = dict.get(self._user_data, user_id)
        if type(user_data) is not dict:
            return erased
        judged_scope = compliance_exact_scope_list(scope) \
            if scope is not None else []
        if judged_scope is None:
            return erased  # garbage scope must never widen to erase-all
        if judged_scope:
            for category in judged_scope:
                if category in user_data:
                    key = compliance_category_key(category)
                    count = compliance_erased_count(
                        dict.get(user_data, category))
                    if key is not None:
                        erased[key] = erased.get(key, 0) + count
                    del user_data[category]
        else:
            for category in list(dict.keys(user_data))[:10000]:
                key = compliance_category_key(category)
                if key is not None:
                    erased[key] = erased.get(key, 0) + \
                        compliance_erased_count(dict.get(user_data, category))
            self._user_data[user_id] = {}

        return erased

    def get_overdue_requests(self) -> list[DataSubjectRequest]:
        """Get requests that have passed their deadline."""
        now = time.time()
        out = []
        for r in compliance_exact_store_rows(
                self._requests, DataSubjectRequest, "request_id"):
            fields = exact_row_fields(r, DataSubjectRequest)
            deadline = compliance_exact_epoch(fields.get("deadline"))
            submitted = compliance_exact_epoch(fields.get("submitted_at"))
            if type(fields.get("status")) is str \
                    and fields.get("status") in ("pending", "processing") \
                    and deadline is not None and submitted is not None \
                    and submitted <= now + 300 and deadline >= submitted \
                    and epoch_expired(deadline, now=now):
                out.append(r)
        return out

    def register_user_data(self, user_id: str, data: dict[str, Any]) -> None:
        """Register user data for access/erasure operations."""
        uid = _required_identity(user_id)
        if type(data) is not dict:
            raise ValueError("invalid compliance user data")
        cleaned = clean_export_value(data)
        if type(cleaned) is not dict:
            raise ValueError("invalid compliance user data")
        if type(self._user_data) is not dict:
            self._user_data = {}
        existing = {}
        for stored in self._stored_user_keys(uid):
            raw = dict.get(self._user_data, stored)
            if type(raw) is dict:
                for key, value in list(dict.items(raw))[:100000]:
                    judged_key = compliance_scope_key(key)
                    if judged_key is not None:
                        existing.setdefault(judged_key, value)
            if stored != uid:
                del self._user_data[stored]
        self._user_data[uid] = existing
        from itertools import islice

        for key, value in islice(dict.items(cleaned), 10000):
            if key in existing or len(existing) < 10000:
                existing[key] = value


# ---------------------------------------------------------------------------
# Consent Management
# ---------------------------------------------------------------------------


class ConsentManager:
    """Manages user consent records for GDPR compliance.

    Tracks consent grants, withdrawals, and provides audit trails
    for consent transactions. Supports consent versioning and
    granular scoping.
    """

    def __init__(self) -> None:
        self._consents: dict[str, list[ConsentRecord]] = {}  # user_id -> consent history

    def _judged_rows(self, user_id: str):
        """(stored, cleaned-copy) consent rows (consent-check-c).

        Exact container/record types only: an evil dict/list
        fabricating rows or a ConsentRecord subclass whose
        property hooks fake ``granted`` / raise secrets grants
        nothing and crashes nothing.  Core fields (id, purpose,
        method, version, scope, granted_at) must judge clean or
        the row is unjudgeable; evidence fields (ip, user agent,
        metadata) clean to None/{} on the copy so secrets never
        ride history/active reads.  A garbage expiry normalizes
        to epoch 0 (expired, never active); a present-but-garbage
        withdrawn_at normalizes to granted_at so a withdrawn row
        never reads granted.  Read faces return copies only.
        """
        if type(self._consents) is not dict:
            return []
        judged = grant_id_or_none(user_id)
        if judged is None:
            return []
        rows = dict.get(self._consents, judged)
        if type(rows) is not list:
            rows = dict.get(self._consents, user_id) \
                if type(user_id) is str else None
        if type(rows) is not list:
            return []
        pairs = []
        for r in rows[:100000]:
            if type(r) is not ConsentRecord:
                continue
            f = exact_row_fields(r, ConsentRecord)
            if not valid_enum_member(f.get("status"), ConsentStatus):
                continue
            if grant_id_or_none(f.get("user_id")) != judged:
                continue
            consent_id = grant_id_or_none(f.get("consent_id"))
            purpose = grant_id_or_none(f.get("purpose"))
            method = grant_id_or_none(f.get("method"))
            version = grant_id_or_none(f.get("version"))
            granted_at = consent_epoch_or_none(f.get("granted_at"))
            scope = consent_scope_or_none(f.get("scope"))
            if consent_id is None or purpose is None \
                    or method is None or version is None \
                    or granted_at is None or scope is None:
                continue
            if f.get("expires_at") is None:
                expires_at = None
            else:
                expires_at = consent_epoch_or_none(f.get("expires_at"))
                if expires_at is None:
                    expires_at = 0.0
            if f.get("withdrawn_at") is None:
                # A withdrawn row with no withdrawal time still
                # reads withdrawn (at grant time), never granted.
                withdrawn_at = granted_at \
                    if f.get("status") is ConsentStatus.WITHDRAWN else None
            else:
                withdrawn_at = consent_epoch_or_none(f.get("withdrawn_at"))
                if withdrawn_at is None:
                    withdrawn_at = granted_at
            if withdrawn_at is not None and withdrawn_at < granted_at:
                # Withdrawal before the grant is inconsistent
                # stock; read it at grant time, never earlier
                # (consent-check-f 20261227).
                withdrawn_at = granted_at
            ip_address = consent_evidence_or_none(
                f.get("ip_address"), 128) \
                if f.get("ip_address") is not None else None
            user_agent = consent_evidence_or_none(
                f.get("user_agent"), 1024, allow_empty=True) \
                if f.get("user_agent") is not None else None
            try:
                metadata = compliance_details(f.get("metadata"))
            except ValueError:
                metadata = {}
            cleaned = ConsentRecord(
                consent_id=consent_id, user_id=judged,
                purpose=purpose, status=f.get("status"),
                granted_at=granted_at, withdrawn_at=withdrawn_at,
                expires_at=expires_at, scope=scope, method=method,
                ip_address=ip_address, user_agent=user_agent,
                version=version, metadata=metadata)
            pairs.append((r, cleaned))
            if len(pairs) >= 10000:
                break
        # One consent id is one record: duplicate stock rows
        # presented twice and double-counted active (check f);
        # the last row is the record's latest state.
        seen = {}
        for stored, cleaned in pairs:
            seen[cleaned.consent_id] = (stored, cleaned)
        return list(seen.values())

    def _rows(self, user_id: str) -> list[ConsentRecord]:
        """Cleaned consent row copies for read faces."""
        return [cleaned for _stored, cleaned
                in self._judged_rows(user_id)]

    @staticmethod
    def _is_active(record: ConsentRecord, now: float) -> bool:
        """Granted, not withdrawn, not future-dated, not expired."""
        if record.status != ConsentStatus.GRANTED:
            return False
        if record.withdrawn_at is not None:
            return False
        if record.granted_at > now + 300:
            return False
        if record.expires_at is not None \
                and record.expires_at <= record.granted_at:
            return False
        return not epoch_expired(record.expires_at, now=now)

    @classmethod
    def _active_rows(cls, rows, now: float):
        """Active rows, withdrawal-superseded grants excluded.

        An older granted row must not resurrect consent after a
        newer withdrawal for the same purpose (consent-check-f:
        stored partial withdrawal read has_consent True from the
        pre-withdrawal grant).  A re-grant after the withdrawal
        (granted_at later than withdrawn_at) is active again;
        scope accumulation across live grants is unchanged.
        """
        withdrawn = {}
        for r in rows:
            if r.withdrawn_at is not None:
                withdrawn[r.purpose] = max(
                    withdrawn.get(r.purpose, 0.0), r.withdrawn_at)
        return [r for r in rows if cls._is_active(r, now)
                and r.granted_at > withdrawn.get(r.purpose, 0.0)]

    def grant_consent(
        self,
        user_id: str,
        purpose: str,
        scope: Optional[list[str]] = None,
        method: str = "explicit",
        expires_in: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        version: str = "1.0",
    ) -> ConsentRecord:
        """Record a consent grant.

        Args:
            user_id: The user giving consent.
            purpose: What the consent is for (e.g. "marketing", "analytics").
            scope: Specific data types or features covered.
            method: How consent was obtained.
            expires_in: Optional expiration in seconds.
            ip_address: IP address at time of consent.
            user_agent: User agent at time of consent.
            version: Consent form version.

        Returns:
            The ConsentRecord.
        """
        user_id = grant_id_or_none(user_id)
        purpose = grant_id_or_none(purpose)
        judged_scope = consent_scope_or_none(scope)
        method = grant_id_or_none(method)
        version = grant_id_or_none(version)
        ip_bad = ip_address is not None and consent_evidence_or_none(
            ip_address, 128) is None
        ua_bad = user_agent is not None and consent_evidence_or_none(
            user_agent, 1024, allow_empty=True) is None
        ip_address = (consent_evidence_or_none(ip_address, 128)
                      if ip_address is not None else None)
        user_agent = (consent_evidence_or_none(
            user_agent, 1024, allow_empty=True)
            if user_agent is not None else None)
        lifetime = (expires_seconds_or_none(expires_in)
                    if expires_in is not None else None)
        if user_id is None or purpose is None or judged_scope is None \
                or method is None or version is None \
                or (expires_in is not None and lifetime is None) \
                or ip_bad or ua_bad:
            raise ValueError("consent grant shape invalid")
        now = time.time()
        record = ConsentRecord(
            consent_id=str(uuid.uuid4()),
            user_id=user_id,
            purpose=purpose,
            status=ConsentStatus.GRANTED,
            granted_at=now,
            expires_at=now + lifetime if lifetime is not None else None,
            scope=judged_scope,
            method=method,
            ip_address=ip_address,
            user_agent=user_agent,
            version=version,
        )

        # Exact containers only: an evil dict setdefault / evil
        # list __len__ must never fake a stored grant or bypass
        # the history cap (consent-check-c).
        if type(self._consents) is not dict:
            self._consents = {}
        history = self._consents.get(user_id)
        if history is None:
            history = []
            self._consents[user_id] = history
        if type(history) is not list:
            raise ValueError("consent history shape invalid")
        if len(history) >= 10000:
            raise ValueError("consent history full")
        history.append(record)
        from dataclasses import replace

        return replace(record, scope=list(record.scope),
                       metadata=dict(record.metadata))

    def withdraw_consent(
        self, user_id: str, purpose: str, reason: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """Withdraw a previously granted consent.

        Returns the updated consent record, or None if not found.
        """
        user_id = grant_id_or_none(user_id)
        purpose = grant_id_or_none(purpose)
        if user_id is None or purpose is None:
            return None
        judged_reason = grant_reason_or_none(reason) \
            if reason is not None else None
        if reason is not None and judged_reason is None:
            return None
        reason = judged_reason

        now = time.time()
        latest = None
        # One withdrawal withdraws the purpose: every granted row
        # for it, not only the newest (a second grant must not
        # keep consent alive after withdrawal).
        for stored, cleaned in self._judged_rows(user_id):
            if cleaned.purpose != purpose \
                    or cleaned.status != ConsentStatus.GRANTED:
                continue
            stored.status = ConsentStatus.WITHDRAWN
            stored.withdrawn_at = now
            metadata = dict(cleaned.metadata)
            if reason:
                metadata["withdrawal_reason"] = reason
                stored.metadata = compliance_details(metadata)
            latest = cleaned
            latest.status = ConsentStatus.WITHDRAWN
            latest.withdrawn_at = now
            latest.metadata = compliance_details(metadata)
        return latest

    def has_consent(self, user_id: str, purpose: str, scope: Optional[str] = None) -> bool:
        """Check if a user has valid consent for a purpose.

        Args:
            user_id: The user to check.
            purpose: The consent purpose.
            scope: Optional specific scope within the purpose.

        Returns:
            True if valid consent exists.
        """
        user_id = grant_id_or_none(user_id)
        purpose = grant_id_or_none(purpose)
        if user_id is None or purpose is None:
            return False
        if scope is not None:
            scope = grant_id_or_none(scope)
            if scope is None:
                return False
        now = time.time()
        for record in reversed(
                self._active_rows(self._rows(user_id), now)):
            if record.purpose != purpose:
                continue
            if scope and record.scope and scope not in record.scope:
                continue
            return True

        return False

    def get_consent_history(
        self, user_id: str, purpose: Optional[str] = None
    ) -> list[ConsentRecord]:
        """Get consent history for a user."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return []
        if purpose is not None:
            purpose = grant_id_or_none(purpose)
            if purpose is None:
                return []
        records = self._rows(user_id)
        if purpose:
            records = [r for r in records if r.purpose == purpose]
        return records

    def get_active_consents(self, user_id: str) -> list[ConsentRecord]:
        """Get all currently active consents for a user."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return []
        now = time.time()
        return self._active_rows(self._rows(user_id), now)

    def get_expired_consents(self) -> list[ConsentRecord]:
        """Get all expired consents across all users."""
        now = time.time()
        expired = []
        seen_ids = set()
        if type(self._consents) is not dict:
            return expired
        from itertools import islice

        for user_id in islice(dict.keys(self._consents), 100000):
            judged = grant_id_or_none(user_id)
            if judged is None:
                continue
            for r in self._rows(judged):
                if r.status == ConsentStatus.GRANTED \
                        and r.withdrawn_at is None \
                        and r.expires_at is not None \
                        and epoch_expired(r.expires_at, now=now):
                    if r.consent_id in seen_ids:
                        continue
                    seen_ids.add(r.consent_id)
                    expired.append(r)
                    if len(expired) >= 10000:
                        return expired
        return expired


# ---------------------------------------------------------------------------
# Data Processing Records (Article 30)
# ---------------------------------------------------------------------------


class ProcessingRecordsManager:
    """Maintains records of processing activities (Article 30 GDPR)."""

    def __init__(self) -> None:
        self._records: dict[str, DataProcessingRecord] = {}

    def add_record(
        self,
        controller: str,
        activity_type: ProcessingActivityType,
        data_categories: list[DataCategory],
        data_subjects: list[str],
        purposes: list[str],
        processor: Optional[str] = None,
        legal_basis: str = "",
        description: str = "",
    ) -> DataProcessingRecord:
        """Add a new processing activity record."""
        record = DataProcessingRecord(
            record_id=str(uuid.uuid4()),
            controller=compliance_exact_text(controller, "controller", cap=256),
            processor=(compliance_exact_optional(processor, "processor") or None)
            if processor is not None else None,
            activity_type=compliance_exact_enum_or_raise(
                activity_type, ProcessingActivityType, "activity type"),
            data_categories=compliance_exact_enum_list_or_empty(data_categories, DataCategory),
            data_subjects=compliance_exact_str_list_or_empty(data_subjects),
            purposes=compliance_exact_str_list_or_empty(purposes),
            legal_basis=compliance_exact_optional(legal_basis, "legal basis"),
            description=compliance_exact_optional(description, "description"),
        )
        if type(self._records) is not dict:
            self._records = {}
        self._records[record.record_id] = record
        return record

    def get_record(self, record_id: str) -> Optional[DataProcessingRecord]:
        """Get a processing record by ID."""
        rid = compliance_exact_id(record_id)
        return exact_store_get(
            self._records, rid, DataProcessingRecord, "record_id")

    def list_records(
        self,
        controller: Optional[str] = None,
        activity_type: Optional[ProcessingActivityType] = None,
        data_category: Optional[DataCategory] = None,
    ) -> list[DataProcessingRecord]:
        """List processing records with optional filters."""
        records = compliance_exact_store_rows(
            self._records, DataProcessingRecord, "record_id")
        if controller is not None:
            text = compliance_exact_text_or_none(controller, cap=256)
            if text is None:
                return []
            records = [r for r in records
                       if compliance_exact_text_or_none(
                           exact_row_fields(r, DataProcessingRecord).get("controller"), cap=256) == text]
        if activity_type is not None:
            try:
                member = compliance_exact_enum_or_raise(
                    activity_type, ProcessingActivityType, "activity type")
            except ValueError:
                return []
            records = [r for r in records if exact_row_fields(
                       r, DataProcessingRecord).get("activity_type") is member]
        if data_category is not None:
            try:
                cat = compliance_exact_enum_or_raise(data_category, DataCategory, "data category")
            except ValueError:
                return []
            records = [
                r for r in records
                if type(exact_row_fields(
                    r, DataProcessingRecord).get("data_categories"))
                in (list, tuple)
                and any(c is cat for c in exact_row_fields(
                    r, DataProcessingRecord)["data_categories"][:200])
            ]
        return records

    def update_record(self, record_id: str, **kwargs: Any) -> Optional[DataProcessingRecord]:
        """Update a processing record.  All known fields judge
        before any mutation; an ended record is immutable."""
        record = self.get_record(record_id)
        if record is None:
            return None
        fields = exact_row_fields(record, DataProcessingRecord)
        if fields.get("ended_at") is not None:
            return record
        judged: dict[str, Any] = {}
        for key, value in kwargs.items():
            try:
                if key == "controller":
                    judged[key] = compliance_exact_text(
                        value, "controller", cap=256)
                elif key == "processor":
                    judged[key] = (
                        compliance_exact_optional(value, "processor") or None
                    ) if value is not None else None
                elif key == "activity_type":
                    judged[key] = compliance_exact_enum_or_raise(
                        value, ProcessingActivityType, "activity type")
                elif key == "data_categories":
                    cats = compliance_exact_enum_list(value, DataCategory)
                    if cats is None:
                        continue
                    judged[key] = cats
                elif key in ("data_subjects", "purposes", "recipients",
                             "transfers_to_third_countries",
                             "security_measures"):
                    items = compliance_exact_str_list(value)
                    if items is None:
                        continue
                    judged[key] = items
                elif key == "retention_period":
                    judged[key] = (
                        compliance_exact_optional(value, "retention") or None
                    ) if value is not None else None
                elif key in ("legal_basis", "description"):
                    judged[key] = compliance_exact_optional(value, key)
                elif key == "risk_level":
                    risk = compliance_risk_level(value)
                    if risk is not None:
                        judged[key] = risk
                elif key == "ended_at":
                    epoch = compliance_exact_epoch(value)
                    started = compliance_exact_epoch(fields.get("started_at"))
                    if epoch is not None and epoch <= time.time() + 300 \
                            and (started is None or epoch >= started):
                        judged[key] = epoch
                # unknown/identity fields are ignored, never smuggled
            except ValueError:
                continue
        for key, value in judged.items():
            setattr(record, key, value)
        return record

    def end_processing(self, record_id: str) -> bool:
        """Mark a processing activity as ended."""
        record = self.get_record(record_id)
        if record is None or exact_row_fields(
                record, DataProcessingRecord).get("ended_at") is not None:
            return False
        started = compliance_exact_epoch(exact_row_fields(
            record, DataProcessingRecord).get("started_at"))
        if started is None or started > time.time() + 300:
            return False
        record.ended_at = time.time()
        return True

    def generate_article30_report(self) -> dict[str, Any]:
        """Generate an Article 30 compliance report.

        Returns a structured report suitable for regulatory review.
        """
        rows = compliance_exact_store_rows(
            self._records, DataProcessingRecord, "record_id")
        active = []
        for r in rows:
            f = exact_row_fields(r, DataProcessingRecord)
            started = compliance_exact_epoch(f.get("started_at"))
            if f.get("ended_at") is None \
                    and (started is None
                         or started <= time.time() + 300) \
                    and valid_enum_member(
                        f.get("activity_type"), ProcessingActivityType) \
                    and type(f.get("data_categories")) in (list, tuple):
                active.append((r, f))
        by_type: dict[str, int] = {}
        by_category: dict[str, int] = {}

        for r, f in active:
            type_name = f["activity_type"].value
            by_type[type_name] = by_type.get(type_name, 0) + 1
            seen_cats = set()
            for cat in f["data_categories"][:200]:
                if valid_enum_member(cat, DataCategory) \
                        and cat.value not in seen_cats:
                    seen_cats.add(cat.value)
                    by_category[cat.value] = by_category.get(cat.value, 0) + 1

        return {
            "total_records": len(rows),
            "active_records": len(active),
            "by_activity_type": by_type,
            "by_data_category": by_category,
            "records": [clean_export_value({
                "record_id": compliance_exact_id(f.get("record_id")),
                "controller": compliance_exact_text_or_none(f.get("controller"), cap=256),
                "processor": compliance_exact_text_or_none(f.get("processor"), cap=256),
                "activity_type": f["activity_type"].value,
                "data_categories": list(dict.fromkeys(
                    c.value for c in f["data_categories"][:200]
                    if valid_enum_member(c, DataCategory))),
                "data_subjects": compliance_exact_str_list_or_empty(f.get("data_subjects")),
                "purposes": compliance_exact_str_list_or_empty(f.get("purposes")),
                "recipients": compliance_exact_str_list_or_empty(f.get("recipients")),
                "transfers_to_third_countries":
                    compliance_exact_str_list_or_empty(
                        f.get("transfers_to_third_countries")),
                "retention_period": compliance_exact_text_or_none(f.get("retention_period"), cap=256),
                "security_measures": compliance_exact_str_list_or_empty(
                    f.get("security_measures")),
                "legal_basis": compliance_exact_text_or_none(f.get("legal_basis"), cap=256),
                "started_at": compliance_exact_epoch(f.get("started_at")),
                "ended_at": compliance_exact_epoch(f.get("ended_at")),
                "description": compliance_exact_text_or_none(
                    f.get("description"))
                if type(f.get("description")) is str else {},
                "risk_level": compliance_risk_level(f.get("risk_level"))
                or "medium",
            }) for r, f in active],
            "generated_at": time.time(),
        }


# ---------------------------------------------------------------------------
# DPIA Management
# ---------------------------------------------------------------------------


class DpiaManager:
    """Manages Data Protection Impact Assessments (Article 35)."""

    def __init__(self) -> None:
        self._dpias: dict[str, DpiaAssessment] = {}

    def create_dpia(
        self,
        project_name: str,
        description: str = "",
        data_categories: Optional[list[DataCategory]] = None,
        processing_purposes: Optional[list[str]] = None,
    ) -> DpiaAssessment:
        """Create a new DPIA."""
        dpia = DpiaAssessment(
            dpia_id=str(uuid.uuid4()),
            project_name=compliance_exact_text(project_name, "project name", cap=256),
            status=DpiaStatus.DRAFT,
            description=compliance_exact_optional(description, "description"),
            data_categories=compliance_exact_enum_list_or_empty(data_categories, DataCategory),
            processing_purposes=compliance_exact_str_list_or_empty(processing_purposes),
        )
        if type(self._dpias) is not dict:
            self._dpias = {}
        self._dpias[dpia.dpia_id] = dpia
        return dpia

    def get_dpia(self, dpia_id: str) -> Optional[DpiaAssessment]:
        """Get a DPIA by ID."""
        did = compliance_exact_id(dpia_id)
        return exact_store_get(self._dpias, did, DpiaAssessment, "dpia_id")

    def update_status(self, dpia_id: str, status: DpiaStatus) -> bool:
        """Update DPIA status."""
        dpia = self.get_dpia(dpia_id)
        current = exact_row_fields(dpia, DpiaAssessment).get("status") \
            if dpia is not None else None
        if dpia is None or type(current) is not DpiaStatus \
                or current is DpiaStatus.COMPLETED:
            return False
        try:
            status = compliance_exact_enum_or_raise(status, DpiaStatus, "status")
        except ValueError:
            return False
        dpia.status = status
        if status == DpiaStatus.COMPLETED:
            dpia.completed_at = time.time()
        return True

    def assess_risk(
        self,
        dpia_id: str,
        likelihood: str,
        severity: str,
        overall: str,
        notes: str = "",
    ) -> bool:
        """Record risk assessment results."""
        dpia = self.get_dpia(dpia_id)
        current = exact_row_fields(dpia, DpiaAssessment).get("status") \
            if dpia is not None else None
        if dpia is None or type(current) is not DpiaStatus \
                or current is DpiaStatus.COMPLETED:
            return False
        levels = [compliance_risk_level(v)
                  for v in (likelihood, severity, overall)]
        if any(level is None for level in levels):
            return False
        try:
            judged = {
                "likelihood": levels[0],
                "severity": levels[1],
                "overall": levels[2],
                "notes": compliance_exact_optional(notes, "notes"),
            }
        except ValueError:
            return False
        dpia.risk_assessment = judged
        return True

    def add_mitigation(self, dpia_id: str, measure: str) -> bool:
        """Add a risk mitigation measure."""
        dpia = self.get_dpia(dpia_id)
        current = exact_row_fields(dpia, DpiaAssessment).get("status") \
            if dpia is not None else None
        if dpia is None or type(current) is not DpiaStatus \
                or current is DpiaStatus.COMPLETED:
            return False
        try:
            text = compliance_exact_text(measure, "mitigation measure")
        except ValueError:
            return False
        measures = exact_row_fields(
            dpia, DpiaAssessment).get("mitigation_measures")
        if type(measures) is not list:
            measures = []
            dpia.mitigation_measures = measures
        if len(measures) >= 1000:
            return False
        measures.append(text)
        return True

    def list_dpias(
        self, status: Optional[DpiaStatus] = None
    ) -> list[DpiaAssessment]:
        """List DPIAs with optional status filter."""
        dpias = compliance_exact_store_rows(
            self._dpias, DpiaAssessment, "dpia_id")
        if status is not None:
            try:
                member = compliance_exact_enum_or_raise(status, DpiaStatus, "status")
            except ValueError:
                return []
            dpias = [d for d in dpias if exact_row_fields(
                d, DpiaAssessment).get("status") is member]
        return dpias

    def is_dpia_required(
        self,
        data_categories: list[DataCategory],
        processing_types: list[ProcessingActivityType],
        at_scale: bool = False,
        new_technology: bool = False,
        systematic_monitoring: bool = False,
        vulnerable_subjects: bool = False,
    ) -> bool:
        """Determine if a DPIA is required (Article 35(1)).

        A DPIA is required when processing is likely to result in
        high risk to the rights and freedoms of natural persons.
        """
        data_categories = compliance_exact_enum_list_or_empty(data_categories, DataCategory)
        processing_types = compliance_exact_enum_list_or_empty(
            processing_types, ProcessingActivityType)
        high_risk_indicators = 0

        # Special category data
        special_categories = {
            DataCategory.HEALTH,
            DataCategory.BIOMETRIC,
            DataCategory.SENSITIVE,
        }
        if any(c in special_categories for c in data_categories):
            high_risk_indicators += 2

        # Systematic monitoring
        if compliance_answer(systematic_monitoring) is True:
            high_risk_indicators += 2

        # Processing at large scale
        if compliance_answer(at_scale) is True:
            high_risk_indicators += 1

        # New technology
        if compliance_answer(new_technology) is True:
            high_risk_indicators += 1

        # Vulnerable data subjects
        if compliance_answer(vulnerable_subjects) is True:
            high_risk_indicators += 1

        # Profiling or automated decision-making
        if ProcessingActivityType.PROFILING in processing_types:
            high_risk_indicators += 2

        # Data matching/combining datasets
        if len(data_categories) >= 3:
            high_risk_indicators += 1

        return high_risk_indicators >= 3


# ---------------------------------------------------------------------------
# Data Breach Management
# ---------------------------------------------------------------------------


class DataBreachManager(BreachWindowMixin):
    """Manages personal data breach records and notifications (Articles 33-34)."""

    def __init__(self) -> None:
        self._breaches: dict[str, DataBreachRecord] = {}

    def record_breach(
        self,
        description: str,
        nature_of_breach: str = "",
        categories_of_data: Optional[list[DataCategory]] = None,
        approx_data_subjects: int = 0,
        detected_at: Optional[float] = None,
    ) -> DataBreachRecord:
        """Record a detected data breach."""
        detected = compliance_exact_epoch(detected_at)
        if detected is None or detected > time.time() + 300:
            detected = time.time()
        breach = DataBreachRecord(
            breach_id=str(uuid.uuid4()),
            detected_at=detected,
            status=BreachStatus.DETECTED,
            description=compliance_exact_text(description, "breach description"),
            nature_of_breach=compliance_exact_optional(
                nature_of_breach, "nature of breach"),
            categories_of_data=compliance_exact_enum_list_or_empty(
                categories_of_data, DataCategory),
            approx_data_subjects=compliance_exact_count(approx_data_subjects),
        )
        if type(self._breaches) is not dict:
            self._breaches = {}
        self._breaches[breach.breach_id] = breach
        return breach

    def get_breach(self, breach_id: str) -> Optional[DataBreachRecord]:
        """Get a breach record by ID."""
        bid = compliance_exact_id(breach_id)
        return exact_store_get(
            self._breaches, bid, DataBreachRecord, "breach_id")

    def assess_breach(
        self,
        breach_id: str,
        risk_level: str,
        likely_consequences: str,
        measures: list[str],
    ) -> bool:
        """Record breach assessment results."""
        breach = self.get_breach(breach_id)
        risk = compliance_risk_level(risk_level)
        current = exact_row_fields(breach, DataBreachRecord).get("status") \
            if breach is not None else None
        if breach is None or risk is None \
                or current not in (BreachStatus.DETECTED,
                                   BreachStatus.ASSESSING) \
                or type(current) is not BreachStatus:
            return False
        try:
            text = compliance_exact_optional(
                likely_consequences, "likely consequences")
        except ValueError:
            return False
        breach.status = BreachStatus.ASSESSING
        breach.risk_level = risk
        breach.likely_consequences = text
        taken = exact_row_fields(
            breach, DataBreachRecord).get("measures_taken")
        if type(taken) is not list:
            taken = []
            breach.measures_taken = taken
        taken.extend(
            compliance_exact_str_list_or_empty(measures)[:max(
                0, 1000 - len(taken))])
        return True

    @staticmethod
    def _notified_proven(fields: dict, flag: str, at: str) -> bool:
        """Notification is proven only by flag + a judged timestamp
        not before detection and not in the future; a flag-only
        tamper proves nothing and never hides a pending duty."""
        if fields.get(flag) is not True:
            return False
        stamp = compliance_exact_epoch(fields.get(at))
        detected = compliance_exact_epoch(fields.get("detected_at"))
        return stamp is not None and stamp <= time.time() + 300 \
            and (detected is None or stamp >= detected - 300)

    @staticmethod
    def _detected_future(fields: dict) -> bool:
        detected = compliance_exact_epoch(fields.get("detected_at"))
        return detected is not None and detected > time.time() + 300

    def notify_supervisory_authority(self, breach_id: str) -> bool:
        """Record notification to supervisory authority.

        Per Article 33, notification must be made within 72 hours
        of becoming aware of the breach, unless unlikely to result
        in risk to rights and freedoms.
        """
        breach = self.get_breach(breach_id)
        fields = exact_row_fields(breach, DataBreachRecord) \
            if breach is not None else {}
        if breach is None or type(fields.get("status")) is not BreachStatus \
                or fields.get("status") is BreachStatus.CLOSED \
                or self._detected_future(fields) \
                or self._notified_proven(
                    fields, "supervisory_authority_notified",
                    "supervisory_authority_notified_at"):
            return False
        breach.supervisory_authority_notified = True
        breach.supervisory_authority_notified_at = time.time()
        if fields.get("status") is BreachStatus.ASSESSING:
            breach.status = BreachStatus.NOTIFIED
        return True

    def notify_data_subjects(self, breach_id: str) -> bool:
        """Record notification to affected data subjects.

        Per Article 34, required when the breach is likely to result
        in high risk to the rights and freedoms of natural persons.
        """
        breach = self.get_breach(breach_id)
        fields = exact_row_fields(breach, DataBreachRecord) \
            if breach is not None else {}
        if breach is None or type(fields.get("status")) is not BreachStatus \
                or fields.get("status") is BreachStatus.CLOSED \
                or self._detected_future(fields) \
                or self._notified_proven(
                    fields, "subjects_notified", "subjects_notified_at"):
            return False
        breach.subjects_notified = True
        breach.subjects_notified_at = time.time()
        return True

    def resolve_breach(self, breach_id: str) -> bool:
        """Mark a breach as resolved."""
        breach = self.get_breach(breach_id)
        current = exact_row_fields(breach, DataBreachRecord).get("status") \
            if breach is not None else None
        if breach is None or type(current) is not BreachStatus \
                or current in (BreachStatus.RESOLVED, BreachStatus.CLOSED):
            return False
        breach.status = BreachStatus.RESOLVED
        return True

    def close_breach(self, breach_id: str) -> bool:
        """Close a breach case."""
        breach = self.get_breach(breach_id)
        current = exact_row_fields(breach, DataBreachRecord).get("status") \
            if breach is not None else None
        if breach is None or type(current) is not BreachStatus \
                or current is BreachStatus.CLOSED:
            return False
        breach.status = BreachStatus.CLOSED
        return True

    def get_pending_notifications(self) -> list[DataBreachRecord]:
        """Get breaches that may require supervisory authority notification."""
        out = []
        for b in compliance_exact_store_rows(
                self._breaches, DataBreachRecord, "breach_id"):
            f = exact_row_fields(b, DataBreachRecord)
            if not self._notified_proven(
                    f, "supervisory_authority_notified",
                    "supervisory_authority_notified_at") \
                    and not self._detected_future(f) \
                    and type(f.get("status")) is BreachStatus \
                    and f.get("status") in (BreachStatus.DETECTED,
                                            BreachStatus.ASSESSING,
                                            BreachStatus.NOTIFIED,
                                            BreachStatus.RESOLVED) \
                    and compliance_risk_level(f.get("risk_level")) in (
                        "medium", "high"):
                out.append(b)
        return out
    is_within_72h_window = BreachWindowMixin.is_within_notification_window


# ---------------------------------------------------------------------------
# Privacy by Design
# ---------------------------------------------------------------------------


class PrivacyByDesignChecker:
    """Privacy by design checklist management (Article 25)."""

    _REQUIRED_ITEMS: dict[str, str] = {
        "data_minimization": "Collect only the minimum data necessary",
        "purpose_limitation": "Specify purposes and limit processing to them",
        "transparency": "Inform data subjects about processing",
        "individual_participation": "Allow data subjects to access and control their data",
        "security_by_default": "Implement security measures by default",
        "anonymization_pseudonymization": "Use anonymization or pseudonymization where possible",
        "privacy_impact_assessment": "Conduct privacy impact assessments",
        "data_lifecycle_management": "Implement data retention and deletion policies",
        "access_control": "Implement role-based access controls",
        "encryption": "Encrypt personal data at rest and in transit",
        "audit_logging": "Log access to personal data",
        "vendor_management": "Assess and monitor third-party data processors",
        "breach_response": "Have data breach response procedures",
        "privacy_training": "Provide privacy training for staff",
        "privacy_reviews": "Conduct periodic privacy reviews",
    }

    def create_checklist(self, project_name: str) -> PrivacyByDesignChecklist:
        """Create a new privacy by design checklist for a project."""
        items = {key: False for key in self._REQUIRED_ITEMS}
        checklist = PrivacyByDesignChecklist(
            checklist_id=str(uuid.uuid4()),
            project_name=compliance_exact_text(project_name, "project name", cap=256),
            items=items,
        )
        return checklist

    def mark_item(
        self, checklist: PrivacyByDesignChecklist, item_key: str, completed: bool
    ) -> bool:
        """Mark a checklist item as completed or not."""
        if type(checklist) is not PrivacyByDesignChecklist \
                or type(getattr(checklist, "items", None)) is not dict:
            return False
        fields = exact_row_fields(checklist, PrivacyByDesignChecklist)
        if compliance_exact_id(fields.get("checklist_id")) is None \
                or compliance_exact_text_or_none(
                    fields.get("project_name"), cap=256) is None \
                or (fields.get("reviewer") is not None
                    and compliance_exact_text_or_none(
                        fields.get("reviewer"), cap=256) is None):
            return False
        if type(completed) is not bool:
            return False
        key = compliance_exact_id(item_key)
        if key is None or key not in self._REQUIRED_ITEMS:
            return False
        checklist.items[key] = completed
        checklist.completed = all(
            dict.get(checklist.items, required) is True
            for required in self._REQUIRED_ITEMS)
        checklist.last_reviewed_at = time.time()
        return True

    def get_completion_percentage(self, checklist: PrivacyByDesignChecklist) -> float:
        """Calculate checklist completion percentage."""
        if type(checklist) is not PrivacyByDesignChecklist \
                or type(getattr(checklist, "items", None)) is not dict:
            return 0.0
        completed = sum(
            1 for required in self._REQUIRED_ITEMS
            if dict.get(checklist.items, required) is True)
        return (completed / len(self._REQUIRED_ITEMS)) * 100

    def get_item_description(self, item_key: str) -> Optional[str]:
        """Get the description for a checklist item."""
        key = compliance_exact_id(item_key)
        return self._REQUIRED_ITEMS.get(key) if key else None

    def list_all_items(self) -> dict[str, str]:
        """List all required privacy by design items."""
        return dict(self._REQUIRED_ITEMS)

    def get_incomplete_items(self, checklist: PrivacyByDesignChecklist) -> list[tuple[str, str]]:
        """Get a list of incomplete checklist items with descriptions."""
        return [
            (key, desc)
            for key, desc in self._REQUIRED_ITEMS.items()
            if type(checklist) is not PrivacyByDesignChecklist
            or type(getattr(checklist, "items", None)) is not dict
            or dict.get(checklist.items, key, False) is not True
        ]
