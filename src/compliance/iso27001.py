"""
ISO 27001 compliance module for Jarvis AI OS.

Implements ISO/IEC 27001 compliance features including ISMS management,
Annex A controls mapping, risk assessment framework, Statement of
Applicability (SoA), internal audit tracking, corrective action tracking,
and management review records.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from src.common.compliance_value import (
    compliance_details, compliance_exact_count, compliance_exact_enum,
    compliance_exact_epoch, compliance_exact_id, compliance_exact_optional,
    compliance_exact_store_rows, compliance_exact_str_list,
    compliance_exact_text, compliance_exact_text_or_none, exact_store_get,
)

_CAP = 10000


def _opt(value: Any) -> str:
    return compliance_exact_text_or_none(value) or ""


def _exact_scale(value: Any, default: int = 3) -> int:
    if type(value) is not int:
        return default
    return min(5, max(1, value))


def _check_cap(store: Any) -> None:
    if type(store) is not dict or len(store) >= _CAP:
        raise ValueError("invalid compliance store")


def _past_epoch(value: Any) -> Optional[float]:
    """Judged epoch that is not in the future (300s tolerance)."""
    epoch = compliance_exact_epoch(value)
    if epoch is None or epoch > time.time() + 300:
        return None
    return epoch


def _clean_topics(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    out: dict = {}
    for key, item in list(dict.items(value))[:200]:
        k = compliance_exact_text_or_none(key, cap=256)
        v = compliance_exact_text_or_none(item)
        if k and v:
            out[k] = v
    return out


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class RiskLevel(str, Enum):
    """Risk assessment levels."""

    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class RiskTreatment(str, Enum):
    """Risk treatment options."""

    AVOID = "avoid"
    MITIGATE = "mitigate"
    TRANSFER = "transfer"
    ACCEPT = "accept"


class ControlImplementationStatus(str, Enum):
    """Status of Annex A control implementation."""

    NOT_APPLICABLE = "not_applicable"
    NOT_STARTED = "not_started"
    PLANNED = "planned"
    PARTIALLY_IMPLEMENTED = "partially_implemented"
    FULLY_IMPLEMENTED = "fully_implemented"
    CERTIFIED = "certified"


class AuditStatus(str, Enum):
    """Status of an internal audit."""

    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FOLLOW_UP_REQUIRED = "follow_up_required"
    CLOSED = "closed"


class CorrectiveActionStatus(str, Enum):
    """Status of a corrective action."""

    IDENTIFIED = "identified"
    ROOT_CAUSE_ANALYSIS = "root_cause_analysis"
    ACTION_PLAN = "action_plan"
    IMPLEMENTING = "implementing"
    VERIFIED = "verified"
    CLOSED = "closed"


class ManagementReviewTopic(str, Enum):
    """Topics for management review."""

    SUITABILITY = "suitability"
    ADEQUACY = "adequacy"
    EFFECTIVENESS = "effectiveness"
    RISK_ASSESSMENT = "risk_assessment"
    OBJECTIVES = "objectives"
    RESOURCES = "resources"
    IMPROVEMENTS = "improvements"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class AnnexAControl:
    """ISO 27001 Annex A control."""

    control_id: str  # e.g., "A.5.1"
    title: str
    clause: str  # Annex A clause reference
    description: str
    category: str  # Control category
    status: ControlImplementationStatus = ControlImplementationStatus.NOT_STARTED
    applicable: bool = True
    justification: str = ""  # For SoA: why applicable or not
    implementation_method: str = ""
    evidence: list[str] = field(default_factory=list)
    last_reviewed_at: Optional[float] = None
    owner: Optional[str] = None
    risk_treatment: RiskTreatment = RiskTreatment.MITIGATE


@dataclass
class Risk:
    """Represents an identified risk."""

    risk_id: str
    description: str
    asset: str
    threat: str
    vulnerability: str
    likelihood: int = 3  # 1-5 scale
    impact: int = 3  # 1-5 scale
    risk_level: RiskLevel = RiskLevel.MEDIUM
    treatment: RiskTreatment = RiskTreatment.MITIGATE
    controls: list[str] = field(default_factory=list)  # Control IDs
    owner: Optional[str] = None
    identified_at: float = field(default_factory=lambda: time.time())
    last_assessed_at: Optional[float] = None
    residual_risk_level: Optional[RiskLevel] = None
    acceptance_justification: str = ""
    status: str = "open"  # open, treated, accepted, closed
    notes: str = ""


@dataclass
class RiskAssessment:
    """A risk assessment cycle."""

    assessment_id: str
    title: str
    description: str
    start_date: float = field(default_factory=lambda: time.time())
    end_date: Optional[float] = None
    methodology: str = ""
    scope: str = ""
    assessor: Optional[str] = None
    risks: list[str] = field(default_factory=list)  # risk IDs
    status: str = "in_progress"
    summary: str = ""


@dataclass
class StatementOfApplicability:
    """Statement of Applicability (SoA) - required by ISO 27001."""

    soa_id: str
    version: str = "1.0"
    created_at: float = field(default_factory=lambda: time.time())
    last_updated_at: Optional[float] = None
    approved_by: Optional[str] = None
    approved_at: Optional[float] = None
    total_controls: int = 0
    applicable_controls: int = 0
    not_applicable_controls: int = 0
    fully_implemented: int = 0
    partially_implemented: int = 0
    not_started: int = 0
    planned_controls: int = 0
    certified_controls: int = 0


@dataclass
class InternalAudit:
    """Represents an internal ISO 27001 audit."""

    audit_id: str
    title: str
    start_date: float
    end_date: float
    audit_type: str = "internal"  # internal, external, surveillance
    lead_auditor: str = ""
    auditors: list[str] = field(default_factory=list)
    scope: str = ""
    status: AuditStatus = AuditStatus.PLANNED
    findings: list[dict[str, str]] = field(default_factory=list)
    nonconformities: int = 0
    major_nonconformities: int = 0
    minor_nonconformities: int = 0
    observations: int = 0
    report_location: str = ""
    follow_up_date: Optional[float] = None


@dataclass
class CorrectiveAction:
    """Corrective and preventive action (CAPA)."""

    action_id: str
    title: str
    description: str
    source: str = ""  # Audit, incident, management review, etc.
    root_cause: str = ""
    action_plan: list[str] = field(default_factory=list)
    status: CorrectiveActionStatus = CorrectiveActionStatus.IDENTIFIED
    owner: Optional[str] = None
    identified_at: float = field(default_factory=lambda: time.time())
    due_date: Optional[float] = None
    completed_at: Optional[float] = None
    verified_at: Optional[float] = None
    effectiveness_verified: bool = False
    related_risk_ids: list[str] = field(default_factory=list)
    related_control_ids: list[str] = field(default_factory=list)


@dataclass
class ManagementReview:
    """Top management review record."""

    review_id: str
    title: str
    review_date: float = field(default_factory=lambda: time.time())
    attendees: list[str] = field(default_factory=list)
    topics: dict[str, str] = field(default_factory=dict)
    decisions: list[str] = field(default_factory=list)
    action_items: list[str] = field(default_factory=list)
    minutes_location: str = ""
    next_review_date: Optional[float] = None
    completed_at: Optional[float] = None


# ---------------------------------------------------------------------------
# Annex A Controls Framework
# ---------------------------------------------------------------------------


class AnnexAFramework:
    """ISO 27001 Annex A controls framework.

    Contains the 14 control categories from Annex A of ISO/IEC 27001:2022.
    """

    def __init__(self) -> None:
        self._controls: dict[str, AnnexAControl] = {}
        self._canonical: dict[str, tuple] = {}
        self._init_controls()

    def _init_controls(self) -> None:
        """Initialize Annex A controls (representative sample of all 93 controls)."""

        # A.5: Information Security Policies
        self._add_control("A.5.1", "Information Security Policy", "A.5",
                          "Management direction for information security.",
                          "Policies", ["Policy document", "Management approval", "Regular review"])

        self._add_control("A.5.2", "Information Security Policies Review", "A.5",
                          "Policies are reviewed at planned intervals.",
                          "Policies", ["Review schedule", "Update process"])

        # A.6: Organization of Information Security
        self._add_control("A.6.1", "Information Security Roles and Responsibilities", "A.6",
                          "Information security responsibilities are defined.",
                          "Organization", ["Roles defined", "Responsibilities assigned"])

        self._add_control("A.6.2", "Segregation of Duties", "A.6",
                          "Conflicting duties and areas of responsibility are segregated.",
                          "Organization", ["SOD matrix", "Role design"])

        # A.7: Human Resource Security
        self._add_control("A.7.1", "Screening", "A.7",
                          "Background verification checks on all candidates.",
                          "HR Security", ["Background checks", "Reference verification"])

        self._add_control("A.7.2", "Terms and Conditions of Employment", "A.7",
                          "Employees agree to relevant information security terms.",
                          "HR Security", ["Employment contracts", "Confidentiality agreements"])

        self._add_control("A.7.3", "Information Security Awareness, Education and Training", "A.7",
                          "All employees receive security awareness training.",
                          "HR Security", ["Training program", "Awareness campaigns"])

        # A.8: Asset Management
        self._add_control("A.8.1", "Inventory of Assets", "A.8",
                          "Assets associated with information and information processing are identified.",
                          "Asset Management", ["Asset inventory", "Asset ownership"])

        self._add_control("A.8.2", "Classification of Information", "A.8",
                          "Information is classified in terms of legal requirements and business impact.",
                          "Asset Management", ["Classification scheme", "Labeling procedures"])

        # A.9: Access Control
        self._add_control("A.9.1", "Business Requirement of Access Control", "A.9",
                          "Access control policy is defined and reviewed.",
                          "Access Control", ["Access policy", "Business needs"])

        self._add_control("A.9.2", "User Access Provisioning", "A.9",
                          "A formal user access provisioning process is implemented.",
                          "Access Control", ["Provisioning process", "Approval workflow"])

        self._add_control("A.9.3", "Privileged Access Rights", "A.9",
                          "Allocation and use of privileged access rights is controlled.",
                          "Access Control", ["Privilege management", "Least privilege"])

        self._add_control("A.9.4", "Review of User Access Rights", "A.9",
                          "Asset owners review user access rights at regular intervals.",
                          "Access Control", ["Periodic reviews", "Access recertification"])

        self._add_control("A.9.5", "Authentication of Users", "A.9",
                          "All users are required to authenticate before accessing systems.",
                          "Access Control", ["Password policy", "MFA", "Authentication methods"])

        # A.10: Cryptography
        self._add_control("A.10.1", "Policy on the Use of Cryptographic Controls", "A.10",
                          "A policy on the use of cryptographic controls is developed.",
                          "Cryptography", ["Cryptography policy", "Key management"])

        self._add_control("A.10.2", "Key Management", "A.10",
                          "A key management policy and system is implemented.",
                          "Cryptography", ["Key lifecycle", "Secure storage"])

        # A.11: Physical and Environmental Security
        self._add_control("A.11.1", "Physical Security Perimeter", "A.11",
                          "Security perimeters are used to protect areas containing sensitive information.",
                          "Physical Security", ["Perimeter security", "Access control"])

        self._add_control("A.11.2", "Equipment Security", "A.11",
                          "Equipment is sited and protected to reduce environmental threats.",
                          "Physical Security", ["Equipment placement", "Protection measures"])

        # A.12: Operations Security
        self._add_control("A.12.1", "Operational Procedures and Responsibilities", "A.12",
                          "Operating procedures for information processing facilities are documented.",
                          "Operations", ["Runbooks", "Change management"])

        self._add_control("A.12.2", "Protection Against Malware", "A.12",
                          "Detection, prevention, and recovery controls to protect against malware.",
                          "Operations", ["Anti-malware", "Detection tools"])

        self._add_control("A.12.3", "Backup", "A.12",
                          "Backup copies of information are taken and tested regularly.",
                          "Operations", ["Backup policy", "Restore testing"])

        self._add_control("A.12.4", "Logging and Monitoring", "A.12",
                          "Event logs are recorded and monitored.",
                          "Operations", ["Audit logging", "Log review"])

        self._add_control("A.12.5", "Control of Operational Software", "A.12",
                          "Installation of software on operational systems is controlled.",
                          "Operations", ["Change management", "Approval process"])

        # A.13: Communications Security
        self._add_control("A.13.1", "Network Security Management", "A.13",
                          "Networks are managed and controlled to protect information.",
                          "Communications", ["Network security", "Segmentation"])

        self._add_control("A.13.2", "Information Transfer", "A.13",
                          "Information transfer policies and procedures are in place.",
                          "Communications", ["Secure transfer", "Encryption in transit"])

        # A.14: System Acquisition, Development and Maintenance
        self._add_control("A.14.1", "Security Requirements of Information Systems", "A.14",
                          "Security requirements are identified and agreed for each system.",
                          "Development", ["Secure SDLC", "Security requirements"])

        self._add_control("A.14.2", "Security in Development and Support Processes", "A.14",
                          "Security is embedded in the development lifecycle.",
                          "Development", ["Secure coding", "Security testing"])

        self._add_control("A.14.3", "Test Data", "A.14",
                          "Test data must be selected carefully and protected.",
                          "Development", ["Data masking", "Test environment security"])

        # A.15: Supplier Relationships
        self._add_control("A.15.1", "Information Security in Supplier Relationships", "A.15",
                          "Information security risks from suppliers are addressed.",
                          "Supplier", ["Vendor assessment", "Contracts"])

        self._add_control("A.15.2", "Supplier Service Delivery Management", "A.15",
                          "Suppliers are monitored and reviewed.",
                          "Supplier", ["Supplier monitoring", "Audits"])

        # A.16: Information Security Incident Management
        self._add_control("A.16.1", "Management of Information Security Incidents", "A.16",
                          "A consistent approach to incident management is in place.",
                          "Incident", ["Incident response", "Escalation procedures"])

        self._add_control("A.16.2", "Reporting Information Security Events", "A.16",
                          "Events and weaknesses are reported through appropriate channels.",
                          "Incident", ["Reporting mechanism", "Incident classification"])

        self._add_control("A.16.3", "Learning from Information Security Incidents", "A.16",
                          "Lessons learned from incidents are used to improve controls.",
                          "Incident", ["Post-incident review", "Continuous improvement"])

        # A.17: Business Continuity Management
        self._add_control("A.17.1", "Information Security Continuity", "A.17",
                          "Information security continuity is embedded in business continuity.",
                          "BCM", ["BCP", "Security in BC plans"])

        self._add_control("A.17.2", "Redundancies", "A.17",
                          "Redundancies of information processing facilities are implemented.",
                          "BCM", ["High availability", "Disaster recovery"])

        # A.18: Compliance
        self._add_control("A.18.1", "Identification of Applicable Legislation", "A.18",
                          "All relevant legislative and regulatory requirements are identified.",
                          "Compliance", ["Legal register", "Compliance review"])

        self._add_control("A.18.2", "Intellectual Property Rights", "A.18",
                          "Procedures to ensure compliance with IPR legislation.",
                          "Compliance", ["License management", "IPR policy"])

        self._add_control("A.18.3", "Protection of Records", "A.18",
                          "Records are protected from loss, destruction, and falsification.",
                          "Compliance", ["Record retention", "Archive management"])

    def _add_control(
        self,
        control_id: str,
        title: str,
        clause: str,
        description: str,
        category: str,
        evidence: list[str],
    ) -> None:
        """Add a control to the framework (canonical registry)."""
        self._canonical[control_id] = (
            title, clause, description, category, list(evidence))
        self._controls[control_id] = AnnexAControl(
            control_id=control_id,
            title=title,
            clause=clause,
            description=description,
            category=category,
            evidence=list(evidence),
        )

    def _canonical_map(self) -> dict:
        # Module template only; instance _canonical tamper never rides.
        return _CANONICAL_TEMPLATE

    def _clean_control(self, row: Any) -> Optional[AnnexAControl]:
        """Canonical controls only; tampered fields judged in place,
        canonical title/clause/description/category restored, garbage
        applicable reads applicable (never hides a control)."""
        if type(row) is not AnnexAControl:
            return None
        canonical = self._canonical_map().get(row.control_id) \
            if type(row.control_id) is str else None
        if canonical is None:
            return None
        title, clause, description, category, evidence = canonical
        row.title, row.clause = title, clause
        row.description, row.category = description, category
        row.status = row.status if type(
            row.status) is ControlImplementationStatus else (
            ControlImplementationStatus.NOT_STARTED)
        row.applicable = row.applicable if type(
            row.applicable) is bool else True
        row.justification = _opt(row.justification)
        if row.applicable is False and not row.justification:
            # Exclusion without justification never hides a control.
            row.applicable = True
            row.status = ControlImplementationStatus.NOT_STARTED
        if row.applicable is False:
            row.status = ControlImplementationStatus.NOT_APPLICABLE
        elif row.status is ControlImplementationStatus.NOT_APPLICABLE:
            row.applicable = False
        row.implementation_method = _opt(row.implementation_method)
        judged_evidence = compliance_exact_str_list(row.evidence)
        row.evidence = judged_evidence if judged_evidence else list(evidence)
        row.last_reviewed_at = _past_epoch(row.last_reviewed_at)
        row.owner = compliance_exact_text_or_none(row.owner)
        row.risk_treatment = row.risk_treatment if type(
            row.risk_treatment) is RiskTreatment else RiskTreatment.MITIGATE
        return row

    def _rows(self) -> list[AnnexAControl]:
        # Denominator fixed to canonical set: deleted/tampered rows
        # read not_started applicable, never shrink the SoA.
        rows = compliance_exact_store_rows(
            getattr(self, "_controls", None), AnnexAControl, "control_id")
        present = {}
        for row in rows:
            cleaned = self._clean_control(row)
            if cleaned is not None:
                present[cleaned.control_id] = cleaned
        out = []
        for cid, canonical in _CANONICAL_TEMPLATE.items():
            if cid in present:
                out.append(present[cid])
            else:
                title, clause, description, category, evidence = canonical
                out.append(AnnexAControl(
                    control_id=cid, title=title, clause=clause,
                    description=description, category=category,
                    evidence=list(evidence)))
        return out

    def _row(self, control_id: Any) -> Optional[AnnexAControl]:
        cid = compliance_exact_id(control_id)
        if cid is None or cid not in _CANONICAL_TEMPLATE:
            return None
        store = getattr(self, "_controls", None)
        row = exact_store_get(store, cid, AnnexAControl, "control_id")
        if row is not None:
            return self._clean_control(row)
        if type(store) is not dict:
            return None
        title, clause, description, category, evidence = (
            _CANONICAL_TEMPLATE[cid])
        row = AnnexAControl(
            control_id=cid, title=title, clause=clause,
            description=description, category=category,
            evidence=list(evidence))
        store[cid] = row
        return row

    def get_control(self, control_id: str) -> Optional[AnnexAControl]:
        """Get a judged canonical control by ID."""
        return self._row(control_id)

    def list_controls(
        self,
        category: Optional[str] = None,
        status: Optional[ControlImplementationStatus] = None,
        applicable_only: bool = False,
    ) -> list[AnnexAControl]:
        """List judged canonical controls with optional filters."""
        controls = self._rows()
        if category is not None:
            cat = compliance_exact_text_or_none(category, cap=256)
            if cat is None:
                return []
            controls = [c for c in controls if c.category == cat]
        if status is not None:
            member = compliance_exact_enum(
                status, ControlImplementationStatus)
            if member is None:
                return []
            controls = [c for c in controls if c.status is member]
        if applicable_only is True:
            controls = [c for c in controls if c.applicable is True]
        return controls

    def update_status(
        self, control_id: str, status: ControlImplementationStatus,
        method: str = ""
    ) -> bool:
        """Update a canonical control's implementation status."""
        control = self._row(control_id)
        member = compliance_exact_enum(status, ControlImplementationStatus)
        if control is None or member is None:
            return False
        try:
            text = compliance_exact_optional(method, "method")
        except ValueError:
            return False
        if member is ControlImplementationStatus.NOT_APPLICABLE \
                and not text:
            # Excluding a control requires a justification (method).
            return False
        if member is ControlImplementationStatus.CERTIFIED and \
                control.status is not (
                    ControlImplementationStatus.FULLY_IMPLEMENTED):
            return False
        control.status = member
        if member is ControlImplementationStatus.NOT_APPLICABLE:
            control.justification = text
        control.applicable = (
            member is not ControlImplementationStatus.NOT_APPLICABLE)
        if text:
            control.implementation_method = text
        control.last_reviewed_at = time.time()
        return True

    def set_applicability(
        self, control_id: str, applicable: bool, justification: str
    ) -> bool:
        """Set whether a control is applicable (for SoA); excluding a
        control requires a judged justification."""
        control = self._row(control_id)
        if control is None or type(applicable) is not bool:
            return False
        try:
            text = compliance_exact_optional(justification, "justification")
        except ValueError:
            return False
        if applicable is False and not text:
            return False
        control.applicable = applicable
        if text or applicable is False:
            control.justification = text
        if applicable is False:
            control.status = ControlImplementationStatus.NOT_APPLICABLE
        elif control.status is ControlImplementationStatus.NOT_APPLICABLE:
            control.status = ControlImplementationStatus.NOT_STARTED
        return True


_CANONICAL_TEMPLATE: dict = {
    cid: (title, clause, description, category, list(evidence))
    for cid, (title, clause, description, category, evidence)
    in AnnexAFramework()._canonical.items()}


# ---------------------------------------------------------------------------
# Risk Assessment Framework
# ---------------------------------------------------------------------------


class RiskAssessmentManager:
    """Manages the ISO 27001 risk assessment process.

    Implements a qualitative risk assessment methodology with
    likelihood-impact matrix and risk treatment options.
    """

    # Risk level matrix: likelihood x impact
    _RISK_MATRIX: dict[tuple[int, int], RiskLevel] = {
        (1, 1): RiskLevel.VERY_LOW,
        (1, 2): RiskLevel.VERY_LOW,
        (1, 3): RiskLevel.LOW,
        (1, 4): RiskLevel.LOW,
        (1, 5): RiskLevel.MEDIUM,
        (2, 1): RiskLevel.VERY_LOW,
        (2, 2): RiskLevel.LOW,
        (2, 3): RiskLevel.LOW,
        (2, 4): RiskLevel.MEDIUM,
        (2, 5): RiskLevel.MEDIUM,
        (3, 1): RiskLevel.LOW,
        (3, 2): RiskLevel.LOW,
        (3, 3): RiskLevel.MEDIUM,
        (3, 4): RiskLevel.HIGH,
        (3, 5): RiskLevel.HIGH,
        (4, 1): RiskLevel.MEDIUM,
        (4, 2): RiskLevel.MEDIUM,
        (4, 3): RiskLevel.HIGH,
        (4, 4): RiskLevel.HIGH,
        (4, 5): RiskLevel.VERY_HIGH,
        (5, 1): RiskLevel.MEDIUM,
        (5, 2): RiskLevel.HIGH,
        (5, 3): RiskLevel.HIGH,
        (5, 4): RiskLevel.VERY_HIGH,
        (5, 5): RiskLevel.VERY_HIGH,
    }

    def __init__(self) -> None:
        self._risks: dict[str, Risk] = {}
        self._assessments: dict[str, RiskAssessment] = {}

    def _clean_risk(self, row: Any) -> Optional[Risk]:
        """Judged in place: secret/garbage fields cleaned, level
        recomputed from scale, garbage status reads open."""
        if type(row) is not Risk:
            return None
        row.description = _opt(row.description)
        row.asset = _opt(row.asset)
        row.threat = _opt(row.threat)
        row.vulnerability = _opt(row.vulnerability)
        row.likelihood = _exact_scale(row.likelihood)
        row.impact = _exact_scale(row.impact)
        row.risk_level = self._calculate_risk_level(
            row.likelihood, row.impact)
        row.treatment = row.treatment if type(
            row.treatment) is RiskTreatment else RiskTreatment.MITIGATE
        controls = compliance_exact_str_list(row.controls)
        row.controls = [c for c in controls if c in _CANONICAL_TEMPLATE] \
            if controls is not None else []
        row.owner = compliance_exact_text_or_none(row.owner)
        row.identified_at = _past_epoch(row.identified_at) or 0.0
        row.last_assessed_at = _past_epoch(row.last_assessed_at)
        row.residual_risk_level = row.residual_risk_level if type(
            row.residual_risk_level) is RiskLevel else None
        if row.residual_risk_level is not None and (
                list(RiskLevel).index(row.residual_risk_level)
                > list(RiskLevel).index(row.risk_level)):
            row.residual_risk_level = None
        row.acceptance_justification = _opt(row.acceptance_justification)
        if compliance_exact_text_or_none(row.status) not in (
                "open", "treated", "accepted", "closed"):
            row.status = "open"
        if row.status == "accepted" and not row.acceptance_justification:
            row.status = "open"
        row.notes = _opt(row.notes)
        return row

    def _clean_assessment(self, row: Any) -> Optional[RiskAssessment]:
        if type(row) is not RiskAssessment:
            return None
        row.title = _opt(row.title)
        row.description = _opt(row.description)
        row.start_date = compliance_exact_epoch(row.start_date) or 0.0
        row.end_date = _past_epoch(row.end_date)
        row.methodology = _opt(row.methodology)
        row.scope = _opt(row.scope)
        row.assessor = compliance_exact_text_or_none(row.assessor)
        risks = compliance_exact_str_list(row.risks)
        store = getattr(self, "_risks", None)
        row.risks = [r for r in risks if exact_store_get(
            store, r, Risk, "risk_id") is not None] \
            if risks is not None else []
        if compliance_exact_text_or_none(row.status) not in (
                "in_progress", "completed"):
            row.status = "in_progress"
        row.summary = _opt(row.summary)
        if row.status == "completed" and (
                row.end_date is None or not row.summary):
            row.status = "in_progress"
            row.end_date = None
        return row

    def _risk_row(self, risk_id: Any) -> Optional[Risk]:
        rid = compliance_exact_id(risk_id)
        if rid is None:
            return None
        row = exact_store_get(
            getattr(self, "_risks", None), rid, Risk, "risk_id")
        return self._clean_risk(row) if row is not None else None

    def identify_risk(
        self,
        description: str,
        asset: str,
        threat: str,
        vulnerability: str,
        likelihood: int = 3,
        impact: int = 3,
        owner: Optional[str] = None,
    ) -> Risk:
        """Identify and register a new judged risk (bounded store)."""
        _check_cap(getattr(self, "_risks", None))
        likelihood = _exact_scale(likelihood)
        impact = _exact_scale(impact)
        risk = Risk(
            risk_id=str(uuid.uuid4()),
            description=compliance_exact_text(description, "risk description"),
            asset=compliance_exact_text(asset, "asset"),
            threat=compliance_exact_text(threat, "threat"),
            vulnerability=compliance_exact_text(vulnerability, "vulnerability"),
            likelihood=likelihood,
            impact=impact,
            risk_level=self._calculate_risk_level(likelihood, impact),
            owner=(compliance_exact_optional(owner, "owner") or None)
            if owner is not None else None,
        )
        self._risks[risk.risk_id] = risk
        return risk

    def assess_risk(
        self, risk_id: str, likelihood: int, impact: int
    ) -> Optional[Risk]:
        """Reassess an open risk; closed risks never resurrect."""
        risk = self._risk_row(risk_id)
        if risk is None or risk.status in ("closed", "accepted"):
            return None
        risk.likelihood = _exact_scale(likelihood)
        risk.impact = _exact_scale(impact)
        risk.risk_level = self._calculate_risk_level(
            risk.likelihood, risk.impact)
        risk.last_assessed_at = time.time()
        return risk

    def set_treatment(
        self,
        risk_id: str,
        treatment: RiskTreatment,
        controls: Optional[list[str]] = None,
        justification: str = "",
    ) -> Optional[Risk]:
        """Set treatment on an open risk; garbage never overwrites."""
        risk = self._risk_row(risk_id)
        member = compliance_exact_enum(treatment, RiskTreatment)
        if risk is None or risk.status in ("closed", "accepted") \
                or member is None:
            return None
        try:
            text = compliance_exact_optional(justification, "justification")
        except ValueError:
            return None
        if member is RiskTreatment.ACCEPT and not text:
            return None
        judged_controls = None
        if controls is not None:
            raw_controls = compliance_exact_str_list(controls)
            if raw_controls is None:
                return None
            judged_controls = [c for c in raw_controls
                               if c in _CANONICAL_TEMPLATE]
            if raw_controls and not judged_controls:
                return None
        risk.treatment = member
        if judged_controls is not None:
            risk.controls = judged_controls
        if text:
            risk.acceptance_justification = text
        if member is RiskTreatment.ACCEPT:
            risk.status = "accepted"
        return risk

    def set_residual_risk(self, risk_id: str, level: RiskLevel) -> Optional[Risk]:
        """Set residual level on an open risk."""
        risk = self._risk_row(risk_id)
        member = compliance_exact_enum(level, RiskLevel)
        if risk is None or risk.status in ("closed", "accepted") \
                or member is None:
            return None
        if list(RiskLevel).index(member) > list(RiskLevel).index(
                risk.risk_level):
            return None
        risk.residual_risk_level = member
        return risk

    def get_risk(self, risk_id: str) -> Optional[Risk]:
        """Get a judged risk by ID (identity must match store key)."""
        return self._risk_row(risk_id)

    def list_risks(
        self,
        level: Optional[RiskLevel] = None,
        treatment: Optional[RiskTreatment] = None,
        status: Optional[str] = None,
    ) -> list[Risk]:
        """List judged risks with optional filters."""
        rows = compliance_exact_store_rows(
            getattr(self, "_risks", None), Risk, "risk_id")
        risks = [r for r in (self._clean_risk(x) for x in rows)
                 if r is not None]
        for value, enum_cls, attr in (
            (level, RiskLevel, "risk_level"),
            (treatment, RiskTreatment, "treatment"),
        ):
            if value is not None:
                member = compliance_exact_enum(value, enum_cls)
                if member is None:
                    return []
                risks = [r for r in risks if getattr(r, attr) is member]
        if status is not None:
            text = compliance_exact_text_or_none(status)
            if text is None:
                return []
            risks = [r for r in risks if r.status == text]
        return risks

    def create_assessment(
        self,
        title: str,
        description: str = "",
        methodology: str = "",
        scope: str = "",
        assessor: str = "",
    ) -> RiskAssessment:
        """Create a judged risk assessment cycle (bounded store)."""
        _check_cap(getattr(self, "_assessments", None))
        assessment = RiskAssessment(
            assessment_id=str(uuid.uuid4()),
            title=compliance_exact_text(title, "assessment title"),
            description=compliance_exact_optional(description, "description"),
            methodology=compliance_exact_optional(methodology, "methodology"),
            scope=compliance_exact_optional(scope, "scope"),
            assessor=compliance_exact_optional(assessor, "assessor") or None,
        )
        self._assessments[assessment.assessment_id] = assessment
        return assessment

    def close_assessment(self, assessment_id: str, summary: str) -> bool:
        """Close once; a completed assessment never overwrites."""
        aid = compliance_exact_id(assessment_id)
        if aid is None:
            return False
        row = exact_store_get(
            getattr(self, "_assessments", None), aid, RiskAssessment,
            "assessment_id")
        assessment = self._clean_assessment(row) if row is not None else None
        if assessment is None or assessment.status == "completed" \
                or assessment.end_date is not None:
            return False
        try:
            text = compliance_exact_optional(summary, "summary")
        except ValueError:
            return False
        if not text:
            return False
        assessment.end_date = time.time()
        assessment.status = "completed"
        assessment.summary = text
        return True

    def _calculate_risk_level(self, likelihood: int, impact: int) -> RiskLevel:
        """Calculate risk level from judged likelihood and impact."""
        return self._RISK_MATRIX.get(
            (_exact_scale(likelihood), _exact_scale(impact)),
            RiskLevel.MEDIUM)

    def get_risk_summary(self) -> dict[str, Any]:
        """Summary over judged rows only; counts reconcile to total."""
        risks = self.list_risks()
        by_level: dict[str, int] = {}
        by_treatment: dict[str, int] = {}
        for risk in risks:
            by_level[risk.risk_level.value] = (
                by_level.get(risk.risk_level.value, 0) + 1)
            by_treatment[risk.treatment.value] = (
                by_treatment.get(risk.treatment.value, 0) + 1)
        return {
            "total_risks": len(risks),
            "by_level": by_level,
            "by_treatment": by_treatment,
            "high_and_above": sum(
                1 for r in risks
                if r.risk_level in (RiskLevel.HIGH, RiskLevel.VERY_HIGH)),
        }


# ---------------------------------------------------------------------------
# ISMS Manager
# ---------------------------------------------------------------------------


class IsmsManager:
    """Information Security Management System (ISMS) manager.

    Coordinates Annex A controls, risk assessment, SoA, internal audits,
    corrective actions, and management reviews for ISO 27001 compliance.
    """

    def __init__(self) -> None:
        self._annex_a = AnnexAFramework()
        self._risk = RiskAssessmentManager()
        self._audits: dict[str, InternalAudit] = {}
        self._corrective_actions: dict[str, CorrectiveAction] = {}
        self._reviews: dict[str, ManagementReview] = {}
        self._soa: Optional[StatementOfApplicability] = None

    @property
    def annex_a(self) -> AnnexAFramework:
        """Access the Annex A framework; tampered attrs never ride."""
        value = getattr(self, "_annex_a", None)
        if type(value) is not AnnexAFramework:
            raise TypeError("invalid compliance annex_a")
        return value

    @property
    def risk_manager(self) -> RiskAssessmentManager:
        """Access the risk manager; tampered attrs never ride."""
        value = getattr(self, "_risk", None)
        if type(value) is not RiskAssessmentManager:
            raise TypeError("invalid compliance risk_manager")
        return value

    # ---- Statement of Applicability ----

    def generate_soa(
        self, approved_by: Optional[str] = None
    ) -> StatementOfApplicability:
        """Generate SoA over judged canonical controls; counts
        reconcile (total = applicable + not applicable, applicable =
        fully + partially + not started + planned + certified)."""
        controls = self.annex_a.list_controls()
        applicable = [c for c in controls if c.applicable is True]
        not_applicable = [c for c in controls if c.applicable is not True]

        def count(status: ControlImplementationStatus) -> int:
            return sum(1 for c in applicable if c.status is status)

        try:
            approved_text = (
                compliance_exact_optional(approved_by, "approved by") or None
            ) if approved_by is not None else None
        except ValueError:
            approved_text = None
        self._soa = StatementOfApplicability(
            soa_id=str(uuid.uuid4()),
            total_controls=len(controls),
            applicable_controls=len(applicable),
            not_applicable_controls=len(not_applicable),
            fully_implemented=count(
                ControlImplementationStatus.FULLY_IMPLEMENTED),
            partially_implemented=count(
                ControlImplementationStatus.PARTIALLY_IMPLEMENTED),
            not_started=count(ControlImplementationStatus.NOT_STARTED),
            planned_controls=count(ControlImplementationStatus.PLANNED),
            certified_controls=count(ControlImplementationStatus.CERTIFIED),
            last_updated_at=time.time(),
            approved_by=approved_text,
            approved_at=time.time() if approved_text else None,
        )
        return self._soa

    def get_soa(self) -> Optional[StatementOfApplicability]:
        """Current SoA only if exact and counts reconcile."""
        soa = getattr(self, "_soa", None)
        if type(soa) is not StatementOfApplicability:
            return None
        if compliance_exact_id(soa.soa_id) is None:
            return None
        soa.version = _opt(soa.version) or "1.0"
        soa.created_at = _past_epoch(soa.created_at) or 0.0
        soa.last_updated_at = _past_epoch(soa.last_updated_at)
        soa.approved_by = compliance_exact_text_or_none(soa.approved_by)
        soa.approved_at = (
            _past_epoch(soa.approved_at) if soa.approved_by else None)
        for attr in ("total_controls", "applicable_controls",
                     "not_applicable_controls", "fully_implemented",
                     "partially_implemented", "not_started",
                     "planned_controls", "certified_controls"):
            setattr(soa, attr, compliance_exact_count(getattr(soa, attr)))
        if soa.total_controls != (
                soa.applicable_controls + soa.not_applicable_controls):
            return None
        if soa.applicable_controls != (
                soa.fully_implemented + soa.partially_implemented
                + soa.not_started + soa.planned_controls
                + soa.certified_controls):
            return None
        # Counts must reconcile to current judged controls; a fake
        # internally-consistent or stale SoA never rides as current.
        try:
            controls = self.annex_a.list_controls()
        except TypeError:
            return None
        applicable = [c for c in controls if c.applicable is True]
        actual = {
            "total_controls": len(controls),
            "applicable_controls": len(applicable),
            "not_applicable_controls": len(controls) - len(applicable),
            "fully_implemented": sum(
                1 for c in applicable if c.status is ControlImplementationStatus.FULLY_IMPLEMENTED),
            "partially_implemented": sum(
                1 for c in applicable if c.status is (
                    ControlImplementationStatus.PARTIALLY_IMPLEMENTED)),
            "not_started": sum(
                1 for c in applicable if c.status is (
                    ControlImplementationStatus.NOT_STARTED)),
            "planned_controls": sum(
                1 for c in applicable if c.status is (
                    ControlImplementationStatus.PLANNED)),
            "certified_controls": sum(
                1 for c in applicable if c.status is (
                    ControlImplementationStatus.CERTIFIED)),
        }
        if any(getattr(soa, attr) != value
               for attr, value in actual.items()):
            return None
        return soa

    # ---- Internal Audit ----

    def _clean_audit(self, row: Any) -> Optional[InternalAudit]:
        if type(row) is not InternalAudit:
            return None
        row.title = _opt(row.title)
        row.start_date = compliance_exact_epoch(row.start_date) or 0.0
        row.end_date = compliance_exact_epoch(row.end_date) or 0.0
        if row.end_date < row.start_date:
            row.end_date = row.start_date
        if compliance_exact_text_or_none(row.audit_type) not in (
                "internal", "external", "surveillance"):
            row.audit_type = "internal"
        row.lead_auditor = _opt(row.lead_auditor)
        auditors = compliance_exact_str_list(row.auditors)
        row.auditors = auditors if auditors is not None else []
        row.scope = _opt(row.scope)
        row.status = row.status if type(
            row.status) is AuditStatus else AuditStatus.PLANNED
        findings = []
        if type(row.findings) in (list, tuple):
            for item in list(row.findings)[:200]:
                if type(item) is dict:
                    cleaned = compliance_details(item)
                    if cleaned:
                        findings.append(cleaned)
        row.findings = findings
        cap = len(findings)
        row.major_nonconformities = min(compliance_exact_count(
            row.major_nonconformities), cap)
        row.minor_nonconformities = min(compliance_exact_count(
            row.minor_nonconformities),
            cap - row.major_nonconformities)
        row.nonconformities = (
            row.major_nonconformities + row.minor_nonconformities)
        row.observations = min(compliance_exact_count(row.observations),
                               cap - row.nonconformities)
        if row.status in (AuditStatus.COMPLETED,
                          AuditStatus.FOLLOW_UP_REQUIRED) and (
                row.end_date > time.time() + 300):
            row.status = AuditStatus.IN_PROGRESS
        row.report_location = _opt(row.report_location)
        row.follow_up_date = compliance_exact_epoch(row.follow_up_date)
        return row

    def _audit_row(self, audit_id: Any) -> Optional[InternalAudit]:
        aid = compliance_exact_id(audit_id)
        if aid is None:
            return None
        row = exact_store_get(
            getattr(self, "_audits", None), aid, InternalAudit, "audit_id")
        return self._clean_audit(row) if row is not None else None

    def schedule_audit(
        self,
        title: str,
        start_date: float,
        end_date: float,
        lead_auditor: str = "",
        scope: str = "",
    ) -> InternalAudit:
        """Schedule a judged audit; reversed dates refused."""
        _check_cap(getattr(self, "_audits", None))
        start = compliance_exact_epoch(start_date)
        end = compliance_exact_epoch(end_date)
        if start is None or end is None or end < start:
            raise ValueError("invalid compliance audit dates")
        audit = InternalAudit(
            audit_id=str(uuid.uuid4()),
            title=compliance_exact_text(title, "audit title"),
            start_date=start,
            end_date=end,
            lead_auditor=compliance_exact_optional(
                lead_auditor, "lead auditor"),
            scope=compliance_exact_optional(scope, "scope"),
        )
        self._audits[audit.audit_id] = audit
        return audit

    def complete_audit(
        self,
        audit_id: str,
        findings: list[dict[str, str]],
        major_nc: int = 0,
        minor_nc: int = 0,
        observations: int = 0,
    ) -> bool:
        """Complete once from planned/in-progress; counts clamp to
        judged findings so totals reconcile."""
        audit = self._audit_row(audit_id)
        if audit is None or audit.status not in (
                AuditStatus.PLANNED, AuditStatus.IN_PROGRESS):
            return False
        if audit.start_date > time.time() + 300:
            return False
        if type(findings) not in (list, tuple):
            return False
        judged_findings = []
        for item in list(findings)[:200]:
            if type(item) is dict:
                cleaned = compliance_details(item)
                if cleaned:
                    judged_findings.append(cleaned)
        cap = len(judged_findings)
        major = min(compliance_exact_count(major_nc), cap)
        minor = min(compliance_exact_count(minor_nc), cap - major)
        audit.findings = judged_findings
        audit.major_nonconformities = major
        audit.minor_nonconformities = minor
        audit.observations = min(compliance_exact_count(observations),
                                 cap - major - minor)
        audit.nonconformities = major + minor
        audit.status = (
            AuditStatus.FOLLOW_UP_REQUIRED if (major + minor) > 0
            else AuditStatus.COMPLETED)
        return True

    def get_audit(self, audit_id: str) -> Optional[InternalAudit]:
        """Get a judged audit by ID."""
        return self._audit_row(audit_id)

    def list_audits(
            self, status: Optional[AuditStatus] = None) -> list[InternalAudit]:
        """List judged audits with optional status filter."""
        rows = compliance_exact_store_rows(
            getattr(self, "_audits", None), InternalAudit, "audit_id")
        audits = [a for a in (self._clean_audit(r) for r in rows)
                  if a is not None]
        if status is not None:
            member = compliance_exact_enum(status, AuditStatus)
            if member is None:
                return []
            audits = [a for a in audits if a.status is member]
        return audits

    # ---- Corrective Actions ----

    def _clean_action(self, row: Any) -> Optional[CorrectiveAction]:
        if type(row) is not CorrectiveAction:
            return None
        row.title = _opt(row.title)
        row.description = _opt(row.description)
        row.source = _opt(row.source)
        row.root_cause = _opt(row.root_cause)
        plan = compliance_exact_str_list(row.action_plan)
        row.action_plan = plan if plan is not None else []
        row.status = row.status if type(
            row.status) is CorrectiveActionStatus else (
            CorrectiveActionStatus.IDENTIFIED)
        row.owner = compliance_exact_text_or_none(row.owner)
        row.identified_at = _past_epoch(row.identified_at) or 0.0
        row.due_date = compliance_exact_epoch(row.due_date)
        row.completed_at = _past_epoch(row.completed_at) \
            if row.status is CorrectiveActionStatus.CLOSED else None
        row.verified_at = _past_epoch(row.verified_at) if row.status in (
            CorrectiveActionStatus.VERIFIED,
            CorrectiveActionStatus.CLOSED) else None
        row.effectiveness_verified = (
            row.effectiveness_verified is True and row.status in (
                CorrectiveActionStatus.VERIFIED,
                CorrectiveActionStatus.CLOSED))
        for attr in ("related_risk_ids", "related_control_ids"):
            judged = compliance_exact_str_list(getattr(row, attr))
            setattr(row, attr, judged if judged is not None else [])
        return row

    def _action_row(self, action_id: Any) -> Optional[CorrectiveAction]:
        aid = compliance_exact_id(action_id)
        if aid is None:
            return None
        row = exact_store_get(
            getattr(self, "_corrective_actions", None), aid,
            CorrectiveAction, "action_id")
        return self._clean_action(row) if row is not None else None

    def create_corrective_action(
        self,
        title: str,
        description: str,
        source: str = "",
        owner: Optional[str] = None,
        due_date: Optional[float] = None,
    ) -> CorrectiveAction:
        """Create a judged corrective action (bounded store)."""
        _check_cap(getattr(self, "_corrective_actions", None))
        action = CorrectiveAction(
            action_id=str(uuid.uuid4()),
            title=compliance_exact_text(title, "action title"),
            description=compliance_exact_text(
                description, "action description"),
            source=compliance_exact_optional(source, "source"),
            owner=(compliance_exact_optional(owner, "owner") or None)
            if owner is not None else None,
            due_date=compliance_exact_epoch(due_date)
            if due_date is not None else None,
        )
        self._corrective_actions[action.action_id] = action
        return action

    def update_corrective_action_status(
        self, action_id: str, status: CorrectiveActionStatus
    ) -> bool:
        """Update status; closed never resurrects, verified only
        proceeds to closed."""
        action = self._action_row(action_id)
        member = compliance_exact_enum(status, CorrectiveActionStatus)
        if action is None or member is None:
            return False
        if action.status is CorrectiveActionStatus.CLOSED and member is not (
                CorrectiveActionStatus.CLOSED):
            return False
        if action.status is CorrectiveActionStatus.VERIFIED and member not in (
                CorrectiveActionStatus.VERIFIED,
                CorrectiveActionStatus.CLOSED):
            return False
        action.status = member
        if member is CorrectiveActionStatus.VERIFIED:
            if action.verified_at is None:
                action.verified_at = time.time()
            action.effectiveness_verified = True
        if member is CorrectiveActionStatus.CLOSED:
            if action.completed_at is None:
                action.completed_at = time.time()
        return True

    def get_corrective_action(
            self, action_id: str) -> Optional[CorrectiveAction]:
        """Get a judged corrective action by ID."""
        return self._action_row(action_id)

    def list_corrective_actions(
        self, status: Optional[CorrectiveActionStatus] = None
    ) -> list[CorrectiveAction]:
        """List judged corrective actions with optional filter."""
        rows = compliance_exact_store_rows(
            getattr(self, "_corrective_actions", None), CorrectiveAction,
            "action_id")
        actions = [a for a in (self._clean_action(r) for r in rows)
                   if a is not None]
        if status is not None:
            member = compliance_exact_enum(status, CorrectiveActionStatus)
            if member is None:
                return []
            actions = [a for a in actions if a.status is member]
        return actions

    # ---- Management Review ----

    def _clean_review(self, row: Any) -> Optional[ManagementReview]:
        if type(row) is not ManagementReview:
            return None
        row.title = _opt(row.title)
        row.review_date = compliance_exact_epoch(row.review_date) or 0.0
        attendees = compliance_exact_str_list(row.attendees)
        row.attendees = attendees if attendees is not None else []
        row.topics = _clean_topics(row.topics)
        for attr in ("decisions", "action_items"):
            judged = compliance_exact_str_list(getattr(row, attr))
            setattr(row, attr, judged if judged is not None else [])
        row.minutes_location = _opt(row.minutes_location)
        row.next_review_date = compliance_exact_epoch(row.next_review_date)
        row.completed_at = _past_epoch(row.completed_at)
        return row

    def _review_row(self, review_id: Any) -> Optional[ManagementReview]:
        rid = compliance_exact_id(review_id)
        if rid is None:
            return None
        row = exact_store_get(
            getattr(self, "_reviews", None), rid, ManagementReview,
            "review_id")
        return self._clean_review(row) if row is not None else None

    def create_management_review(
        self,
        title: str,
        attendees: list[str],
        topics: dict[str, str],
    ) -> ManagementReview:
        """Create a judged management review (bounded store)."""
        _check_cap(getattr(self, "_reviews", None))
        judged_attendees = compliance_exact_str_list(attendees)
        if not judged_attendees:
            raise ValueError("invalid compliance attendees")
        if not _clean_topics(topics):
            raise ValueError("invalid compliance topics")
        review = ManagementReview(
            review_id=str(uuid.uuid4()),
            title=compliance_exact_text(title, "review title"),
            attendees=judged_attendees,
            topics=_clean_topics(topics),
        )
        self._reviews[review.review_id] = review
        return review

    def complete_review(
        self,
        review_id: str,
        decisions: list[str],
        action_items: list[str],
        next_review_date: Optional[float] = None,
    ) -> bool:
        """Complete once; a completed review never overwrites."""
        review = self._review_row(review_id)
        if review is None or review.completed_at is not None or (
                review.decisions or review.action_items):
            return False
        judged_decisions = compliance_exact_str_list(decisions)
        judged_items = compliance_exact_str_list(action_items)
        if judged_decisions is None or judged_items is None:
            return False
        if not judged_decisions and not judged_items:
            return False
        judged_next = None
        if next_review_date is not None:
            judged_next = compliance_exact_epoch(next_review_date)
            if judged_next is None or judged_next <= max(
                    review.review_date, time.time()):
                return False
        review.decisions = judged_decisions
        review.action_items = judged_items
        review.next_review_date = judged_next
        review.completed_at = time.time()
        return True

    def get_review(self, review_id: str) -> Optional[ManagementReview]:
        """Get a judged management review by ID."""
        return self._review_row(review_id)
