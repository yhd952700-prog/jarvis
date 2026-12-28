"""
HIPAA compliance module for Jarvis AI OS.

Implements HIPAA (Health Insurance Portability and Accountability Act)
compliance features including PHI handling, access controls, audit
controls, breach notification, BAA tracking, Security Rule requirements,
and minimum necessary standard enforcement.
"""

from __future__ import annotations

import time
from src.common.expiry import epoch_expired
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar, Optional

from src.common.compliance_value import (
    compliance_danger_flag, compliance_exact_count,
    compliance_exact_enum, compliance_exact_enum_list,
    compliance_exact_epoch, compliance_exact_id,
    compliance_exact_optional, compliance_exact_str_list,
    compliance_exact_text, compliance_exact_text_dict,
    compliance_exact_rows, compliance_exact_text_or_none,
    compliance_id, compliance_metadata_or_empty,
    exact_store_get, exact_store_values,
)
from src.common.expiry_value import days_window_or_none, epoch_or_none
from src.common.grant_value import (
    consent_flag_or_none, grant_id_or_none, stored_grant_ids)

from .breach import BreachDeadlineMixin, BreachWindowMixin


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class PhiType(str, Enum):
    """Types of Protected Health Information (PHI)."""

    NAME = "name"
    SSN = "ssn"  # Social Security Number
    MEDICAL_RECORD = "medical_record"
    PRESCRIPTION = "prescription"
    DIAGNOSIS = "diagnosis"
    TREATMENT = "treatment"
    INSURANCE = "insurance"
    LAB_RESULT = "lab_result"
    IMAGING = "imaging"
    APPOINTMENT = "appointment"
    BILLING = "billing"
    GENETIC = "genetic"
    MENTAL_HEALTH = "mental_health"
    EMERGENCY_CONTACT = "emergency_contact"
    OTHER = "other"


class AccessType(str, Enum):
    """Types of PHI access."""

    VIEW = "view"
    CREATE = "create"
    MODIFY = "modify"
    DELETE = "delete"
    EXPORT = "export"
    PRINT = "print"
    TRANSFER = "transfer"
    DISCLOSURE = "disclosure"


class BaaStatus(str, Enum):
    """Status of a Business Associate Agreement."""

    PENDING = "pending"
    SIGNED = "signed"
    EXPIRED = "expired"
    TERMINATED = "terminated"
    UNDER_REVIEW = "under_review"


class BreachClassification(str, Enum):
    """HIPAA breach classification."""

    BREACH = "breach"  # Confirmed breach of unsecured PHI
    RCE_EXCEPTION = "rce_exception"  # RCE encryption safe harbor
    LOW_PROBABILITY = "low_probability"  # Low probability of compromise
    NOT_A_BREACH = "not_a_breach"  # Not considered a breach


class SecurityRuleStandard(str, Enum):
    """HIPAA Security Rule standards."""

    ACCESS_CONTROL = "access_control"
    AUDIT_CONTROLS = "audit_controls"
    INTEGRITY = "integrity"
    PERSON_OR_ENTITY_AUTHENTICATION = "authentication"
    TRANSMISSION_SECURITY = "transmission_security"
    SECURITY_MANAGEMENT = "security_management"
    ASSIGNED_SECURITY_RESPONSIBILITY = "assigned_responsibility"
    WORKFORCE_SECURITY = "workforce_security"
    INFORMATION_ACCESS_MANAGEMENT = "information_access_management"
    SECURITY_AWARENESS_AND_TRAINING = "security_training"
    SECURITY_INCIDENT_PROCEDURES = "incident_procedures"
    CONTINGENCY_PLAN = "contingency_plan"
    EVALUATION = "evaluation"
    CONTRACTS_OTHER_ARRANGEMENTS = "contracts"
    FACILITY_ACCESS_CONTROLS = "facility_access"
    WORKSTATION_USE = "workstation_use"
    WORKSTATION_SECURITY = "workstation_security"
    DEVICE_AND_MEDIA_CONTROLS = "device_controls"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class PhiAccessLog:
    """Record of PHI access for audit purposes."""

    log_id: str
    user_id: str
    phi_type: PhiType
    phi_id: str
    access_type: AccessType
    timestamp: float = field(default_factory=lambda: time.time())
    ip_address: Optional[str] = None
    purpose: str = ""  # Reason for access
    minimum_necessary_compliant: Optional[bool] = None
    authorized: bool = True
    patient_id: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PhiDataRecord:
    """Represents a PHI data record with tracking."""

    record_id: str
    phi_type: PhiType
    patient_id: str
    created_at: float = field(default_factory=lambda: time.time())
    created_by: Optional[str] = None
    last_accessed_at: Optional[float] = None
    last_accessed_by: Optional[str] = None
    last_modified_at: Optional[float] = None
    last_modified_by: Optional[str] = None
    is_encrypted_at_rest: bool = True
    is_deidentified: bool = False
    access_count: int = 0
    authorized_users: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class BusinessAssociateAgreement:
    """Represents a Business Associate Agreement (BAA)."""

    baa_id: str
    entity_name: str
    entity_type: str  # Business Associate, Subcontractor, etc.
    status: BaaStatus
    signed_date: Optional[float] = None
    effective_date: Optional[float] = None
    expiration_date: Optional[float] = None
    termination_date: Optional[float] = None
    phi_types_involved: list[PhiType] = field(default_factory=list)
    services_provided: list[str] = field(default_factory=list)
    security_requirements: list[str] = field(default_factory=list)
    breach_notification_terms: str = ""
    indemnification: bool = False
    insurance_requirements: str = ""
    contact_person: str = ""
    contact_email: str = ""
    last_audit_date: Optional[float] = None
    risk_assessment_score: Optional[float] = None
    notes: str = ""


@dataclass
class HipaaBreachRecord(BreachDeadlineMixin):
    """HIPAA breach incident record."""

    _notification_window_seconds: ClassVar[float] = 60 * 24 * 60 * 60

    breach_id: str
    detected_at: float
    classification: BreachClassification
    description: str = ""
    phi_types_affected: list[PhiType] = field(default_factory=list)
    individuals_affected: int = 0
    unsecured_phi: bool = True  # Was the PHI unsecured?
    rce_applied: bool = False  # Was RCE encryption applied?
    risk_assessment: dict[str, str] = field(default_factory=dict)
    mitigation_steps: list[str] = field(default_factory=list)
    notification_required: bool = True
    hhs_notified: bool = False
    hhs_notified_at: Optional[float] = None
    media_notification_required: bool = False  # >500 individuals in a state
    individuals_notified: bool = False
    individuals_notified_at: Optional[float] = None
    notification_deadline: float = 0.0  # 60 days from discovery
    status: str = "investigating"
    assigned_officer: Optional[str] = None


@dataclass
class MinimumNecessityEvaluation:
    """Evaluation of minimum necessary standard for a request."""

    evaluation_id: str
    requestor_id: str
    phi_type: PhiType
    purpose: str
    requested_fields: list[str] = field(default_factory=list)
    approved_fields: list[str] = field(default_factory=list)
    is_compliant: bool = True
    justification: str = ""
    evaluated_at: float = field(default_factory=lambda: time.time())
    evaluated_by: Optional[str] = None


# ---------------------------------------------------------------------------
# PHI Access Control
# ---------------------------------------------------------------------------


class PhiAccessManager:
    """Manages access to Protected Health Information.

    Enforces authorization, minimum necessary standard, and
    maintains comprehensive audit logs of all PHI access.
    """

    def __init__(self) -> None:
        self._records: dict[str, PhiDataRecord] = {}
        self._access_logs: list[PhiAccessLog] = []
        self._user_authorizations: dict[str, set[str]] = {}  # user_id -> set of phi_ids

    # ---- Access control ----

    def _record(self, phi_id: Any) -> Optional[PhiDataRecord]:
        # hipaa-check: exact store/row/identity only; an evil store
        # or subclass row never fabricates authorization.
        return exact_store_get(
            self._records, grant_id_or_none(phi_id) or "",
            PhiDataRecord, "record_id")

    def check_access(
        self,
        user_id: str,
        phi_id: str,
        access_type: AccessType,
        purpose: str = "",
    ) -> tuple[bool, Optional[str]]:
        """Check if a user is authorized to access PHI.

        Returns:
            Tuple of (is_authorized, reason_if_denied)
        """
        user_id = grant_id_or_none(user_id)
        phi_id = grant_id_or_none(phi_id)
        if user_id is None or phi_id is None \
                or type(access_type) is not AccessType:
            return False, "User not authorized to access this PHI"
        record = self._record(phi_id)
        if record is None:
            return False, "PHI record not found"

        # Check user authorization (grant-check-c: a stored
        # bare-string list is ONE user, never substring-grants).
        authorized_users = self._get_authorized_users(phi_id)
        if grant_id_or_none(record.created_by) != user_id \
                and user_id not in authorized_users \
                and user_id not in stored_grant_ids(record.authorized_users):
            return False, "User not authorized to access this PHI"

        # Check access type-specific permissions
        if access_type in (AccessType.MODIFY, AccessType.DELETE) and not self._can_modify(user_id, phi_id):
            return False, "User not authorized to modify this PHI"

        if access_type == AccessType.EXPORT and not self._can_export(user_id, phi_id):
            return False, "User not authorized to export this PHI"

        return True, None

    def record_access(
        self,
        user_id: str,
        phi_id: str,
        access_type: AccessType,
        purpose: str = "",
        ip_address: Optional[str] = None,
        minimum_necessary_compliant: Optional[bool] = None,
        authorized: bool = True,
    ) -> PhiAccessLog:
        """Record a PHI access event in the audit log."""
        # grant-check-c: garbage shapes clean to empty/denied,
        # containers never ride the audit log or crash it.
        user_id = grant_id_or_none(user_id) or ""
        phi_id = grant_id_or_none(phi_id) or ""
        if type(access_type) is not AccessType:
            access_type = AccessType.VIEW
        record = self._record(phi_id) if phi_id else None
        phi_type = record.phi_type if record and isinstance(
            record.phi_type, PhiType) else PhiType.OTHER
        patient_id = grant_id_or_none(record.patient_id) if record else None

        log_entry = PhiAccessLog(
            log_id=str(uuid.uuid4()),
            user_id=user_id,
            phi_type=phi_type,
            phi_id=phi_id,
            access_type=access_type,
            ip_address=compliance_exact_text_or_none(
                ip_address, cap=128),
            purpose=compliance_exact_text_or_none(
                purpose, cap=2000) or "",
            minimum_necessary_compliant=consent_flag_or_none(
                minimum_necessary_compliant),
            # hipaa-check-b: caller-asserted authorized never fakes
            # an authorized log; derive from the access check.
            authorized=(authorized is True and bool(user_id)
                        and bool(phi_id) and self.check_access(
                            user_id, phi_id, access_type)[0]),
            patient_id=patient_id,
        )

        if type(self._access_logs) is not list:
            self._access_logs = []
        self._access_logs.append(log_entry)
        del self._access_logs[:-10000]

        # Update record metadata only for authorized access; an
        # unauthorized attempt is audit evidence, not access.
        if record and log_entry.authorized:
            count = record.access_count
            record.access_count = (
                min(count + 1, 10_000_000)
                if type(count) is int and count >= 0 else 1)
            record.last_accessed_at = log_entry.timestamp
            record.last_accessed_by = user_id
            if access_type == AccessType.MODIFY:
                record.last_modified_at = log_entry.timestamp
                record.last_modified_by = user_id

        return log_entry

    def authorize_user(
        self, user_id: str, phi_id: str, granted_by: str
    ) -> bool:
        """Authorize a user to access a specific PHI record."""
        user_id = grant_id_or_none(user_id)
        granted_by = grant_id_or_none(granted_by)
        if user_id is None or granted_by is None:
            return False
        record = self._record(phi_id)
        if record is None:
            return False
        # hipaa-check-b: no self-authorization (creator excepted).
        if granted_by == user_id \
                and grant_id_or_none(record.created_by) != user_id:
            return False
        users = stored_grant_ids(record.authorized_users)
        if user_id not in users:
            if len(users) >= 1000:
                return False
            users.append(user_id)
        record.authorized_users = users
        return True

    def revoke_access(self, user_id: str, phi_id: str) -> bool:
        """Revoke a user's access to a PHI record."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return False
        record = self._record(phi_id)
        if record is None:
            return False
        users = stored_grant_ids(record.authorized_users)
        if user_id in users:
            users.remove(user_id)
            record.authorized_users = users
            return True
        record.authorized_users = users
        return False

    # ---- Audit controls ----

    def _judged_logs(self) -> list[PhiAccessLog]:
        """Sanitized log copies; tampered rows never ride secrets,
        containers, or live aliases back to callers."""
        out: list[PhiAccessLog] = []
        for entry in compliance_exact_rows(
                self._access_logs, PhiAccessLog):
            log_id = compliance_exact_id(entry.log_id)
            timestamp = compliance_exact_epoch(entry.timestamp)
            if log_id is None or timestamp is None:
                continue
            out.append(PhiAccessLog(
                log_id=log_id,
                user_id=grant_id_or_none(entry.user_id) or "",
                phi_type=(entry.phi_type
                          if type(entry.phi_type) is PhiType
                          else PhiType.OTHER),
                phi_id=grant_id_or_none(entry.phi_id) or "",
                access_type=(entry.access_type
                             if type(entry.access_type) is AccessType
                             else AccessType.VIEW),
                timestamp=timestamp,
                ip_address=compliance_exact_text_or_none(
                    entry.ip_address, cap=128),
                purpose=compliance_exact_text_or_none(
                    entry.purpose, cap=2000) or "",
                minimum_necessary_compliant=consent_flag_or_none(
                    entry.minimum_necessary_compliant),
                authorized=entry.authorized is True,
                patient_id=grant_id_or_none(entry.patient_id),
                metadata=compliance_metadata_or_empty(entry.metadata),
            ))
        return out

    def get_access_logs(
        self,
        user_id: Optional[str] = None,
        phi_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        access_type: Optional[AccessType] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100,
    ) -> list[PhiAccessLog]:
        """Query PHI access logs; garbage filters read empty."""
        logs = self._judged_logs()
        for value, attr in ((user_id, "user_id"), (phi_id, "phi_id"),
                            (patient_id, "patient_id")):
            if value is not None:
                judged = grant_id_or_none(value)
                if judged is None:
                    return []
                logs = [e for e in logs if getattr(e, attr) == judged]
        if access_type is not None:
            if type(access_type) is not AccessType:
                return []
            logs = [e for e in logs if e.access_type is access_type]
        for value, keep in (
                (start_time, lambda e, v: e.timestamp >= v),
                (end_time, lambda e, v: e.timestamp <= v)):
            if value is not None:
                judged_time = epoch_or_none(value)
                if judged_time is None:
                    return []
                logs = [e for e in logs if keep(e, judged_time)]
        judged_limit = limit if type(limit) is int and limit > 0 else 100
        return logs[-min(judged_limit, 10000):]

    def get_unauthorized_attempts(
        self, start_time: Optional[float] = None
    ) -> list[PhiAccessLog]:
        """Unauthorized attempts, sanitized and bounded."""
        logs = self._judged_logs()
        if start_time is not None:
            start = epoch_or_none(start_time)
            if start is None:
                return []
            logs = [e for e in logs if e.timestamp >= start]
        return [e for e in logs if e.authorized is not True]

    # ---- PHI record management ----

    def create_phi_record(
        self,
        phi_type: PhiType,
        patient_id: str,
        created_by: str,
    ) -> PhiDataRecord:
        """Create a new PHI record."""
        patient_id = grant_id_or_none(patient_id)
        created_by = grant_id_or_none(created_by)
        if not isinstance(phi_type, PhiType) \
                or patient_id is None or created_by is None:
            raise ValueError("PHI record shape invalid")
        record = PhiDataRecord(
            record_id=str(uuid.uuid4()),
            phi_type=phi_type,
            patient_id=patient_id,
            created_by=created_by,
        )
        if type(self._records) is not dict:
            self._records = {}
        if len(self._records) >= 10000:
            raise ValueError("PHI record store full")
        self._records[record.record_id] = record
        return record

    def deidentify_record(self, phi_id: str) -> bool:
        """Mark a PHI record as de-identified."""
        record = self._record(phi_id)
        if record is None:
            return False
        record.is_deidentified = True
        return True

    def _get_authorized_users(self, phi_id: str) -> set[str]:
        """Get all users authorized for a PHI record."""
        judged = grant_id_or_none(phi_id)
        if judged is None or type(self._user_authorizations) is not dict:
            return set()
        return set(stored_grant_ids(
            dict.get(self._user_authorizations, judged)))

    def _can_modify(self, user_id: str, phi_id: str) -> bool:
        """Check if a user can modify PHI (simplified)."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return False
        record = self._record(phi_id)
        if record and grant_id_or_none(record.created_by) == user_id:
            return True
        return user_id in self._get_authorized_users(phi_id)

    def _can_export(self, user_id: str, phi_id: str) -> bool:
        """Check if a user can export PHI (simplified)."""
        # Export typically requires additional authorization
        return self._can_modify(user_id, phi_id)


# ---------------------------------------------------------------------------
# Minimum Necessary Standard
# ---------------------------------------------------------------------------


class MinimumNecessityEnforcer:
    """Enforces the HIPAA Minimum Necessary Standard.

    The minimum necessary standard requires that protected health
    information used or disclosed be limited to the minimum necessary
    to accomplish the intended purpose.
    """

    def __init__(self) -> None:
        self._role_profiles: dict[str, set[PhiType]] = {}
        self._purpose_profiles: dict[str, set[PhiType]] = {}
        self._evaluations: list[MinimumNecessityEvaluation] = []
        self._init_default_profiles()

    def _init_default_profiles(self) -> None:
        """Initialize default minimum necessary profiles."""
        # Role-based profiles
        self._role_profiles["physician"] = {
            PhiType.MEDICAL_RECORD, PhiType.DIAGNOSIS, PhiType.TREATMENT,
            PhiType.PRESCRIPTION, PhiType.LAB_RESULT, PhiType.IMAGING,
            PhiType.APPOINTMENT, PhiType.NAME,
        }
        self._role_profiles["nurse"] = {
            PhiType.MEDICAL_RECORD, PhiType.TREATMENT,
            PhiType.APPOINTMENT, PhiType.NAME, PhiType.VITAL_SIGNS if hasattr(PhiType, 'VITAL_SIGNS') else PhiType.OTHER,
        }
        self._role_profiles["billing"] = {
            PhiType.BILLING, PhiType.INSURANCE,
            PhiType.NAME, PhiType.MEDICAL_RECORD,
        }
        self._role_profiles["receptionist"] = {
            PhiType.NAME, PhiType.APPOINTMENT,
            PhiType.INSURANCE, PhiType.BILLING,
            PhiType.EMERGENCY_CONTACT,
        }
        self._role_profiles["researcher"] = {
            PhiType.OTHER,  # Only de-identified data
        }

        # Purpose-based profiles
        self._purpose_profiles["treatment"] = {
            PhiType.MEDICAL_RECORD, PhiType.DIAGNOSIS, PhiType.TREATMENT,
            PhiType.PRESCRIPTION, PhiType.LAB_RESULT, PhiType.IMAGING,
            PhiType.NAME, PhiType.APPOINTMENT,
        }
        self._purpose_profiles["payment"] = {
            PhiType.BILLING, PhiType.INSURANCE,
            PhiType.NAME, PhiType.MEDICAL_RECORD,
        }
        self._purpose_profiles["healthcare_operations"] = {
            PhiType.NAME, PhiType.APPOINTMENT,
            PhiType.BILLING, PhiType.MEDICAL_RECORD,
        }

    def _profile(self, store: Any, key: Any) -> set:
        judged = compliance_exact_text_or_none(key, cap=256)
        if judged is None or type(store) is not dict:
            return set()
        stored = dict.get(store, judged)
        if type(stored) not in (set, frozenset, list, tuple):
            return set()
        return {m for m in list(stored)[:200] if type(m) is PhiType}

    def evaluate_request(
        self,
        requestor_id: str,
        role: str,
        phi_type: PhiType,
        purpose: str,
        requested_fields: list[str],
        evaluated_by: Optional[str] = None,
    ) -> MinimumNecessityEvaluation:
        """Evaluate a PHI access request (compliance-check-b judged:
        garbage role/purpose/type never compliant, never crashes,
        containers/secrets never ride the evaluation)."""
        judged_type = compliance_exact_enum(phi_type, PhiType)
        role_text = compliance_exact_text_or_none(role, cap=256) or ""
        purpose_text = compliance_exact_text_or_none(
            purpose, cap=256) or ""
        fields = compliance_exact_str_list(requested_fields) or []
        allowed = self._profile(self._role_profiles, role_text) & \
            self._profile(self._purpose_profiles, purpose_text)
        is_compliant = judged_type is not None and judged_type in allowed
        justification = ""
        if not is_compliant:
            justification = (
                "PHI type not authorized for this role and purpose. "
                f"Allowed types: {sorted(t.value for t in allowed)}"
            )
        evaluation = MinimumNecessityEvaluation(
            evaluation_id=str(uuid.uuid4()),
            requestor_id=compliance_exact_id(requestor_id) or "",
            phi_type=judged_type or PhiType.OTHER,
            purpose=purpose_text,
            requested_fields=fields,
            approved_fields=list(fields) if is_compliant else [],
            is_compliant=is_compliant,
            justification=justification,
            evaluated_by=compliance_exact_id(evaluated_by),
        )
        if type(self._evaluations) is not list:
            self._evaluations = []
        self._evaluations.append(evaluation)
        del self._evaluations[:-10000]
        return evaluation

    def add_role_profile(self, role: str, phi_types: list[PhiType]) -> None:
        """Add or update a role profile; garbage never overwrites."""
        judged = compliance_exact_text_or_none(role, cap=256)
        members = compliance_exact_enum_list(phi_types, PhiType)
        if judged is None or members is None:
            return
        if type(self._role_profiles) is not dict:
            self._role_profiles = {}
        if judged not in self._role_profiles and len(self._role_profiles) >= 1000:
            return
        self._role_profiles[judged] = set(members)

    def add_purpose_profile(self, purpose: str, phi_types: list[PhiType]) -> None:
        """Add or update a purpose profile; garbage never overwrites."""
        judged = compliance_exact_text_or_none(purpose, cap=256)
        members = compliance_exact_enum_list(phi_types, PhiType)
        if judged is None or members is None:
            return
        if type(self._purpose_profiles) is not dict:
            self._purpose_profiles = {}
        if judged not in self._purpose_profiles and len(self._purpose_profiles) >= 1000:
            return
        self._purpose_profiles[judged] = set(members)

    def get_allowed_phi_types(self, role: str, purpose: str) -> list[PhiType]:
        """Get PHI types allowed for a role + purpose combination."""
        return list(self._profile(self._role_profiles, role)
                    & self._profile(self._purpose_profiles, purpose))


# ---------------------------------------------------------------------------
# BAA Management
# ---------------------------------------------------------------------------


class BaaManager:
    """Manages Business Associate Agreements (BAAs)."""

    def __init__(self) -> None:
        self._baas: dict[str, BusinessAssociateAgreement] = {}

    def create_baa(
        self,
        entity_name: str,
        entity_type: str,
        phi_types: list[PhiType],
        services: list[str],
    ) -> BusinessAssociateAgreement:
        """Create a new BAA record (pending, shapes judged)."""
        phi = compliance_exact_enum_list(phi_types, PhiType)
        svc = compliance_exact_str_list(services)
        if phi is None or svc is None:
            raise ValueError("invalid compliance baa lists")
        baa = BusinessAssociateAgreement(
            baa_id=str(uuid.uuid4()),
            entity_name=compliance_exact_text(entity_name, "entity_name"),
            entity_type=compliance_exact_text(entity_type, "entity_type"),
            status=BaaStatus.PENDING,
            phi_types_involved=phi,
            services_provided=svc,
        )
        if type(self._baas) is not dict:
            self._baas = {}
        if len(self._baas) >= 10000:
            raise ValueError("BAA store full")
        self._baas[baa.baa_id] = baa
        return baa

    def get_baa(self, baa_id: str) -> Optional[BusinessAssociateAgreement]:
        """Get a BAA by ID; garbage id reads None, never crashes."""
        return exact_store_get(
            self._baas, compliance_exact_id(baa_id) or "",
            BusinessAssociateAgreement, "baa_id")

    def sign_baa(self, baa_id: str, effective_date: float, expiration_date: float) -> bool:
        """Mark a pending BAA signed; terminated/signed never resurrect."""
        baa = self.get_baa(baa_id)
        if baa is None or type(baa.status) is not BaaStatus \
                or baa.status not in (
                    BaaStatus.PENDING, BaaStatus.UNDER_REVIEW):
            return False
        effective = compliance_exact_epoch(effective_date)
        expiration = compliance_exact_epoch(expiration_date)
        if effective is None or expiration is None \
                or expiration <= effective \
                or expiration <= time.time():
            return False
        baa.status = BaaStatus.SIGNED
        baa.signed_date = time.time()
        baa.effective_date = effective
        baa.expiration_date = expiration
        return True

    def terminate_baa(self, baa_id: str, reason: str = "") -> bool:
        """Terminate a BAA once; garbage reason changes nothing."""
        baa = self.get_baa(baa_id)
        if baa is None or type(baa.status) is not BaaStatus \
                or baa.status is BaaStatus.TERMINATED:
            return False
        try:
            text = compliance_exact_optional(reason, "reason")
        except ValueError:
            return False
        baa.status = BaaStatus.TERMINATED
        baa.termination_date = time.time()
        if text:
            notes = baa.notes if type(baa.notes) is str else ""
            baa.notes = (notes + "\nTermination reason: " + text)[:10000]
        return True

    def _active(self, baa: BusinessAssociateAgreement, now: float) -> bool:
        effective = compliance_exact_epoch(baa.effective_date)
        expiration = compliance_exact_epoch(baa.expiration_date)
        return (baa.status is BaaStatus.SIGNED
                and effective is not None and now >= effective
                and expiration is not None
                and not epoch_expired(expiration, now=now))

    def get_active_baas(self) -> list[BusinessAssociateAgreement]:
        """Get all currently active BAAs (tampered rows skipped)."""
        now = time.time()
        return [b for b in exact_store_values(
            self._baas, BusinessAssociateAgreement)
            if self._active(b, now)]

    def get_expiring_baas(self, days: int = 30) -> list[BusinessAssociateAgreement]:
        """Get BAAs expiring within the specified number of days."""
        window = days_window_or_none(days)
        if window is None:
            return []
        now = time.time()
        cutoff = now + (window * 24 * 60 * 60)
        out = []
        for b in exact_store_values(self._baas, BusinessAssociateAgreement):
            expiration = compliance_exact_epoch(b.expiration_date)
            effective = compliance_exact_epoch(b.effective_date)
            if (b.status is BaaStatus.SIGNED
                    and effective is not None and effective <= now
                    and expiration is not None
                    and not epoch_expired(expiration, now=now)
                    and expiration <= cutoff):
                out.append(b)
        return out

    def has_baa(self, entity_name: str) -> bool:
        """Check if there's an active BAA with an entity."""
        judged = compliance_exact_text_or_none(entity_name)
        if judged is None:
            return False
        now = time.time()
        return any(
            type(b.entity_name) is str and b.entity_name == judged
            and self._active(b, now)
            for b in exact_store_values(
                self._baas, BusinessAssociateAgreement))

    def list_baas(self, status: Optional[BaaStatus] = None) -> list[BusinessAssociateAgreement]:
        """List BAAs with optional status filter (garbage reads empty)."""
        baas = exact_store_values(self._baas, BusinessAssociateAgreement)
        if status is None:
            return baas
        judged = compliance_exact_enum(status, BaaStatus)
        if judged is None:
            return []
        return [b for b in baas if b.status is judged]


# ---------------------------------------------------------------------------
# Security Rule Compliance
# ---------------------------------------------------------------------------


class SecurityRuleChecker:
    """HIPAA Security Rule compliance checker.

    Tracks compliance with the Security Rule's administrative,
    physical, and technical safeguards.
    """

    def __init__(self) -> None:
        self._controls: dict[str, dict[str, Any]] = {}
        self._init_security_rule_controls()

    def _init_security_rule_controls(self) -> None:
        """Initialize Security Rule controls with required specifications."""
        controls = {
            # Administrative Safeguards
            "security_management": {
                "standard": SecurityRuleStandard.SECURITY_MANAGEMENT.value,
                "category": "administrative",
                "required": True,
                "implementations": [
                    "risk_analysis",
                    "risk_management",
                    "sanction_policy",
                    "information_system_activity_review",
                ],
                "implemented": False,
                "evidence": [],
            },
            "assigned_security_responsibility": {
                "standard": SecurityRuleStandard.ASSIGNED_SECURITY_RESPONSIBILITY.value,
                "category": "administrative",
                "required": True,
                "implementations": ["security_officer"],
                "implemented": False,
                "evidence": [],
            },
            "workforce_security": {
                "standard": SecurityRuleStandard.WORKFORCE_SECURITY.value,
                "category": "administrative",
                "required": True,
                "implementations": [
                    "authorization_and_supervision",
                    "workforce_clearance",
                    "termination_procedures",
                ],
                "implemented": False,
                "evidence": [],
            },
            "information_access_management": {
                "standard": SecurityRuleStandard.INFORMATION_ACCESS_MANAGEMENT.value,
                "category": "administrative",
                "required": True,
                "implementations": [
                    "isolating_healthcare_roles",
                    "access_authorization",
                    "access_establishment_and_modification",
                ],
                "implemented": False,
                "evidence": [],
            },
            "security_awareness_and_training": {
                "standard": SecurityRuleStandard.SECURITY_AWARENESS_AND_TRAINING.value,
                "category": "administrative",
                "required": True,
                "implementations": [
                    "security_reminders",
                    "protection_from_malicious_software",
                    "log_in_monitoring",
                    "password_management",
                ],
                "implemented": False,
                "evidence": [],
            },
            "security_incident_procedures": {
                "standard": SecurityRuleStandard.SECURITY_INCIDENT_PROCEDURES.value,
                "category": "administrative",
                "required": True,
                "implementations": ["response_and_reporting"],
                "implemented": False,
                "evidence": [],
            },
            "contingency_plan": {
                "standard": SecurityRuleStandard.CONTINGENCY_PLAN.value,
                "category": "administrative",
                "required": True,
                "implementations": [
                    "data_backup_plan",
                    "disaster_recovery_plan",
                    "emergency_mode_operation_plan",
                    "testing_and_revision_procedures",
                    "applications_and_data_criticality_analysis",
                ],
                "implemented": False,
                "evidence": [],
            },
            "evaluation": {
                "standard": SecurityRuleStandard.EVALUATION.value,
                "category": "administrative",
                "required": True,
                "implementations": ["periodic_evaluation"],
                "implemented": False,
                "evidence": [],
            },
            "contracts": {
                "standard": SecurityRuleStandard.CONTRACTS_OTHER_ARRANGEMENTS.value,
                "category": "administrative",
                "required": True,
                "implementations": ["business_associate_contracts"],
                "implemented": False,
                "evidence": [],
            },
            # Physical Safeguards
            "facility_access_controls": {
                "standard": SecurityRuleStandard.FACILITY_ACCESS_CONTROLS.value,
                "category": "physical",
                "required": True,
                "implementations": [
                    "contingency_operations",
                    "facility_security_plan",
                    "access_control_and_validation_procedures",
                    "maintenance_records",
                ],
                "implemented": False,
                "evidence": [],
            },
            "workstation_use": {
                "standard": SecurityRuleStandard.WORKSTATION_USE.value,
                "category": "physical",
                "required": True,
                "implementations": ["workstation_use"],
                "implemented": False,
                "evidence": [],
            },
            "workstation_security": {
                "standard": SecurityRuleStandard.WORKSTATION_SECURITY.value,
                "category": "physical",
                "required": True,
                "implementations": ["physical_safeguards"],
                "implemented": False,
                "evidence": [],
            },
            "device_and_media_controls": {
                "standard": SecurityRuleStandard.DEVICE_AND_MEDIA_CONTROLS.value,
                "category": "physical",
                "required": True,
                "implementations": [
                    "disposal",
                    "media_reuse",
                    "accountability",
                    "data_backup_and_storage",
                ],
                "implemented": False,
                "evidence": [],
            },
            # Technical Safeguards
            "access_control": {
                "standard": SecurityRuleStandard.ACCESS_CONTROL.value,
                "category": "technical",
                "required": True,
                "implementations": [
                    "unique_user_identification",
                    "emergency_access_procedure",
                    "automatic_logoff",
                    "encryption_and_decryption",
                ],
                "implemented": False,
                "evidence": [],
            },
            "audit_controls": {
                "standard": SecurityRuleStandard.AUDIT_CONTROLS.value,
                "category": "technical",
                "required": True,
                "implementations": ["audit_logging"],
                "implemented": False,
                "evidence": [],
            },
            "integrity": {
                "standard": SecurityRuleStandard.INTEGRITY.value,
                "category": "technical",
                "required": True,
                "implementations": ["mechanism_to_authenticate_electronic_protected_health_information"],
                "implemented": False,
                "evidence": [],
            },
            "authentication": {
                "standard": SecurityRuleStandard.PERSON_OR_ENTITY_AUTHENTICATION.value,
                "category": "technical",
                "required": True,
                "implementations": ["verification"],
                "implemented": False,
                "evidence": [],
            },
            "transmission_security": {
                "standard": SecurityRuleStandard.TRANSMISSION_SECURITY.value,
                "category": "technical",
                "required": True,
                "implementations": [
                    "integrity_controls",
                    "encryption",
                ],
                "implemented": False,
                "evidence": [],
            },
        }

        self._controls = controls

    def _judged_controls(self) -> dict:
        """Sanitized control rows; tampered rows skipped, only exact
        True implemented, secrets/containers never ride reports."""
        if type(self._controls) is not dict:
            return {}
        out: dict = {}
        for raw_cid, control in list(dict.items(self._controls))[:1000]:
            cid = compliance_exact_id(raw_cid)
            if cid is None or cid in out or type(control) is not dict:
                continue
            category = compliance_exact_text_or_none(
                dict.get(control, "category"), cap=256)
            standard = compliance_exact_text_or_none(
                dict.get(control, "standard"), cap=256)
            if category is None or standard is None:
                continue
            raw_evidence = dict.get(control, "evidence")
            evidence = compliance_exact_str_list(raw_evidence) \
                if type(raw_evidence) in (list, tuple) else []
            raw_impl = dict.get(control, "implementations")
            implementations = compliance_exact_str_list(raw_impl) \
                if type(raw_impl) in (list, tuple) else []
            out[cid] = {
                "standard": standard,
                "category": category,
                "required": dict.get(control, "required") is True,
                "implementations": implementations or [],
                "implemented": (
                    dict.get(control, "implemented") is True
                    and bool(implementations)),
                "evidence": evidence or [],
            }
        return out

    def mark_control_implemented(
        self, control_id: str, evidence: str = "", implementation: Optional[str] = None
    ) -> bool:
        """Mark a control as implemented with evidence."""
        cid = compliance_id(control_id)
        if cid is None or type(self._controls) is not dict:
            return False
        control = dict.get(self._controls, cid)
        if type(control) is not dict:
            return False
        try:
            evidence = compliance_exact_optional(evidence, "evidence")
            impl = compliance_exact_optional(
                implementation, "implementation")
        except ValueError:
            return False
        if impl:
            raw_impl = dict.get(control, "implementations")
            known = (compliance_exact_str_list(raw_impl) or []) \
                if type(raw_impl) in (list, tuple) else []
            if impl not in known:
                return False
        control["implemented"] = True
        if evidence:
            raw = dict.get(control, "evidence")
            judged = (compliance_exact_str_list(raw) or []) \
                if type(raw) in (list, tuple) else []
            judged.append(evidence)
            control["evidence"] = judged[-200:]
        return True

    def get_compliance_status(self) -> dict[str, Any]:
        """Get overall Security Rule compliance status."""
        controls = self._judged_controls()
        total = len(controls)
        implemented = sum(1 for c in controls.values() if c["implemented"])
        by_category: dict[str, dict[str, int]] = {}
        for control in controls.values():
            cat = control["category"]
            if cat not in by_category:
                by_category[cat] = {"total": 0, "implemented": 0}
            by_category[cat]["total"] += 1
            if control["implemented"]:
                by_category[cat]["implemented"] += 1
        return {
            "total_controls": total,
            "implemented_controls": implemented,
            "compliance_percentage": (implemented / total * 100) if total else 0,
            "by_category": by_category,
            "controls": controls,
        }

    def list_controls(
        self,
        category: Optional[str] = None,
        implemented_only: bool = False,
    ) -> dict[str, dict[str, Any]]:
        """List security controls with optional filters."""
        controls = self._judged_controls()
        if category is not None:
            judged = compliance_exact_text_or_none(category, cap=256)
            if judged is None:
                return {}
            controls = {k: v for k, v in controls.items()
                        if v["category"] == judged}
        if implemented_only is True:
            controls = {k: v for k, v in controls.items()
                        if v["implemented"]}
        return controls


# ---------------------------------------------------------------------------
# HIPAA Breach Management
# ---------------------------------------------------------------------------


class HipaaBreachManager(BreachWindowMixin):
    """Manages HIPAA breach incidents and notifications.

    Per HIPAA Breach Notification Rule, breaches of unsecured PHI
    must be notified to HHS within 60 days of discovery.
    """

    def __init__(self) -> None:
        self._breaches: dict[str, HipaaBreachRecord] = {}

    def report_breach(
        self,
        description: str,
        phi_types: list[PhiType],
        individuals_affected: int,
        unsecured_phi: bool = True,
        detected_at: Optional[float] = None,
    ) -> HipaaBreachRecord:
        """Report a new potential breach (shapes judged; only exact
        False clears the unsecured danger flag)."""
        phi = compliance_exact_enum_list(phi_types, PhiType)
        if phi is None:
            raise ValueError("invalid compliance phi_types")
        if detected_at is None:
            detected = time.time()
        else:
            detected = compliance_exact_epoch(detected_at)
            if detected is None or detected > time.time() + 86400:
                raise ValueError("invalid compliance detected_at")
        unsecured = compliance_danger_flag(unsecured_phi)
        count = compliance_exact_count(individuals_affected)
        classification = (BreachClassification.BREACH if unsecured
                          else BreachClassification.RCE_EXCEPTION)
        breach = HipaaBreachRecord(
            breach_id=str(uuid.uuid4()),
            detected_at=detected,
            classification=classification,
            description=compliance_exact_text(description, "description"),
            phi_types_affected=phi,
            individuals_affected=count,
            unsecured_phi=unsecured,
            notification_required=(
                classification is BreachClassification.BREACH),
            media_notification_required=(
                classification is BreachClassification.BREACH
                and count > 500),
        )
        if type(self._breaches) is not dict:
            self._breaches = {}
        if len(self._breaches) >= 10000:
            raise ValueError("breach store full")
        self._breaches[breach.breach_id] = breach
        return breach

    def classify_breach(
        self,
        breach_id: str,
        classification: BreachClassification,
        risk_assessment: Optional[dict[str, str]] = None,
    ) -> bool:
        """Classify a breach; garbage changes nothing."""
        breach = self.get_breach(breach_id)
        judged = compliance_exact_enum(
            classification, BreachClassification)
        risk = compliance_exact_text_dict(risk_assessment)
        if breach is None or judged is None or risk is None:
            return False
        if (breach.hhs_notified is True
                or breach.individuals_notified is True) \
                and judged is not BreachClassification.BREACH:
            return False
        # hipaa-check-b: clearing the duty needs a basis -- RCE
        # only for secured/encrypted PHI, low-probability and
        # not-a-breach only with a judged risk assessment.
        if judged is BreachClassification.RCE_EXCEPTION and not (
                breach.unsecured_phi is False
                or breach.rce_applied is True):
            return False
        if judged in (BreachClassification.LOW_PROBABILITY,
                      BreachClassification.NOT_A_BREACH) and not risk:
            return False
        breach.classification = judged
        if risk:
            breach.risk_assessment = risk
        breach.notification_required = (
            judged is BreachClassification.BREACH)
        breach.media_notification_required = (
            judged is BreachClassification.BREACH
            and compliance_exact_count(breach.individuals_affected) > 500)
        return True

    def notify_hhs(self, breach_id: str) -> bool:
        """Record notification to HHS (once; never overwrites)."""
        breach = self.get_breach(breach_id)
        # hipaa-check-b: duty derives from classification, a
        # tampered notification_required flag decides nothing.
        if breach is None or breach.hhs_notified is True \
                or breach.classification is not BreachClassification.BREACH:
            return False
        breach.hhs_notified = True
        breach.hhs_notified_at = time.time()
        return True

    def notify_individuals(self, breach_id: str) -> bool:
        """Record notification to affected individuals (once)."""
        breach = self.get_breach(breach_id)
        # hipaa-check-b: duty derives from classification, a
        # tampered notification_required flag decides nothing.
        if breach is None or breach.individuals_notified is True \
                or breach.classification is not BreachClassification.BREACH:
            return False
        breach.individuals_notified = True
        breach.individuals_notified_at = time.time()
        return True

    def get_pending_notifications(self) -> list[HipaaBreachRecord]:
        """Breaches requiring notification (tampered rows skipped;
        only exact False clears the danger flag)."""
        return [
            b for b in exact_store_values(
                self._breaches, HipaaBreachRecord)
            if b.classification is BreachClassification.BREACH
            and (b.hhs_notified is not True
                 or b.individuals_notified is not True)
        ]

    def get_breach(self, breach_id: str) -> Optional[HipaaBreachRecord]:
        """Get a breach record by ID; garbage id reads None."""
        return exact_store_get(
            self._breaches, compliance_exact_id(breach_id) or "",
            HipaaBreachRecord, "breach_id")
    is_within_60day_window = BreachWindowMixin.is_within_notification_window
