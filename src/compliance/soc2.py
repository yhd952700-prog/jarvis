"""
SOC 2 compliance module for Jarvis AI OS.

Implements SOC 2 (Service Organization Control 2) compliance features
including trust services criteria mapping, security/availability/
processing integrity/confidentiality/privacy controls, control testing
and evidence collection, and compliance status tracking.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Union

from src.common.compliance_value import (
    compliance_exact_count, compliance_exact_enum,
    compliance_exact_enum_list, compliance_exact_epoch, compliance_exact_id,
    compliance_exact_optional, compliance_exact_store_rows,
    compliance_exact_str_list, compliance_exact_text,
    compliance_exact_text_or_none, exact_store_get,
)

_CAP = 10000
_FREQUENCIES = ("daily", "weekly", "monthly", "quarterly", "annually")
_RISKS = ("low", "medium", "high")
_SEVERITIES = ("critical", "high", "medium", "low")


def _past_epoch(value):
    """Judged epoch that has actually happened; future tampered
    stamps (collected/tested/closed) read unset (soc-check-b)."""
    epoch = compliance_exact_epoch(value)
    if epoch is None or epoch > time.time() + 300:
        return None
    return epoch


def _opt(value):
    try:
        return compliance_exact_optional(value, "text")
    except ValueError:
        return ""


def _clean_evidence_links(value):
    if type(value) is not list:
        return []
    out = []
    for item in value[:1000]:
        if type(item) is not dict:
            continue
        eid = compliance_exact_id(dict.get(item, "evidence_id"))
        title = compliance_exact_text_or_none(dict.get(item, "title"))
        etype = compliance_exact_enum(dict.get(item, "type"), EvidenceType)
        if eid and title and etype is not None:
            out.append({"evidence_id": eid, "title": title,
                        "type": etype.value})
    return out


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TrustPrinciple(str, Enum):
    """SOC 2 Trust Services Criteria (TSC)."""

    SECURITY = "security"  # Common Criteria + CC
    AVAILABILITY = "availability"  # A Series
    PROCESSING_INTEGRITY = "processing_integrity"  # PI Series
    CONFIDENTIALITY = "confidentiality"  # C Series
    PRIVACY = "privacy"  # P Series


class Soc2ControlStatus(str, Enum):
    """Status of a control implementation."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    IMPLEMENTED = "implemented"
    OPERATING_EFFECTIVELY = "operating_effectively"
    FAILED = "failed"
    NOT_APPLICABLE = "not_applicable"


class ControlCategory(str, Enum):
    """SOC 2 control categories."""

    # Common Criteria (CC) - Security
    CC1_CONTROL_ENVIRONMENT = "cc1"
    CC2_COMMUNICATION = "cc2"
    CC3_RISK_ASSESSMENT = "cc3"
    CC4_MONITORING = "cc4"
    CC5_CONTROL_ACTIVITIES = "cc5"
    CC6_LOGICAL_ACCESS = "cc6"
    CC7_SYSTEM_OPERATIONS = "cc7"
    CC8_CHANGE_MANAGEMENT = "cc8"
    CC9_RISK_MITIGATION = "cc9"
    # Availability (A)
    A1_AVAILABILITY = "a1"
    # Processing Integrity (PI)
    PI1_PROCESSING_INTEGRITY = "pi1"
    # Confidentiality (C)
    C1_CONFIDENTIALITY = "c1"
    # Privacy (P)
    P1_PRIVACY = "p1"


class EvidenceType(str, Enum):
    """Types of control evidence."""

    POLICY_DOCUMENT = "policy"
    PROCEDURE_DOCUMENT = "procedure"
    SCREENSHOT = "screenshot"
    CONFIGURATION = "configuration"
    LOG_OUTPUT = "log_output"
    INTERVIEW_NOTES = "interview"
    TEST_RESULTS = "test_results"
    CERTIFICATION = "certification"
    CONTRACT = "contract"
    REPORT = "report"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class Soc2Control:
    """Represents a single SOC 2 control."""

    control_id: str
    title: str
    description: str
    principle: TrustPrinciple
    category: ControlCategory
    status: Soc2ControlStatus = Soc2ControlStatus.NOT_STARTED
    points_of_focus: list[str] = field(default_factory=list)
    implementation_details: str = ""
    evidence: list[dict[str, Any]] = field(default_factory=list)
    last_tested_at: Optional[float] = None
    test_frequency: str = "quarterly"  # daily, weekly, monthly, quarterly, annually
    owner: Optional[str] = None
    risk_rating: str = "medium"  # low, medium, high
    notes: str = ""


@dataclass
class ControlTest:
    """Represents a control test/assessment."""

    test_id: str
    control_id: str
    tested_at: float = field(default_factory=lambda: time.time())
    tested_by: str = ""
    status: Soc2ControlStatus = Soc2ControlStatus.NOT_STARTED
    test_procedure: str = ""
    sample_size: int = 0
    exceptions_found: int = 0
    findings: str = ""
    recommendations: str = ""
    evidence_attachment_ids: list[str] = field(default_factory=list)


@dataclass
class Soc2EvidenceRecord:
    """Evidence collected for a control."""

    evidence_id: str
    control_id: str
    evidence_type: EvidenceType
    title: str
    description: str = ""
    collected_at: float = field(default_factory=lambda: time.time())
    collected_by: str = ""
    location: str = ""  # URL or path to evidence
    retention_period: str = "12 months"
    is_archived: bool = False


@dataclass
class Soc2Gap:
    """Represents a gap between current state and SOC 2 requirements."""

    gap_id: str
    control_id: str
    description: str
    severity: str = "medium"  # low, medium, high, critical
    remediation_steps: list[str] = field(default_factory=list)
    target_date: Optional[float] = None
    owner: Optional[str] = None
    closed: bool = False
    closed_at: Optional[float] = None
    auto: bool = False  # identify_gaps-created; resolves with control


@dataclass
class Soc2ComplianceReport:
    """SOC 2 compliance status report."""

    report_id: str
    generated_at: float
    trust_principles: list[TrustPrinciple]
    total_controls: int = 0
    operating_effectively: int = 0
    implemented: int = 0
    in_progress: int = 0
    not_started: int = 0
    failed: int = 0
    not_applicable: int = 0
    by_principle: dict[str, dict[str, int]] = field(default_factory=dict)
    by_category: dict[str, dict[str, int]] = field(default_factory=dict)
    open_gaps: int = 0
    high_risk_gaps: int = 0
    overall_score: float = 0.0
    summary: str = ""


# ---------------------------------------------------------------------------
# SOC 2 Controls Framework
# ---------------------------------------------------------------------------


class Soc2ControlsFramework:
    """Defines the SOC 2 controls framework.

    Includes Common Criteria (CC1-CC9) for security plus
    availability, processing integrity, confidentiality, and privacy
    trust services criteria.
    """

    _template: Optional[dict] = None

    def __init__(self) -> None:
        self._controls: dict[str, Soc2Control] = {}
        self._canonical: dict[str, tuple] = dict(self._canonical_template())
        for cid, (title, description, principle, category, points) in \
                self._canonical.items():
            self._controls[cid] = Soc2Control(
                control_id=cid, title=title, description=description,
                principle=principle, category=category,
                points_of_focus=list(points))

    @classmethod
    def _canonical_template(cls) -> dict:
        """Module-owned canonical control set, built once.  A tampered
        instance ``_canonical`` map can never mint fake controls or
        shrink the report denominator (soc-check-b)."""
        if cls._template is None:
            probe = object.__new__(cls)
            probe._controls = {}
            probe._canonical = {}
            probe._init_controls()
            cls._template = dict(probe._canonical)
        return cls._template

    def _init_controls(self) -> None:
        """Initialize SOC 2 controls framework."""
        # Common Criteria 1: Control Environment
        self._add_control(
            "CC1.1",
            "Integrity and Ethical Values",
            "The entity demonstrates a commitment to integrity and ethical values.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC1_CONTROL_ENVIRONMENT,
            [
                "Standards of conduct are defined and communicated",
                "Management reinforces expectations of integrity and ethics",
                "Violations are addressed appropriately",
            ],
        )
        self._add_control(
            "CC1.2",
            "Board Independence and Oversight",
            "The board of directors demonstrates independence from management.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC1_CONTROL_ENVIRONMENT,
            [
                "Board has independent members",
                "Board provides oversight of internal controls",
            ],
        )
        self._add_control(
            "CC1.3",
            "Management's Philosophy and Operating Style",
            "Management establishes structures, reporting lines, and authorities.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC1_CONTROL_ENVIRONMENT,
            [
                "Organizational structure is defined",
                "Reporting lines are clear",
                "Roles and responsibilities are defined",
            ],
        )
        self._add_control(
            "CC1.4",
            "Commitment to Competence",
            "The entity demonstrates a commitment to attract and retain competent individuals.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC1_CONTROL_ENVIRONMENT,
            [
                "Hiring standards are defined",
                "Training programs exist",
                "Performance reviews are conducted",
            ],
        )
        self._add_control(
            "CC1.5",
            "Accountability",
            "The entity holds individuals accountable for their responsibilities.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC1_CONTROL_ENVIRONMENT,
            [
                "Performance goals are set",
                "Accountability is enforced",
                "Disciplinary actions are consistent",
            ],
        )

        # Common Criteria 2: Communication
        self._add_control(
            "CC2.1",
            "Objective Communication",
            "The entity communicates information to support the functioning of internal control.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC2_COMMUNICATION,
            [
                "Internal communication channels exist",
                "External communications are managed",
            ],
        )

        # Common Criteria 3: Risk Assessment
        self._add_control(
            "CC3.1",
            "Risk Identification",
            "The entity identifies risks to the achievement of its objectives.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC3_RISK_ASSESSMENT,
            [
                "Risk assessment process is defined",
                "Risks are identified regularly",
                "Risk appetite is defined",
            ],
        )
        self._add_control(
            "CC3.2",
            "Risk Assessment",
            "The entity assesses risks and determines appropriate responses.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC3_RISK_ASSESSMENT,
            [
                "Risk likelihood and impact are assessed",
                "Risk responses are determined",
            ],
        )
        self._add_control(
            "CC3.3",
            "Fraud Risk Assessment",
            "The entity considers potential for fraud.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC3_RISK_ASSESSMENT,
            [
                "Fraud risk factors are evaluated",
                "Anti-fraud programs exist",
            ],
        )
        self._add_control(
            "CC3.4",
            "Significant Changes",
            "The entity identifies and assesses changes that could impact internal control.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC3_RISK_ASSESSMENT,
            [
                "Change risk is assessed",
                "New risks from changes are identified",
            ],
        )

        # Common Criteria 4: Monitoring
        self._add_control(
            "CC4.1",
            "Ongoing Monitoring",
            "The entity monitors internal control effectiveness.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC4_MONITORING,
            [
                "Ongoing monitoring activities exist",
                "Separate evaluations are conducted",
            ],
        )
        self._add_control(
            "CC4.2",
            "Deficiency Communication",
            "Control deficiencies are communicated to management.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC4_MONITORING,
            [
                "Deficiencies are reported",
                "Corrective actions are tracked",
            ],
        )

        # Common Criteria 5: Control Activities
        self._add_control(
            "CC5.1",
            "Control Activities Selection",
            "The entity selects control activities to address risks.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC5_CONTROL_ACTIVITIES,
            [
                "Controls are designed to mitigate risks",
                "Control activities are documented",
            ],
        )
        self._add_control(
            "CC5.2",
            "IT General Controls",
            "The entity implements general controls over technology.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC5_CONTROL_ACTIVITIES,
            [
                "IT governance exists",
                "Change management is in place",
                "Access controls are implemented",
            ],
        )

        # Common Criteria 6: Logical and Physical Access Controls
        self._add_control(
            "CC6.1",
            "Logical Access Security",
            "The entity implements logical access security software.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Access authentication is required",
                "Unique user identification",
                "Password policies are enforced",
                "Multi-factor authentication",
            ],
        )
        self._add_control(
            "CC6.2",
            "System Access Authorization",
            "The entity authorizes system access.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Access provisioning process",
                "Access review and approval",
                "Least privilege principle",
            ],
        )
        self._add_control(
            "CC6.3",
            "Access Removal",
            "The entity promptly removes access when no longer required.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Termination procedures",
                "Role change access review",
                "Periodic access reviews",
            ],
        )
        self._add_control(
            "CC6.4",
            "Physical Access Controls",
            "The entity implements physical access controls.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Facility access controls",
                "Visitor management",
                "Data center security",
            ],
        )
        self._add_control(
            "CC6.5",
            "Inventory of Assets",
            "The entity maintains an inventory of information assets.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Asset inventory is maintained",
                "Asset ownership is assigned",
            ],
        )
        self._add_control(
            "CC6.6",
            "Data Classification",
            "The entity classifies information assets.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Data classification policy",
                "Data handling procedures",
            ],
        )
        self._add_control(
            "CC6.7",
            "Data Encryption",
            "The entity encrypts sensitive data.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Data at rest encryption",
                "Data in transit encryption",
                "Key management",
            ],
        )
        self._add_control(
            "CC6.8",
            "Endpoint Security",
            "The entity implements endpoint security.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            [
                "Anti-malware protection",
                "Endpoint detection and response",
                "Patch management",
            ],
        )

        # Common Criteria 7: System Operations
        self._add_control(
            "CC7.1",
            "System Monitoring",
            "The entity monitors systems for anomalies.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC7_SYSTEM_OPERATIONS,
            [
                "Security event logging",
                "SIEM implementation",
                "Alert triage and response",
            ],
        )
        self._add_control(
            "CC7.2",
            "Incident Management",
            "The entity manages security incidents.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC7_SYSTEM_OPERATIONS,
            [
                "Incident response plan",
                "Incident categorization",
                "Post-incident review",
            ],
        )
        self._add_control(
            "CC7.3",
            "Vulnerability Management",
            "The entity identifies and remediates vulnerabilities.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC7_SYSTEM_OPERATIONS,
            [
                "Vulnerability scanning",
                "Penetration testing",
                "Patch management",
            ],
        )
        self._add_control(
            "CC7.4",
            "Threat Detection",
            "The entity detects security threats.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC7_SYSTEM_OPERATIONS,
            [
                "Intrusion detection",
                "Threat intelligence",
                "Anomaly detection",
            ],
        )

        # Common Criteria 8: Change Management
        self._add_control(
            "CC8.1",
            "Change Management",
            "The entity manages changes to systems and infrastructure.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC8_CHANGE_MANAGEMENT,
            [
                "Change approval process",
                "Change testing",
                "Deployment controls",
                "Rollback procedures",
            ],
        )

        # Common Criteria 9: Risk Mitigation
        self._add_control(
            "CC9.1",
            "Risk Mitigation",
            "The entity identifies and selects risk mitigation options.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC9_RISK_MITIGATION,
            [
                "Risk treatment options",
                "Business continuity planning",
                "Disaster recovery",
            ],
        )
        self._add_control(
            "CC9.2",
            "Vendor Risk Management",
            "The entity assesses and manages vendor risks.",
            TrustPrinciple.SECURITY,
            ControlCategory.CC9_RISK_MITIGATION,
            [
                "Vendor due diligence",
                "Vendor contracts",
                "Vendor monitoring",
            ],
        )

        # Availability Principle
        self._add_control(
            "A1.1",
            "Availability Monitoring",
            "The entity monitors system availability.",
            TrustPrinciple.AVAILABILITY,
            ControlCategory.A1_AVAILABILITY,
            [
                "Uptime monitoring",
                "SLA tracking",
                "Availability reporting",
            ],
        )
        self._add_control(
            "A1.2",
            "Business Continuity",
            "The entity maintains business continuity plans.",
            TrustPrinciple.AVAILABILITY,
            ControlCategory.A1_AVAILABILITY,
            [
                "BCP documentation",
                "Backup procedures",
                "Recovery time objectives",
            ],
        )

        # Processing Integrity
        self._add_control(
            "PI1.1",
            "Processing Accuracy",
            "The entity ensures processing is complete, accurate, and valid.",
            TrustPrinciple.PROCESSING_INTEGRITY,
            ControlCategory.PI1_PROCESSING_INTEGRITY,
            [
                "Input validation",
                "Processing controls",
                "Output verification",
            ],
        )

        # Confidentiality
        self._add_control(
            "C1.1",
            "Confidential Information Protection",
            "The entity protects confidential information.",
            TrustPrinciple.CONFIDENTIALITY,
            ControlCategory.C1_CONFIDENTIALITY,
            [
                "Confidential data identification",
                "Access restrictions",
                "Data loss prevention",
            ],
        )

        # Privacy
        self._add_control(
            "P1.1",
            "Privacy Notice and Consent",
            "The entity provides privacy notice and obtains consent.",
            TrustPrinciple.PRIVACY,
            ControlCategory.P1_PRIVACY,
            [
                "Privacy policy",
                "Consent management",
                "Data subject rights",
            ],
        )

    def _add_control(
        self,
        control_id: str,
        title: str,
        description: str,
        principle: TrustPrinciple,
        category: ControlCategory,
        points_of_focus: list[str],
    ) -> None:
        """Add a control to the framework."""
        self._canonical[control_id] = (
            title, description, principle, category, tuple(points_of_focus))
        self._controls[control_id] = Soc2Control(
            control_id=control_id,
            title=title,
            description=description,
            principle=principle,
            category=category,
            points_of_focus=points_of_focus,
        )

    def _canonical_map(self) -> dict:
        return self._canonical_template()

    def _synthesized(self, control_id: str) -> Soc2Control:
        title, description, principle, category, points = \
            self._canonical_map()[control_id]
        return Soc2Control(
            control_id=control_id, title=title, description=description,
            principle=principle, category=category,
            points_of_focus=list(points))

    def _clean_control(self, row) -> Optional[Soc2Control]:
        """Judged copy: canonical controls only, tampered fields
        fail closed (status reads not_started, secret text dropped,
        canonical title/principle/category restored)."""
        canonical = self._canonical_map().get(row.control_id)
        if canonical is None:
            return None
        title, description, principle, category, points = canonical
        status = row.status if type(row.status) is Soc2ControlStatus \
            else Soc2ControlStatus.NOT_STARTED
        # canonical text/points always restored; tampered renames
        # never ride into presentation (soc-check-b)
        return Soc2Control(
            control_id=row.control_id,
            title=title,
            description=description,
            principle=principle,
            category=category,
            status=status,
            points_of_focus=list(points),
            implementation_details=_opt(row.implementation_details),
            evidence=_clean_evidence_links(row.evidence),
            last_tested_at=_past_epoch(row.last_tested_at),
            test_frequency=(row.test_frequency
                            if type(row.test_frequency) is str
                            and row.test_frequency in _FREQUENCIES
                            else "quarterly"),
            owner=_opt(row.owner) or None,
            risk_rating=(row.risk_rating if type(row.risk_rating) is str
                         and row.risk_rating in _RISKS else "medium"),
            notes=_opt(row.notes),
        )

    def _rows(self) -> list:
        # denominator is the canonical set: deleted/tampered rows
        # read not_started, never vanish and inflate the score
        out = []
        for cid in self._canonical_map():
            row = exact_store_get(
                getattr(self, "_controls", None), cid, Soc2Control,
                "control_id")
            cleaned = self._clean_control(row) if row is not None else None
            out.append(cleaned if cleaned is not None
                       else self._synthesized(cid))
        return out

    def _raw_control(self, control_id) -> Optional[Soc2Control]:
        cid = compliance_exact_id(control_id)
        if cid is None or cid not in self._canonical_map():
            return None
        return exact_store_get(
            getattr(self, "_controls", None), cid, Soc2Control, "control_id")

    def _writable_control(self, control_id) -> Optional[Soc2Control]:
        """Raw canonical row for writes; a deleted/tampered row is
        recreated canonical so the control is never stuck vanished."""
        cid = compliance_exact_id(control_id)
        if cid is None or cid not in self._canonical_map():
            return None
        row = self._raw_control(cid)
        if row is not None:
            return row
        if type(getattr(self, "_controls", None)) is not dict:
            self._controls = {}
        row = self._synthesized(cid)
        self._controls[cid] = row
        return row

    def get_control(self, control_id: str) -> Optional[Soc2Control]:
        """Get a judged copy of a canonical control by ID; a deleted
        canonical row reads not_started, unknown ids read None."""
        cid = compliance_exact_id(control_id)
        if cid is None or cid not in self._canonical_map():
            return None
        row = self._raw_control(cid)
        cleaned = self._clean_control(row) if row is not None else None
        return cleaned if cleaned is not None else self._synthesized(cid)

    def list_controls(
        self,
        principle: Optional[TrustPrinciple] = None,
        category: Optional[ControlCategory] = None,
        status: Optional[Soc2ControlStatus] = None,
    ) -> list[Soc2Control]:
        """List judged control copies with optional filters."""
        controls = self._rows()
        for value, enum_cls, attr in (
            (principle, TrustPrinciple, "principle"),
            (category, ControlCategory, "category"),
            (status, Soc2ControlStatus, "status"),
        ):
            if value is not None:
                member = compliance_exact_enum(value, enum_cls)
                if member is None:
                    return []
                controls = [c for c in controls
                            if getattr(c, attr) is member]
        return controls

    def update_control_status(
        self, control_id: str, status: Soc2ControlStatus, details: str = ""
    ) -> bool:
        """Update a control's implementation status (judged)."""
        control = self._writable_control(control_id)
        member = compliance_exact_enum(status, Soc2ControlStatus)
        if control is None or member is None:
            return False
        try:
            text = compliance_exact_optional(details, "details")
        except ValueError:
            return False
        control.status = member
        if text:
            control.implementation_details = text
        return True

    def set_control_owner(self, control_id: str, owner: str) -> bool:
        """Assign an owner to a control (judged, secret refused)."""
        control = self._writable_control(control_id)
        if control is None:
            return False
        try:
            text = compliance_exact_optional(owner, "owner")
        except ValueError:
            return False
        control.owner = text or None
        return True


# ---------------------------------------------------------------------------
# Evidence Collection Manager
# ---------------------------------------------------------------------------


class EvidenceManager:
    """Manages evidence collection for SOC 2 controls."""

    def __init__(self, framework: Soc2ControlsFramework) -> None:
        self._framework = framework
        self._evidence: dict[str, Soc2EvidenceRecord] = {}

    def _fw(self) -> Soc2ControlsFramework:
        return self._framework if type(
            getattr(self, "_framework", None)) is Soc2ControlsFramework \
            else Soc2ControlsFramework()

    def add_evidence(
        self,
        control_id: str,
        evidence_type: Union[EvidenceType, str],
        title: str,
        description: str = "",
        location: str = "",
        collected_by: str = "",
    ) -> Soc2EvidenceRecord:
        """Add judged evidence for a canonical control; unknown type,
        orphan control and secret-shaped text are refused."""
        member = compliance_exact_enum(evidence_type, EvidenceType)
        if member is None:
            raise ValueError("invalid compliance evidence type")
        cid = compliance_exact_text(control_id, "control id")
        if self._fw().get_control(cid) is None:
            raise ValueError("invalid compliance control id")
        if type(getattr(self, "_evidence", None)) is not dict:
            self._evidence = {}
        if len(self._evidence) >= _CAP:
            raise ValueError("evidence store full")
        title_text = compliance_exact_text(title, "evidence title")
        record = Soc2EvidenceRecord(
            evidence_id=str(uuid.uuid4()),
            control_id=cid,
            evidence_type=member,
            title=title_text,
            description=compliance_exact_optional(description, "description"),
            collected_by=compliance_exact_optional(collected_by, "collected by"),
            location=compliance_exact_optional(location, "location"),
        )
        self._evidence[record.evidence_id] = record
        control = self._fw()._writable_control(cid)
        if control is not None:
            if type(control.evidence) is not list:
                control.evidence = []
            if len(control.evidence) < 1000:
                control.evidence.append({
                    "evidence_id": record.evidence_id,
                    "title": title_text,
                    "type": member.value,
                })
        return record

    def _clean(self, row) -> Optional[Soc2EvidenceRecord]:
        if self._fw().get_control(row.control_id) is None:
            return None
        if type(row.evidence_type) is not EvidenceType:
            return None
        title = compliance_exact_text_or_none(row.title)
        if title is None:
            return None
        return Soc2EvidenceRecord(
            evidence_id=row.evidence_id,
            control_id=row.control_id,
            evidence_type=row.evidence_type,
            title=title,
            description=_opt(row.description),
            collected_at=_past_epoch(row.collected_at) or 0.0,
            collected_by=_opt(row.collected_by),
            location=_opt(row.location),
            retention_period=_opt(row.retention_period) or "12 months",
            is_archived=row.is_archived is True,
        )

    def _rows(self) -> list:
        rows = compliance_exact_store_rows(
            getattr(self, "_evidence", None), Soc2EvidenceRecord,
            "evidence_id")
        cleaned = [self._clean(row) for row in rows]
        return [r for r in cleaned if r is not None]

    def get_evidence(self, evidence_id: str) -> Optional[Soc2EvidenceRecord]:
        """Get a judged evidence copy by ID."""
        eid = compliance_exact_id(evidence_id)
        if eid is None:
            return None
        row = exact_store_get(getattr(self, "_evidence", None), eid,
                              Soc2EvidenceRecord, "evidence_id")
        return self._clean(row) if row is not None else None

    def list_evidence(
        self,
        control_id: Optional[str] = None,
        evidence_type: Optional[EvidenceType] = None,
    ) -> list[Soc2EvidenceRecord]:
        """List judged evidence copies with optional filters."""
        evidence = self._rows()
        if control_id is not None:
            cid = compliance_exact_id(control_id)
            if cid is None:
                return []
            evidence = [e for e in evidence if e.control_id == cid]
        if evidence_type is not None:
            member = compliance_exact_enum(evidence_type, EvidenceType)
            if member is None:
                return []
            evidence = [e for e in evidence if e.evidence_type is member]
        return evidence

    def archive_evidence(self, evidence_id: str) -> bool:
        """Archive evidence once; re-archive never overwrites."""
        eid = compliance_exact_id(evidence_id)
        if eid is None:
            return False
        row = exact_store_get(getattr(self, "_evidence", None), eid,
                              Soc2EvidenceRecord, "evidence_id")
        if row is None or self._clean(row) is None:
            return False
        if row.is_archived is True:
            return False
        row.is_archived = True
        return True


# ---------------------------------------------------------------------------
# Control Testing
# ---------------------------------------------------------------------------


class ControlTestingManager:
    """Manages SOC 2 control testing and assessments."""

    def __init__(self, framework: Soc2ControlsFramework) -> None:
        self._framework = framework
        self._tests: dict[str, ControlTest] = {}

    def _fw(self) -> Soc2ControlsFramework:
        return self._framework if type(
            getattr(self, "_framework", None)) is Soc2ControlsFramework \
            else Soc2ControlsFramework()

    def create_test(
        self,
        control_id: str,
        procedure: str,
        tested_by: str = "",
        sample_size: int = 0,
    ) -> ControlTest:
        """Create a judged test for a canonical control."""
        cid = compliance_exact_text(control_id, "control id")
        if self._fw().get_control(cid) is None:
            raise ValueError("invalid compliance control id")
        if type(getattr(self, "_tests", None)) is not dict:
            self._tests = {}
        if len(self._tests) >= _CAP:
            raise ValueError("test store full")
        test = ControlTest(
            test_id=str(uuid.uuid4()),
            control_id=cid,
            test_procedure=compliance_exact_text(procedure, "test procedure"),
            tested_by=compliance_exact_optional(tested_by, "tested by"),
            sample_size=compliance_exact_count(sample_size),
        )
        self._tests[test.test_id] = test
        return test

    def complete_test(
        self,
        test_id: str,
        status: Soc2ControlStatus,
        exceptions: int = 0,
        findings: str = "",
        recommendations: str = "",
    ) -> bool:
        """Complete a test once; a completed test never revives or
        downgrades, exceptions never exceed the sample."""
        tid = compliance_exact_id(test_id)
        if tid is None:
            return False
        test = exact_store_get(getattr(self, "_tests", None), tid,
                               ControlTest, "test_id")
        member = compliance_exact_enum(status, Soc2ControlStatus)
        if test is None or member is None:
            return False
        if member is Soc2ControlStatus.NOT_STARTED:
            return False
        if type(test.status) is not Soc2ControlStatus or \
                test.status is not Soc2ControlStatus.NOT_STARTED:
            return False
        if self._fw().get_control(test.control_id) is None:
            return False
        try:
            findings_text = compliance_exact_optional(findings, "findings")
            recommendations_text = compliance_exact_optional(
                recommendations, "recommendations")
        except ValueError:
            return False
        sample = compliance_exact_count(test.sample_size)
        found = compliance_exact_count(exceptions)
        # exceptions must agree with the verdict: none can be found
        # in an empty sample, and a sample that failed throughout
        # never completes as implemented/operating (soc-check-b)
        if found > sample:
            return False
        if sample and found >= sample and member in (
                Soc2ControlStatus.IMPLEMENTED,
                Soc2ControlStatus.OPERATING_EFFECTIVELY):
            return False
        test.sample_size = sample
        test.exceptions_found = found
        test.status = member
        test.findings = findings_text
        test.recommendations = recommendations_text
        test.tested_at = time.time()
        self._fw().update_control_status(test.control_id, member)
        control = self._fw()._writable_control(test.control_id)
        if control is not None:
            control.last_tested_at = test.tested_at
        return True

    def _clean(self, row) -> Optional[ControlTest]:
        if self._fw().get_control(row.control_id) is None:
            return None
        procedure = compliance_exact_text_or_none(row.test_procedure)
        if procedure is None:
            return None
        sample = compliance_exact_count(row.sample_size)
        found = compliance_exact_count(row.exceptions_found)
        return ControlTest(
            test_id=row.test_id,
            control_id=row.control_id,
            tested_at=_past_epoch(row.tested_at) or 0.0,
            tested_by=_opt(row.tested_by),
            status=(row.status if type(row.status) is Soc2ControlStatus
                    else Soc2ControlStatus.NOT_STARTED),
            test_procedure=procedure,
            sample_size=sample,
            exceptions_found=min(found, sample),
            findings=_opt(row.findings),
            recommendations=_opt(row.recommendations),
            evidence_attachment_ids=(
                compliance_exact_str_list(row.evidence_attachment_ids)
                or []),
        )

    def get_test(self, test_id: str) -> Optional[ControlTest]:
        """Get a judged test copy by ID."""
        tid = compliance_exact_id(test_id)
        if tid is None:
            return None
        row = exact_store_get(getattr(self, "_tests", None), tid,
                              ControlTest, "test_id")
        return self._clean(row) if row is not None else None

    def list_tests(
        self,
        control_id: Optional[str] = None,
        status: Optional[Soc2ControlStatus] = None,
    ) -> list[ControlTest]:
        """List judged test copies with optional filters."""
        rows = compliance_exact_store_rows(
            getattr(self, "_tests", None), ControlTest, "test_id")
        tests = [t for t in (self._clean(r) for r in rows) if t is not None]
        if control_id is not None:
            cid = compliance_exact_id(control_id)
            if cid is None:
                return []
            tests = [t for t in tests if t.control_id == cid]
        if status is not None:
            member = compliance_exact_enum(status, Soc2ControlStatus)
            if member is None:
                return []
            tests = [t for t in tests if t.status is member]
        return tests


# ---------------------------------------------------------------------------
# SOC 2 Compliance Manager
# ---------------------------------------------------------------------------


class Soc2ComplianceManager:
    """Main SOC 2 compliance management class.

    Coordinates controls, evidence, testing, gap analysis, and reporting.
    """

    def __init__(self) -> None:
        self._framework = Soc2ControlsFramework()
        self._evidence = EvidenceManager(self._framework)
        self._testing = ControlTestingManager(self._framework)
        self._gaps: dict[str, Soc2Gap] = {}
        self._auditor: Optional[str] = None
        self._audit_period_start: Optional[float] = None
        self._audit_period_end: Optional[float] = None

    # ---- Control Management ----

    @property
    def framework(self) -> Soc2ControlsFramework:
        """Access the controls framework (tampered attr never rides)."""
        return self._framework if type(
            getattr(self, "_framework", None)) is Soc2ControlsFramework \
            else Soc2ControlsFramework()

    @property
    def evidence(self) -> EvidenceManager:
        """Access the evidence manager (tampered or foreign-framework
        attr never rides; evidence always links this framework)."""
        manager = getattr(self, "_evidence", None)
        if type(manager) is EvidenceManager and \
                getattr(manager, "_framework", None) is self.framework:
            return manager
        return EvidenceManager(self.framework)

    @property
    def testing(self) -> ControlTestingManager:
        """Access the testing manager (tampered or foreign-framework
        attr never rides)."""
        manager = getattr(self, "_testing", None)
        if type(manager) is ControlTestingManager and \
                getattr(manager, "_framework", None) is self.framework:
            return manager
        return ControlTestingManager(self.framework)

    # ---- Gap Analysis ----

    def _clean_gap(self, row) -> Optional[Soc2Gap]:
        if self.framework.get_control(row.control_id) is None:
            return None
        description = compliance_exact_text_or_none(row.description)
        if description is None:
            return None
        return Soc2Gap(
            gap_id=row.gap_id,
            control_id=row.control_id,
            description=description,
            severity=(row.severity if type(row.severity) is str
                      and row.severity in _SEVERITIES else "medium"),
            remediation_steps=(
                compliance_exact_str_list(row.remediation_steps) or []),
            target_date=compliance_exact_epoch(row.target_date),
            owner=_opt(row.owner) or None,
            closed=row.closed is True,
            closed_at=(_past_epoch(row.closed_at)
                       if row.closed is True else None),
            auto=getattr(row, "auto", False) is True,
        )

    def _gap_rows(self) -> list:
        rows = compliance_exact_store_rows(
            getattr(self, "_gaps", None), Soc2Gap, "gap_id")
        cleaned = [self._clean_gap(row) for row in rows]
        return [g for g in cleaned if g is not None]

    def identify_gaps(self) -> list[Soc2Gap]:
        """Identify gaps once per control; re-running never duplicates
        open gaps for the same control."""
        if type(getattr(self, "_gaps", None)) is not dict:
            self._gaps = {}
        open_by_control = {g.control_id: g for g in self.get_open_gaps()}
        gaps: list[Soc2Gap] = []
        for control in self.framework.list_controls():
            if control.status not in (Soc2ControlStatus.NOT_STARTED,
                                      Soc2ControlStatus.FAILED):
                continue
            existing = open_by_control.get(control.control_id)
            if existing is not None:
                gaps.append(existing)
                continue
            if len(self._gaps) >= _CAP:
                break
            severity = "high" if control.risk_rating == "high" else "medium"
            gap = Soc2Gap(
                gap_id=str(uuid.uuid4()),
                control_id=control.control_id,
                description=(f"Control {control.control_id} - "
                             f"{control.title} is not implemented"),
                severity=severity,
                remediation_steps=[
                    f"Implement {control.title}",
                    "Address points of focus: "
                    + ", ".join(control.points_of_focus[:3]),
                    "Collect evidence of implementation",
                    "Test control operating effectiveness",
                ],
                owner=control.owner,
                auto=True,
            )
            self._gaps[gap.gap_id] = gap
            gaps.append(self._clean_gap(gap))
        return [g for g in gaps if g is not None]

    def add_gap(
        self,
        control_id: str,
        description: str,
        severity: str = "medium",
        remediation_steps: Optional[list[str]] = None,
    ) -> Soc2Gap:
        """Manually add a judged gap for a canonical control."""
        cid = compliance_exact_text(control_id, "control id")
        if self.framework.get_control(cid) is None:
            raise ValueError("invalid compliance control id")
        if type(getattr(self, "_gaps", None)) is not dict:
            self._gaps = {}
        if len(self._gaps) >= _CAP:
            raise ValueError("gap store full")
        steps = compliance_exact_str_list(remediation_steps)
        if steps is None:
            raise ValueError("invalid compliance remediation steps")
        gap = Soc2Gap(
            gap_id=str(uuid.uuid4()),
            control_id=cid,
            description=compliance_exact_text(description, "gap description"),
            severity=(severity if type(severity) is str
                      and severity in _SEVERITIES else "medium"),
            remediation_steps=steps,
        )
        self._gaps[gap.gap_id] = gap
        return gap

    def close_gap(self, gap_id: str) -> bool:
        """Close a gap once; re-close never overwrites closed_at."""
        gid = compliance_exact_id(gap_id)
        if gid is None:
            return False
        gap = exact_store_get(getattr(self, "_gaps", None), gid,
                              Soc2Gap, "gap_id")
        if gap is None or self._clean_gap(gap) is None:
            return False
        if gap.closed is True:
            return False
        gap.closed = True
        gap.closed_at = time.time()
        return True

    def get_open_gaps(self) -> list[Soc2Gap]:
        """Get judged copies of open gaps; auto-identified gaps
        resolve once their control is implemented/operating/
        not-applicable, manual gaps stay until closed."""
        resolved = (Soc2ControlStatus.IMPLEMENTED,
                    Soc2ControlStatus.OPERATING_EFFECTIVELY,
                    Soc2ControlStatus.NOT_APPLICABLE)
        out = []
        for gap in self._gap_rows():
            if gap.closed is True:
                continue
            control = self.framework.get_control(gap.control_id)
            if control is None:
                continue
            if gap.auto and control.status in resolved:
                continue
            out.append(gap)
        return out

    # ---- Compliance Reporting ----

    def generate_report(
        self, trust_principles: Optional[list[TrustPrinciple]] = None
    ) -> Soc2ComplianceReport:
        """Generate a SOC 2 report from judged canonical rows only;
        fake/tampered controls and gaps never inflate or crash it."""
        if trust_principles is None:
            principles = [
                TrustPrinciple.SECURITY,
                TrustPrinciple.AVAILABILITY,
                TrustPrinciple.CONFIDENTIALITY,
            ]
        else:
            # explicit selection judged exact; an empty selection is
            # an empty report, never silently the defaults
            judged = compliance_exact_enum_list(
                trust_principles, TrustPrinciple)
            principles = judged if judged is not None else []
        controls = [c for c in self.framework.list_controls()
                    if c.principle in principles]

        total = len(controls)
        operating = sum(1 for c in controls
                        if c.status is Soc2ControlStatus.OPERATING_EFFECTIVELY)
        implemented = sum(1 for c in controls
                          if c.status is Soc2ControlStatus.IMPLEMENTED)
        in_progress = sum(1 for c in controls
                          if c.status is Soc2ControlStatus.IN_PROGRESS)
        not_started = sum(1 for c in controls
                          if c.status is Soc2ControlStatus.NOT_STARTED)
        failed = sum(1 for c in controls
                     if c.status is Soc2ControlStatus.FAILED)
        not_applicable = sum(
            1 for c in controls
            if c.status is Soc2ControlStatus.NOT_APPLICABLE)

        by_principle: dict[str, dict[str, int]] = {}
        for principle in principles:
            p_controls = [c for c in controls if c.principle is principle]
            by_principle[principle.value] = {
                "total": len(p_controls),
                "operating_effectively": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.OPERATING_EFFECTIVELY),
                "implemented": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.IMPLEMENTED),
                "in_progress": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.IN_PROGRESS),
                "not_started": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.NOT_STARTED),
                "failed": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.FAILED),
                "not_applicable": sum(
                    1 for c in p_controls
                    if c.status is Soc2ControlStatus.NOT_APPLICABLE),
            }

        by_category: dict[str, dict[str, int]] = {}
        for control in controls:
            cat = control.category.value
            if cat not in by_category:
                by_category[cat] = {"total": 0, "implemented": 0}
            by_category[cat]["total"] += 1
            if control.status in (Soc2ControlStatus.IMPLEMENTED,
                                  Soc2ControlStatus.OPERATING_EFFECTIVELY):
                by_category[cat]["implemented"] += 1

        in_scope = {c.control_id for c in controls}
        open_gaps = [g for g in self.get_open_gaps()
                     if g.control_id in in_scope]
        high_risk_gaps = [g for g in open_gaps
                          if g.severity in ("high", "critical")]
        applicable = total - not_applicable
        score = ((operating + implemented + 0.5 * in_progress)
                 / applicable * 100 if applicable else 0)
        summary = (
            f"SOC 2 compliance report: {total} total controls. "
            f"{operating} operating effectively, {implemented} implemented, "
            f"{in_progress} in progress, {not_started} not started. "
            f"Overall score: {score:.1f}%. "
            f"{len(open_gaps)} open gaps ({len(high_risk_gaps)} high risk)."
        )
        return Soc2ComplianceReport(
            report_id=str(uuid.uuid4()),
            generated_at=time.time(),
            trust_principles=principles,
            total_controls=total,
            operating_effectively=operating,
            implemented=implemented,
            in_progress=in_progress,
            not_started=not_started,
            failed=failed,
            not_applicable=not_applicable,
            by_principle=by_principle,
            by_category=by_category,
            open_gaps=len(open_gaps),
            high_risk_gaps=len(high_risk_gaps),
            overall_score=score,
            summary=summary,
        )

    def set_audit_period(self, start: float, end: float, auditor: str) -> None:
        """Set judged audit period/auditor; reversed or garbage
        periods and secret-shaped auditors read unset."""
        start_epoch = _past_epoch(start)
        end_epoch = compliance_exact_epoch(end)
        if start_epoch is None or end_epoch is None or end_epoch < start_epoch:
            self._audit_period_start = None
            self._audit_period_end = None
        else:
            self._audit_period_start = start_epoch
            self._audit_period_end = end_epoch
        try:
            self._auditor = compliance_exact_optional(
                auditor, "auditor") or None
        except ValueError:
            self._auditor = None
