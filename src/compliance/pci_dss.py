"""
PCI DSS compliance module for Jarvis AI OS.

Implements PCI DSS (Payment Card Industry Data Security Standard)
compliance features including cardholder data environment definition,
6 goals / 12 requirements mapping, network security checks, access
control tracking, vulnerability management, testing and monitoring
records, and SAQ (Self-Assessment Questionnaire) interface.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from src.common.compliance_value import (
    compliance_answer, compliance_exact_count, compliance_exact_enum,
    compliance_exact_enum_list, compliance_exact_epoch,
    compliance_exact_id, compliance_exact_optional,
    compliance_exact_store_rows, compliance_exact_str_list,
    compliance_exact_text, compliance_exact_text_or_none,
    compliance_metadata_or_empty, exact_store_get,
)
from src.common.inventory_value import (
    inventory_filter_flag, inventory_flag, inventory_id, inventory_ip,
    inventory_name, inventory_optional_text, inventory_type,
    inventory_zone, valid_inventory_row,
)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class PciDssRequirement(str, Enum):
    """PCI DSS 12 Requirements."""

    REQ_01 = "req_01"  # Install and maintain a firewall
    REQ_02 = "req_02"  # Do not use vendor-supplied defaults
    REQ_03 = "req_03"  # Protect stored cardholder data
    REQ_04 = "req_04"  # Encrypt transmission of cardholder data
    REQ_05 = "req_05"  # Use and regularly update anti-virus
    REQ_06 = "req_06"  # Develop and maintain secure systems
    REQ_07 = "req_07"  # Restrict access to cardholder data by business need-to-know
    REQ_08 = "req_08"  # Identify users and authenticate access
    REQ_09 = "req_09"  # Restrict physical access to cardholder data
    REQ_10 = "req_10"  # Track and monitor all access
    REQ_11 = "req_11"  # Regularly test security systems and processes
    REQ_12 = "req_12"  # Maintain an information security policy


class PciDssGoal(str, Enum):
    """PCI DSS 6 Goals."""

    GOAL_1 = "goal_1"  # Build and Maintain a Secure Network and Systems
    GOAL_2 = "goal_2"  # Protect Cardholder Data
    GOAL_3 = "goal_3"  # Maintain a Vulnerability Management Program
    GOAL_4 = "goal_4"  # Implement Strong Access Control Measures
    GOAL_5 = "goal_5"  # Regularly Monitor and Test Networks
    GOAL_6 = "goal_6"  # Maintain an Information Security Policy


class CardDataType(str, Enum):
    """Types of cardholder data."""

    PAN = "pan"  # Primary Account Number
    CVV = "cvv"  # Card Verification Value
    EXPIRY = "expiry"  # Expiration date
    CARDHOLDER_NAME = "cardholder_name"
    TRACK_DATA = "track_data"  # Track 1/2 data
    PIN = "pin"  # PIN / PIN block
    SENSITIVE_AUTH = "sensitive_auth"  # Sensitive authentication data


class SaqType(str, Enum):
    """PCI DSS SAQ types."""

    SAQ_A = "A"
    SAQ_A_EP = "A-EP"
    SAQ_B = "B"
    SAQ_B_IP = "B-IP"
    SAQ_C = "C"
    SAQ_C_VT = "C-VT"
    SAQ_D = "D"
    SAQ_P2PE = "P2PE"


class CdeComponentType(str, Enum):
    """CDE component types."""

    SERVER = "server"
    DATABASE = "database"
    NETWORK_DEVICE = "network_device"
    WORKSTATION = "workstation"
    APPLICATION = "application"
    FIREWALL = "firewall"
    LOAD_BALANCER = "load_balancer"
    STORAGE = "storage"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class CdeComponent:
    """Component in the Cardholder Data Environment (CDE)."""

    component_id: str
    name: str
    component_type: CdeComponentType
    ip_address: str
    description: str = ""
    in_scope: bool = True
    in_cde: bool = True
    pci_dss_requirements: list[str] = field(default_factory=list)
    owner: str = ""
    last_scanned_at: Optional[float] = None
    last_patched_at: Optional[float] = None
    encryption_enabled: bool = False
    network_zone: str = ""  # CDE, DMZ, internal, etc.
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PciDssControl:
    """Represents a PCI DSS control/requirement."""

    requirement_id: str
    title: str
    goal: PciDssGoal
    description: str = ""
    sub_requirements: list[str] = field(default_factory=list)
    implemented: bool = False
    implementation_details: str = ""
    evidence: list[str] = field(default_factory=list)
    last_assessed_at: Optional[float] = None
    assessor: Optional[str] = None
    priority: str = "high"  # critical, high, medium, low


@dataclass
class VulnerabilityScan:
    """Record of a vulnerability scan."""

    scan_id: str
    component_id: str
    scanned_at: float = field(default_factory=lambda: time.time())
    scanner: str = ""
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    informational_count: int = 0
    scan_report_location: str = ""
    status: str = "completed"  # scheduled, running, completed, failed
    remediated: bool = False


@dataclass
class PenetrationTest:
    """Record of a penetration test."""

    test_id: str
    test_type: str  # network, application, wireless, social engineering
    conducted_at: float = field(default_factory=lambda: time.time())
    conducted_by: str = ""
    scope: str = ""
    findings_count: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    medium_findings: int = 0
    low_findings: int = 0
    report_location: str = ""
    retest_complete: bool = False
    retest_date: Optional[float] = None


@dataclass
class AccessReviewRecord:
    """Record of a PCI DSS access review (Req 7)."""

    review_id: str
    review_type: str  # periodic, on_change, termination
    conducted_at: float = field(default_factory=lambda: time.time())
    conducted_by: str = ""
    total_users_reviewed: int = 0
    access_revoked: int = 0
    exceptions_found: int = 0
    scope: str = ""  # All users, specific system, etc.
    report_location: str = ""


@dataclass
class SaqQuestion:
    """A question in the PCI DSS Self-Assessment Questionnaire."""

    question_id: str
    question_text: str
    requirement: str
    saq_types: list[SaqType] = field(default_factory=list)
    answer: Optional[bool] = None  # True = Yes, False = No, None = N/A
    compensation_control: bool = False
    notes: str = ""
    evidence_reference: str = ""


@dataclass
class PciDssComplianceReport:
    """PCI DSS compliance status report."""

    report_id: str
    generated_at: float
    total_requirements: int = 0
    fully_implemented: int = 0
    partially_implemented: int = 0
    not_implemented: int = 0
    by_goal: dict[str, dict[str, int]] = field(default_factory=dict)
    cde_components: int = 0
    open_vulnerabilities_critical: int = 0
    open_vulnerabilities_high: int = 0
    last_pen_test_date: Optional[float] = None
    last_access_review_date: Optional[float] = None
    overall_compliance_percentage: float = 0.0
    summary: str = ""


# ---------------------------------------------------------------------------
# Tampered-row sanitizers (pci-check): identity fields decide whether
# a stored row counts at all; state fields are cleaned in place so
# containers/secrets never ride back to callers or inflate reports.
# ---------------------------------------------------------------------------

_KNOWN_REQUIREMENTS = {r.value for r in PciDssRequirement}
_SCAN_STATUSES = ("scheduled", "running", "completed", "failed")
_PRIORITIES = ("critical", "high", "medium", "low")
_REVIEW_TYPES = ("periodic", "quarterly", "on_change", "termination")
_QUARTERLY_REVIEW_TYPES = ("periodic", "quarterly")
# Canonical PCI DSS shape: 12 requirements over 6 goals. Report
# denominators come from here, never from surviving store rows, so
# deleting/tampering controls cannot inflate compliance (pci-check-b).
_GOAL_TOTALS = {"goal_1": 2, "goal_2": 2, "goal_3": 2,
                "goal_4": 3, "goal_5": 2, "goal_6": 1}
_TOTAL_REQUIREMENTS = 12
_MAX_ROWS = 10000


def _clean_optional(value: Any) -> str:
    return compliance_exact_text_or_none(value) or ""


def _past_epoch(value: Any) -> Optional[float]:
    """Judged epoch not in the future (1-day clock skew), else None.

    Date fields are cleaned through here so secret containers and
    future-dated assessments/scans never ride back to callers
    (pci-check-b)."""
    epoch = compliance_exact_epoch(value)
    if epoch is None or epoch > time.time() + 86400:
        return None
    return epoch


def _clean_control(row: PciDssControl) -> bool:
    expected_goal = None
    for goal, reqs in PciDssControls.GOAL_REQUIREMENTS.items():
        if any(r.value == row.requirement_id for r in reqs):
            expected_goal = goal
    if expected_goal is None or row.goal is not expected_goal:
        return False
    if compliance_exact_text_or_none(row.title) is None:
        return False
    row.description = _clean_optional(row.description)
    row.sub_requirements = (compliance_exact_str_list(
        row.sub_requirements) or []) if type(
            row.sub_requirements) in (list, tuple) else []
    row.implemented = row.implemented is True
    row.implementation_details = _clean_optional(
        row.implementation_details)
    row.evidence = (compliance_exact_str_list(row.evidence) or []) \
        if type(row.evidence) in (list, tuple) else []
    row.last_assessed_at = _past_epoch(row.last_assessed_at)
    row.assessor = compliance_exact_text_or_none(row.assessor)
    if compliance_exact_text_or_none(row.priority) not in _PRIORITIES:
        row.priority = "medium"
    return True


def _clean_component(row: CdeComponent) -> bool:
    if not valid_inventory_row(row, CdeComponentType):
        return False
    row.description = _clean_optional(row.description)
    reqs = compliance_exact_str_list(row.pci_dss_requirements) or []
    row.pci_dss_requirements = [r for r in reqs
                                if r in _KNOWN_REQUIREMENTS]
    row.owner = _clean_optional(row.owner)
    if row.in_cde is True:
        row.in_scope = True  # in the CDE is in scope by definition
    row.last_scanned_at = _past_epoch(row.last_scanned_at)
    row.last_patched_at = _past_epoch(row.last_patched_at)
    row.encryption_enabled = row.encryption_enabled is True
    row.metadata = compliance_metadata_or_empty(row.metadata)
    return True


def _clean_scan(row: VulnerabilityScan) -> bool:
    if compliance_exact_id(row.component_id) is None:
        return False
    row.scanned_at = _past_epoch(row.scanned_at)
    row.scanner = _clean_optional(row.scanner)
    for attr in ("critical_count", "high_count", "medium_count",
                 "low_count", "informational_count"):
        setattr(row, attr, compliance_exact_count(getattr(row, attr)))
    row.scan_report_location = _clean_optional(row.scan_report_location)
    if compliance_exact_text_or_none(row.status) not in _SCAN_STATUSES:
        row.status = "failed"
    row.remediated = row.remediated is True
    return True


def _clean_pen_test(row: PenetrationTest) -> bool:
    if compliance_exact_text_or_none(row.test_type) is None:
        row.test_type = "unknown"
    row.conducted_at = _past_epoch(row.conducted_at)
    row.conducted_by = _clean_optional(row.conducted_by)
    row.scope = _clean_optional(row.scope)
    for attr in ("critical_findings", "high_findings",
                 "medium_findings", "low_findings"):
        setattr(row, attr, compliance_exact_count(getattr(row, attr)))
    row.findings_count = min(10_000_000, row.critical_findings
                             + row.high_findings + row.medium_findings
                             + row.low_findings)
    row.report_location = _clean_optional(row.report_location)
    row.retest_date = _past_epoch(row.retest_date)
    # A completed retest needs a judged date on/after the test.
    row.retest_complete = row.retest_complete is True \
        and row.conducted_at is not None \
        and row.retest_date is not None \
        and row.retest_date >= row.conducted_at
    return True


def _clean_review(row: AccessReviewRecord) -> bool:
    if compliance_exact_text_or_none(
            row.review_type, cap=256) not in _REVIEW_TYPES:
        row.review_type = "unknown"
    row.conducted_at = _past_epoch(row.conducted_at)
    row.conducted_by = _clean_optional(row.conducted_by)
    row.total_users_reviewed = compliance_exact_count(
        row.total_users_reviewed)
    row.access_revoked = min(compliance_exact_count(row.access_revoked),
                             row.total_users_reviewed)
    row.exceptions_found = min(
        compliance_exact_count(row.exceptions_found),
        row.total_users_reviewed)
    row.scope = _clean_optional(row.scope)
    row.report_location = _clean_optional(row.report_location)
    return True


def _clean_question(row: SaqQuestion) -> bool:
    if compliance_exact_text_or_none(row.question_text) is None:
        return False
    if compliance_exact_text_or_none(
            row.requirement, cap=256) not in _KNOWN_REQUIREMENTS:
        return False
    types = compliance_exact_enum_list(row.saq_types, SaqType)
    if not types:
        return False
    row.saq_types = types
    if type(row.answer) is not bool:
        row.answer = None
    row.notes = _clean_optional(row.notes)
    row.evidence_reference = _clean_optional(row.evidence_reference)
    # A compensating control needs its worksheet reference on record.
    row.compensation_control = row.compensation_control is True \
        and bool(row.notes or row.evidence_reference)
    return True


# ---------------------------------------------------------------------------
# Cardholder Data Environment (CDE) Manager
# ---------------------------------------------------------------------------


class CdeManager:
    """Manages the Cardholder Data Environment (CDE).

    Tracks all components in scope for PCI DSS, their network
    segmentation, and security status.
    """

    def __init__(self) -> None:
        self._components: dict[str, CdeComponent] = {}

    def add_component(
        self,
        name: str,
        component_type: CdeComponentType,
        ip_address: str,
        in_cde: bool = True,
        in_scope: bool = True,
        network_zone: str = "cde",
        description: str = "",
    ) -> CdeComponent:
        """Add a component to the CDE inventory (inventory_value judged)."""
        component = CdeComponent(
            component_id=str(uuid.uuid4()),
            name=inventory_name(name),
            component_type=inventory_type(component_type, CdeComponentType),
            ip_address=inventory_ip(ip_address),
            in_cde=inventory_flag(in_cde),
            in_scope=inventory_flag(in_cde) or inventory_flag(in_scope),
            network_zone=inventory_zone(network_zone),
            description=inventory_optional_text(description, "description"),
        )
        if type(self._components) is not dict:
            self._components = {}
        if len(self._components) >= _MAX_ROWS:
            raise ValueError("invalid compliance cde inventory full")
        self._components[component.component_id] = component
        return component

    def _rows(self) -> list:
        return [c for c in compliance_exact_store_rows(
            self._components, CdeComponent, "component_id")
            if _clean_component(c)]

    def get_component(self, component_id: str) -> Optional[CdeComponent]:
        """Get a component by ID; garbage id reads None, never crashes."""
        cid = inventory_id(component_id)
        row = dict.get(self._components, cid) if cid and type(
            self._components) is dict else None
        if type(row) is not CdeComponent or row.component_id != cid:
            return None
        return row if _clean_component(row) else None

    def list_components(
        self,
        in_cde_only: bool = False,
        in_scope_only: bool = False,
        component_type: Optional[CdeComponentType] = None,
        network_zone: Optional[str] = None,
    ) -> list[CdeComponent]:
        """List CDE components with optional filters."""
        components = self._rows()
        if inventory_filter_flag(in_cde_only):
            components = [c for c in components if c.in_cde is True]
        if inventory_filter_flag(in_scope_only):
            components = [c for c in components if c.in_scope is True]
        if component_type is not None:
            try:
                wanted = inventory_type(component_type, CdeComponentType)
            except ValueError:
                return []
            components = [c for c in components if c.component_type == wanted]
        if network_zone is not None:
            zone = inventory_optional_text(network_zone, "network_zone") \
                if type(network_zone) is str else ""
            if not zone:
                return []
            components = [c for c in components if c.network_zone == zone]
        return components

    def remove_from_cde(self, component_id: str, reason: str = "") -> bool:
        """Remove a component from the CDE (mark as out of scope)."""
        component = self.get_component(component_id)
        if component is None:
            return False
        component.in_cde = False
        component.in_scope = False
        text = inventory_optional_text(reason, "reason") \
            if type(reason) is str else ""
        if text:
            if type(component.metadata) is not dict:
                component.metadata = {}
            component.metadata["removal_reason"] = text
        return True

    def get_cde_summary(self) -> dict[str, Any]:
        """Get a summary of the CDE."""
        rows = self._rows()
        cde_components = [c for c in rows if c.in_cde is True]
        in_scope = [c for c in rows if c.in_scope is True]
        by_type: dict[str, int] = {}
        by_zone: dict[str, int] = {}

        for c in cde_components:
            type_name = c.component_type.value
            by_type[type_name] = by_type.get(type_name, 0) + 1
            by_zone[c.network_zone] = by_zone.get(c.network_zone, 0) + 1

        return {
            "total_components": len(rows),
            "in_cde": len(cde_components),
            "in_scope": len(in_scope),
            "by_type": by_type,
            "by_zone": by_zone,
        }


# ---------------------------------------------------------------------------
# PCI DSS Controls Framework
# ---------------------------------------------------------------------------


class PciDssControls:
    """PCI DSS 12 Requirements controls framework.

    Maps the 6 goals and 12 requirements of PCI DSS v4.0.
    """

    # Goal -> Requirements mapping
    GOAL_REQUIREMENTS: dict[PciDssGoal, list[PciDssRequirement]] = {
        PciDssGoal.GOAL_1: [PciDssRequirement.REQ_01, PciDssRequirement.REQ_02],
        PciDssGoal.GOAL_2: [PciDssRequirement.REQ_03, PciDssRequirement.REQ_04],
        PciDssGoal.GOAL_3: [PciDssRequirement.REQ_05, PciDssRequirement.REQ_06],
        PciDssGoal.GOAL_4: [PciDssRequirement.REQ_07, PciDssRequirement.REQ_08, PciDssRequirement.REQ_09],
        PciDssGoal.GOAL_5: [PciDssRequirement.REQ_10, PciDssRequirement.REQ_11],
        PciDssGoal.GOAL_6: [PciDssRequirement.REQ_12],
    }

    def __init__(self) -> None:
        self._controls: dict[str, PciDssControl] = {}
        self._init_controls()

    def _init_controls(self) -> None:
        """Initialize all 12 PCI DSS requirements."""
        requirements = [
            (PciDssRequirement.REQ_01, PciDssGoal.GOAL_1,
             "Install and maintain a firewall configuration to protect cardholder data",
             ["Firewall configuration standards",
              "Router configuration standards",
              "Internet connection restrictions",
              "DMZ implementation",
              "Personal firewall on laptops"]),
            (PciDssRequirement.REQ_02, PciDssGoal.GOAL_1,
             "Do not use vendor-supplied defaults for system passwords and other security parameters",
             ["Change default passwords",
              "Remove unnecessary default accounts",
              "Secure configuration standards",
              "Disable unnecessary functionality"]),
            (PciDssRequirement.REQ_03, PciDssGoal.GOAL_2,
             "Protect stored cardholder data",
             ["Data retention and disposal policy",
              "PAN storage limitations",
              "Sensitive authentication data not stored after authorization",
              "Mask PAN when displayed",
              "Render PAN unreadable anywhere stored",
              "Key management procedures"]),
            (PciDssRequirement.REQ_04, PciDssGoal.GOAL_2,
             "Encrypt transmission of cardholder data across open, public networks",
             ["Strong cryptography for transmission",
              "SSL/TLS implementation",
              "Trusted keys and certificates",
              "Only trusted keys accepted"]),
            (PciDssRequirement.REQ_05, PciDssGoal.GOAL_3,
             "Use and regularly update anti-virus software or programs",
             ["Anti-virus on all systems",
              "Anti-virus kept up-to-date",
              "Anti-virus actively running",
              "Anti-virus logs maintained"]),
            (PciDssRequirement.REQ_06, PciDssGoal.GOAL_3,
             "Develop and maintain secure systems and applications",
             ["Security patches installed within one month",
              "Software development security",
              "Web application firewall",
              "Code review",
              "Change control process"]),
            (PciDssRequirement.REQ_07, PciDssGoal.GOAL_4,
             "Restrict access to cardholder data by business need-to-know",
             ["Access control policy",
              "Least privilege principle",
              "Access control list",
              "Access rights reviewed periodically"]),
            (PciDssRequirement.REQ_08, PciDssGoal.GOAL_4,
             "Identify users and authenticate access to system components",
             ["Unique user IDs",
              "Strong password policy",
              "Password complexity requirements",
              "Session timeout",
              "Multi-factor authentication"]),
            (PciDssRequirement.REQ_09, PciDssGoal.GOAL_4,
             "Restrict physical access to cardholder data",
             ["Facility access controls",
              "Visitor controls",
              "Sensitive area access",
              "Media storage and access",
              "Media destruction"]),
            (PciDssRequirement.REQ_10, PciDssGoal.GOAL_5,
             "Track and monitor all access to network resources and cardholder data",
             ["Audit trail for all access to cardholder data",
              "Audit trail includes all user actions",
              "Time synchronization",
              "Secure audit trails",
              "Daily log review",
              "File integrity monitoring"]),
            (PciDssRequirement.REQ_11, PciDssGoal.GOAL_5,
             "Regularly test security systems and processes",
             ["Quarterly vulnerability scans",
              "Annual penetration testing",
              "Wireless network testing",
              "Intrusion detection systems",
              "File integrity monitoring"]),
            (PciDssRequirement.REQ_12, PciDssGoal.GOAL_6,
             "Maintain a policy that addresses information security for all personnel",
             ["Information security policy",
              "Security policy reviewed annually",
              "Security awareness program",
              "Incident response plan",
              "Acceptable use policy",
              "Background checks"]),
        ]

        for req_id, goal, title, sub_reqs in requirements:
            self._controls[req_id.value] = PciDssControl(
                requirement_id=req_id.value,
                title=title,
                goal=goal,
                sub_requirements=sub_reqs,
            )

    def get_control(self, requirement_id: str) -> Optional[PciDssControl]:
        """Get a known control; fake/tampered-identity rows read None."""
        row = exact_store_get(
            self._controls, compliance_exact_id(requirement_id) or "",
            PciDssControl, "requirement_id")
        return row if row is not None and _clean_control(row) else None

    def _rows(self) -> list:
        return [c for c in compliance_exact_store_rows(
            self._controls, PciDssControl, "requirement_id")
            if _clean_control(c)]

    def list_controls(
        self,
        goal: Optional[PciDssGoal] = None,
        implemented_only: bool = False,
    ) -> list[PciDssControl]:
        """List controls; garbage goal reads empty, only exact True
        implemented counts (tampered rows skipped)."""
        controls = self._rows()
        if goal is not None:
            judged = compliance_exact_enum(goal, PciDssGoal)
            if judged is None:
                return []
            controls = [c for c in controls if c.goal is judged]
        if implemented_only is True:
            controls = [c for c in controls if c.implemented is True]
        return controls

    def mark_implemented(
        self, requirement_id: str, details: str = "", evidence: Optional[str] = None
    ) -> bool:
        """Mark a requirement as implemented."""
        control = self.get_control(requirement_id)
        if control is None:
            return False
        try:
            details = compliance_exact_optional(details, "details")
            evidence = compliance_exact_optional(evidence, "evidence")
        except ValueError:
            return False
        control.implemented = True
        control.implementation_details = details
        control.last_assessed_at = time.time()
        if evidence:
            judged = (compliance_exact_str_list(control.evidence)
                      or []) if type(control.evidence) in (
                          list, tuple) else []
            judged.append(evidence)
            control.evidence = judged[-200:]
        return True

    def get_requirements_for_goal(self, goal: PciDssGoal) -> list[PciDssControl]:
        """Get all requirements for a specific goal."""
        judged = compliance_exact_enum(goal, PciDssGoal)
        if judged is None:
            return []
        req_ids = self.GOAL_REQUIREMENTS.get(judged, [])
        out = []
        for req in req_ids:
            control = self.get_control(req.value)
            if control is not None and control.goal is judged:
                out.append(control)
        return out


# ---------------------------------------------------------------------------
# Vulnerability Management (PCI DSS Req 5, 6, 11)
# ---------------------------------------------------------------------------


class PciVulnerabilityManager:
    """Manages PCI DSS vulnerability management."""

    def __init__(self) -> None:
        self._scans: dict[str, VulnerabilityScan] = {}
        self._pen_tests: dict[str, PenetrationTest] = {}

    def record_scan(
        self,
        component_id: str,
        scanner: str = "",
        critical: int = 0,
        high: int = 0,
        medium: int = 0,
        low: int = 0,
        informational: int = 0,
        report_location: str = "",
    ) -> VulnerabilityScan:
        """Record a vulnerability scan result (shapes judged)."""
        judged_id = compliance_exact_id(component_id)
        if judged_id is None:
            raise ValueError("invalid compliance component_id")
        scan = VulnerabilityScan(
            scan_id=str(uuid.uuid4()),
            component_id=judged_id,
            scanner=compliance_exact_optional(scanner, "scanner"),
            critical_count=compliance_exact_count(critical),
            high_count=compliance_exact_count(high),
            medium_count=compliance_exact_count(medium),
            low_count=compliance_exact_count(low),
            informational_count=compliance_exact_count(informational),
            scan_report_location=compliance_exact_optional(
                report_location, "report_location"),
        )
        if type(self._scans) is not dict:
            self._scans = {}
        if len(self._scans) >= _MAX_ROWS:
            raise ValueError("invalid compliance scan store full")
        self._scans[scan.scan_id] = scan
        return scan

    def record_penetration_test(
        self,
        test_type: str,
        conducted_by: str = "",
        scope: str = "",
        critical: int = 0,
        high: int = 0,
        medium: int = 0,
        low: int = 0,
        report_location: str = "",
    ) -> PenetrationTest:
        """Record a penetration test result (shapes judged)."""
        counts = [compliance_exact_count(v)
                  for v in (critical, high, medium, low)]
        test = PenetrationTest(
            test_id=str(uuid.uuid4()),
            test_type=compliance_exact_text(test_type, "test_type"),
            conducted_by=compliance_exact_optional(
                conducted_by, "conducted_by"),
            scope=compliance_exact_optional(scope, "scope"),
            findings_count=min(10_000_000, sum(counts)),
            critical_findings=counts[0],
            high_findings=counts[1],
            medium_findings=counts[2],
            low_findings=counts[3],
            report_location=compliance_exact_optional(
                report_location, "report_location"),
        )
        if type(self._pen_tests) is not dict:
            self._pen_tests = {}
        if len(self._pen_tests) >= _MAX_ROWS:
            raise ValueError("invalid compliance pen test store full")
        self._pen_tests[test.test_id] = test
        return test

    def _scan_rows(self) -> list:
        return [s for s in compliance_exact_store_rows(
            self._scans, VulnerabilityScan, "scan_id")
            if _clean_scan(s)]

    def _pen_rows(self) -> list:
        return [t for t in compliance_exact_store_rows(
            self._pen_tests, PenetrationTest, "test_id")
            if _clean_pen_test(t)]

    def _open_scans(self) -> list:
        """Scans whose findings are still open, per component.

        The latest completed scan for a component supersedes earlier
        ones (a clean rescan clears, findings are never double
        counted across scans); with no completed scan, unremediated
        scans count fail-closed so a failed scan cannot hide them.
        """
        by_component: dict[str, list] = {}
        for scan in self._scan_rows():
            by_component.setdefault(scan.component_id, []).append(scan)
        open_scans = []
        for scans in by_component.values():
            completed = [s for s in scans if s.status == "completed"]
            if completed:
                latest = completed[-1]
                if latest.remediated is not True:
                    open_scans.append(latest)
            else:
                open_scans.extend(
                    s for s in scans if s.remediated is not True)
        return open_scans

    def get_open_high_critical(self) -> int:
        """Open high/critical count from each component's latest
        completed scan; tampered counts read judged."""
        return min(10_000_000, sum(
            compliance_exact_count(s.critical_count)
            + compliance_exact_count(s.high_count)
            for s in self._open_scans()))

    def get_last_quarterly_scans(self) -> list[VulnerabilityScan]:
        """Scans from the last quarter (future/garbage dates skipped)."""
        now = time.time()
        floor = now - (90 * 24 * 60 * 60)
        out = []
        for s in self._scan_rows():
            scanned = compliance_exact_epoch(s.scanned_at)
            if s.status == "completed" and scanned is not None \
                    and floor <= scanned <= now + 86400:
                out.append(s)
        return out

    def get_last_annual_pen_test(self) -> Optional[PenetrationTest]:
        """Most recent penetration test inside the annual window;
        older/garbage/future-dated tests never read as current."""
        now = time.time()
        floor = now - (365 * 24 * 60 * 60)
        best = None
        best_at = -1.0
        for test in self._pen_rows():
            conducted = compliance_exact_epoch(test.conducted_at)
            if conducted is not None and floor <= conducted \
                    <= now + 86400 and conducted > best_at:
                best, best_at = test, conducted
        return best

    def mark_scan_remediated(self, scan_id: str) -> bool:
        """Mark a scan remediated once; garbage id reads False."""
        scan = exact_store_get(
            self._scans, compliance_exact_id(scan_id) or "",
            VulnerabilityScan, "scan_id")
        if scan is None or not _clean_scan(scan) \
                or scan.remediated is True:
            return False
        scan.remediated = True
        return True


# ---------------------------------------------------------------------------
# Access Control Tracking (PCI DSS Req 7, 8)
# ---------------------------------------------------------------------------


class PciAccessControlManager:
    """Manages PCI DSS access control tracking (Requirements 7 & 8)."""

    def __init__(self) -> None:
        self._access_reviews: dict[str, AccessReviewRecord] = {}

    def record_access_review(
        self,
        review_type: str,
        conducted_by: str = "",
        total_users: int = 0,
        access_revoked: int = 0,
        exceptions_found: int = 0,
        scope: str = "",
    ) -> AccessReviewRecord:
        """Record a periodic access review (shapes judged)."""
        judged_type = compliance_exact_text(review_type, "review_type")
        if judged_type not in _REVIEW_TYPES:
            raise ValueError("invalid compliance review_type")
        review = AccessReviewRecord(
            review_id=str(uuid.uuid4()),
            review_type=judged_type,
            conducted_by=compliance_exact_optional(
                conducted_by, "conducted_by"),
            total_users_reviewed=compliance_exact_count(total_users),
            access_revoked=min(compliance_exact_count(access_revoked),
                               compliance_exact_count(total_users)),
            exceptions_found=min(
                compliance_exact_count(exceptions_found),
                compliance_exact_count(total_users)),
            scope=compliance_exact_optional(scope, "scope"),
        )
        if type(self._access_reviews) is not dict:
            self._access_reviews = {}
        if len(self._access_reviews) >= _MAX_ROWS:
            raise ValueError("invalid compliance review store full")
        self._access_reviews[review.review_id] = review
        return review

    def get_last_review(self, review_type: Optional[str] = None) -> Optional[AccessReviewRecord]:
        """Most recent access review (garbage/future dates skipped)."""
        judged_type = None
        if review_type is not None:
            judged_type = compliance_exact_text_or_none(
                review_type, cap=256)
            if judged_type is None:
                return None
        now = time.time()
        best = None
        best_at = -1.0
        for review in [r for r in compliance_exact_store_rows(
                self._access_reviews, AccessReviewRecord, "review_id")
                if _clean_review(r)]:
            if judged_type is not None and not (
                    type(review.review_type) is str
                    and review.review_type == judged_type):
                continue
            conducted = compliance_exact_epoch(review.conducted_at)
            if conducted is not None and conducted <= now + 86400 \
                    and conducted > best_at:
                best, best_at = review, conducted
        return best

    def is_quarterly_review_current(self) -> bool:
        """Periodic/quarterly review within 90 days; termination or
        on-change reviews never satisfy the quarterly duty."""
        for kind in _QUARTERLY_REVIEW_TYPES:
            last = self.get_last_review(kind)
            if last is None:
                continue
            conducted = compliance_exact_epoch(last.conducted_at)
            if conducted is not None and \
                    0 <= time.time() - conducted <= (90 * 24 * 60 * 60):
                return True
        return False


# ---------------------------------------------------------------------------
# SAQ Interface
# ---------------------------------------------------------------------------


class SaqManager:
    """PCI DSS Self-Assessment Questionnaire interface."""

    def __init__(self, saq_type: SaqType = SaqType.SAQ_D) -> None:
        self._saq_type = compliance_exact_enum(
            saq_type, SaqType) or SaqType.SAQ_D
        self._questions: dict[str, SaqQuestion] = {}
        self._merchant_name: str = ""
        self._dba: str = ""
        self._merchant_id: str = ""

    def add_question(
        self,
        question_id: str,
        question_text: str,
        requirement: str,
        saq_types: list[SaqType],
    ) -> SaqQuestion:
        """Add a SAQ question; duplicates never overwrite answers."""
        judged_id = compliance_exact_id(question_id)
        types = compliance_exact_enum_list(saq_types, SaqType)
        judged_req = compliance_exact_text_or_none(requirement, cap=256)
        if judged_id is None or not types \
                or judged_req not in _KNOWN_REQUIREMENTS:
            raise ValueError("invalid compliance saq question")
        if type(self._questions) is not dict:
            self._questions = {}
        if judged_id in self._questions:
            raise ValueError("duplicate compliance saq question")
        if len(self._questions) >= _MAX_ROWS:
            raise ValueError("invalid compliance saq store full")
        question = SaqQuestion(
            question_id=judged_id,
            question_text=compliance_exact_text(
                question_text, "question_text"),
            requirement=judged_req,
            saq_types=types,
        )
        self._questions[judged_id] = question
        return question

    def answer_question(
        self,
        question_id: str,
        answer: bool,
        compensation_control: bool = False,
        notes: str = "",
        evidence: str = "",
    ) -> bool:
        """Answer a SAQ question; only exact bool answers count."""
        question = exact_store_get(
            self._questions, compliance_exact_id(question_id) or "",
            SaqQuestion, "question_id")
        judged_answer = compliance_answer(answer)
        if question is None or not _clean_question(question) \
                or judged_answer is None:
            return False
        try:
            judged_notes = compliance_exact_optional(notes, "notes")
            judged_evidence = compliance_exact_optional(
                evidence, "evidence")
        except ValueError:
            return False
        if compensation_control is True \
                and not (judged_notes or judged_evidence):
            return False  # compensating control needs its reference
        question.answer = judged_answer
        question.compensation_control = compensation_control is True
        question.notes = judged_notes
        question.evidence_reference = judged_evidence
        return True

    def get_questions_for_saq(self, saq_type: Optional[SaqType] = None) -> list[SaqQuestion]:
        """Questions applicable to a SAQ type (garbage reads empty)."""
        if saq_type is None:
            target = compliance_exact_enum(self._saq_type, SaqType)
        else:
            target = compliance_exact_enum(saq_type, SaqType)
        if target is None:
            return []
        out = []
        for q in compliance_exact_store_rows(
                self._questions, SaqQuestion, "question_id"):
            if _clean_question(q) and target in q.saq_types:
                out.append(q)
        return out

    def get_completion_percentage(self) -> float:
        """SAQ completion percentage (exact bool answers only)."""
        questions = self.get_questions_for_saq()
        if not questions:
            return 0.0
        answered = sum(1 for q in questions
                       if compliance_answer(q.answer) is not None)
        return (answered / len(questions)) * 100

    def get_yes_percentage(self) -> float:
        """Percentage of exact Yes answers among answered."""
        questions = self.get_questions_for_saq()
        answered = [q for q in questions
                    if compliance_answer(q.answer) is not None]
        if not answered:
            return 0.0
        yes_count = sum(1 for q in answered if q.answer is True)
        return (yes_count / len(answered)) * 100


# ---------------------------------------------------------------------------
# PCI DSS Compliance Manager
# ---------------------------------------------------------------------------


class PciDssComplianceManager:
    """Main PCI DSS compliance manager.

    Coordinates CDE management, controls, vulnerability management,
    access reviews, and compliance reporting.
    """

    def __init__(self) -> None:
        self._cde = CdeManager()
        self._controls = PciDssControls()
        self._vulnerability = PciVulnerabilityManager()
        self._access = PciAccessControlManager()
        self._saq = SaqManager()
        self._merchant_level: str = ""  # Level 1-4

    @property
    def cde(self) -> CdeManager:
        return self._cde if type(self._cde) is CdeManager else CdeManager()

    @property
    def controls(self) -> PciDssControls:
        return self._controls if type(self._controls) is PciDssControls else PciDssControls()

    @property
    def vulnerability(self) -> PciVulnerabilityManager:
        return self._vulnerability if type(self._vulnerability) is PciVulnerabilityManager else PciVulnerabilityManager()

    @property
    def access_control(self) -> PciAccessControlManager:
        return self._access if type(self._access) is PciAccessControlManager else PciAccessControlManager()

    @property
    def saq(self) -> SaqManager:
        return self._saq if type(self._saq) is SaqManager else SaqManager()

    def generate_report(self) -> PciDssComplianceReport:
        """Generate a PCI DSS compliance status report (judged rows;
        tampered managers/rows never crash or inflate)."""
        controls_mgr = self._controls if type(
            self._controls) is PciDssControls else PciDssControls()
        cde_mgr = self._cde if type(self._cde) is CdeManager \
            else CdeManager()
        vuln_mgr = self._vulnerability if type(
            self._vulnerability) is PciVulnerabilityManager \
            else PciVulnerabilityManager()
        access_mgr = self._access if type(
            self._access) is PciAccessControlManager \
            else PciAccessControlManager()
        all_controls = controls_mgr.list_controls()
        implemented = [c for c in all_controls
                       if c.implemented is True]
        by_goal: dict[str, dict[str, int]] = {}
        for goal in PciDssGoal:
            goal_controls = controls_mgr.get_requirements_for_goal(goal)
            by_goal[goal.value] = {
                "total": _GOAL_TOTALS[goal.value],
                "implemented": min(_GOAL_TOTALS[goal.value], sum(
                    1 for c in goal_controls if c.implemented is True)),
            }
        cde_summary = cde_mgr.get_cde_summary()
        last_pen_test = vuln_mgr.get_last_annual_pen_test()
        last_access_review = access_mgr.get_last_review()
        implemented_count = min(_TOTAL_REQUIREMENTS, len(implemented))
        compliance_pct = implemented_count / _TOTAL_REQUIREMENTS * 100
        open_scans = vuln_mgr._open_scans()
        open_critical = min(10_000_000, sum(
            compliance_exact_count(s.critical_count)
            for s in open_scans))
        open_high = min(10_000_000, sum(
            compliance_exact_count(s.high_count) for s in open_scans))
        summary = (
            f"PCI DSS compliance report: {_TOTAL_REQUIREMENTS} requirements, "
            f"{implemented_count} implemented ({compliance_pct:.1f}%). "
            f"CDE has {cde_summary['in_cde']} components. "
            f"{vuln_mgr.get_open_high_critical()} open high/critical vulnerabilities."
        )
        return PciDssComplianceReport(
            report_id=str(uuid.uuid4()),
            generated_at=time.time(),
            total_requirements=_TOTAL_REQUIREMENTS,
            fully_implemented=implemented_count,
            partially_implemented=0,
            not_implemented=_TOTAL_REQUIREMENTS - implemented_count,
            by_goal=by_goal,
            cde_components=compliance_exact_count(
                cde_summary.get("in_cde")),
            open_vulnerabilities_critical=open_critical,
            open_vulnerabilities_high=open_high,
            last_pen_test_date=compliance_exact_epoch(
                last_pen_test.conducted_at) if last_pen_test else None,
            last_access_review_date=compliance_exact_epoch(
                last_access_review.conducted_at)
            if last_access_review else None,
            overall_compliance_percentage=compliance_pct,
            summary=summary,
        )
