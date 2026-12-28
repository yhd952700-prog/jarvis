"""
Compliance registry for Jarvis AI OS.

Provides a unified registry for compliance frameworks, tracking
compliance status, generating reports, gap analysis, cross-framework
control mapping, evidence collection and management, and compliance
dashboard data.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from src.common.compliance_value import (
    compliance_approved,
    compliance_control_ids,
    compliance_enum,
    compliance_exact_store_rows,
    compliance_exact_text_or_none,
    compliance_id,
    compliance_limit,
    compliance_optional_text,
    compliance_priority,
    compliance_text,
    exact_row_fields,
    exact_store_get,
    valid_enum_member,
)
from src.common.callback_value import judged_callbacks, register_callback
from src.common.listeners import ListenerRegistryMixin


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class ComplianceFramework(str, Enum):
    """Supported compliance frameworks."""

    GDPR = "gdpr"
    HIPAA = "hipaa"
    SOC2 = "soc2"
    ISO27001 = "iso27001"
    PCI_DSS = "pci_dss"


class ControlStatus(str, Enum):
    """Status of a control implementation."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    IMPLEMENTED = "implemented"
    EVIDENCE_COLLECTED = "evidence_collected"
    CERTIFIED = "certified"
    NOT_APPLICABLE = "not_applicable"
    FAILED = "failed"


class EvidenceStatus(str, Enum):
    """Status of evidence collection."""

    NEEDED = "needed"
    REQUESTED = "requested"
    COLLECTED = "collected"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    EXPIRED = "expired"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class ComplianceControl:
    """A unified compliance control mapped across frameworks."""

    control_id: str
    title: str
    description: str
    framework: ComplianceFramework
    framework_control_id: str  # ID within the framework (e.g., "A.5.1", "CC6.1")
    category: str = ""
    status: ControlStatus = ControlStatus.NOT_STARTED
    mapped_controls: list[str] = field(default_factory=list)  # Cross-framework mapping
    evidence_ids: list[str] = field(default_factory=list)
    owner: Optional[str] = None
    priority: str = "medium"  # critical, high, medium, low
    last_updated: float = field(default_factory=lambda: time.time())
    implementation_details: str = ""
    notes: str = ""


@dataclass
class EvidenceRecord:
    """Evidence record for compliance controls."""

    evidence_id: str
    title: str
    description: str = ""
    evidence_type: str = ""  # policy, screenshot, log, report, etc.
    status: EvidenceStatus = EvidenceStatus.NEEDED
    control_ids: list[str] = field(default_factory=list)
    collected_at: Optional[float] = None
    collected_by: str = ""
    location: str = ""
    expiration_date: Optional[float] = None
    reviewer: Optional[str] = None
    reviewed_at: Optional[float] = None
    file_size: int = 0
    file_format: str = ""


@dataclass
class GapFinding:
    """A compliance gap finding."""

    gap_id: str
    control_id: str
    framework: ComplianceFramework
    description: str
    severity: str = "medium"  # critical, high, medium, low
    remediation_steps: list[str] = field(default_factory=list)
    target_date: Optional[float] = None
    owner: Optional[str] = None
    status: str = "open"  # open, in_progress, closed
    created_at: float = field(default_factory=lambda: time.time())
    closed_at: Optional[float] = None


@dataclass
class ComplianceReport:
    """A comprehensive compliance report."""

    report_id: str
    generated_at: float
    frameworks: list[ComplianceFramework]
    total_controls: int = 0
    controls_by_status: dict[str, int] = field(default_factory=dict)
    controls_by_framework: dict[str, dict[str, int]] = field(default_factory=dict)
    evidence_status: dict[str, int] = field(default_factory=dict)
    open_gaps: int = 0
    critical_gaps: int = 0
    high_gaps: int = 0
    overall_compliance_score: float = 0.0
    framework_scores: dict[str, float] = field(default_factory=dict)
    summary: str = ""
    recommendations: list[str] = field(default_factory=list)


@dataclass
class DashboardData:
    """Compliance dashboard summary data."""

    overall_score: float
    total_controls: int
    implemented_controls: int
    open_gaps: int
    critical_gaps: int
    evidence_needed: int
    evidence_collected: int
    framework_scores: dict[str, float]
    recent_activities: list[dict[str, Any]] = field(default_factory=list)
    upcoming_deadlines: list[dict[str, Any]] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Compliance Registry
# ---------------------------------------------------------------------------


class ComplianceRegistry(ListenerRegistryMixin):
    """Central registry for all compliance frameworks and controls.

    Provides cross-framework control mapping, unified status tracking,
    evidence management, gap analysis, and compliance reporting.
    """

    def __init__(self) -> None:
        self._controls: dict[str, ComplianceControl] = {}
        self._evidence: dict[str, EvidenceRecord] = {}
        self._gaps: dict[str, GapFinding] = {}
        self._frameworks: dict[ComplianceFramework, bool] = {
            f: False for f in ComplianceFramework
        }
        self._activity_log: list[dict[str, Any]] = []
        self._listeners: list[Callable[[dict[str, Any]], None]] = []

    # compliance-check-c: exact store/identity rows only; evil
    # stores, duplicate-identity rows and evil-eq fields fabricate
    # nothing and never double-count.
    def _control_rows(self) -> list:
        return compliance_exact_store_rows(
            self._controls, ComplianceControl, "control_id")

    def _evidence_rows(self) -> list:
        return compliance_exact_store_rows(
            self._evidence, EvidenceRecord, "evidence_id")

    def _gap_rows(self) -> list:
        return compliance_exact_store_rows(
            self._gaps, GapFinding, "gap_id")

    @staticmethod
    def _field(row: Any, name: str) -> Any:
        return exact_row_fields(row, type(row)).get(name)

    # ---- Framework Registration ----

    def _set_framework(
        self, framework: ComplianceFramework, *, active: bool
    ) -> None:
        """框架开关唯一判定（backend-five25）：register/unregister
        此前逐字复制状态+活动日志。"""
        if type(self._frameworks) is not dict:
            self._frameworks = {}
        self._frameworks[framework] = active
        action = "framework_registered" if active else "framework_unregistered"
        self._log_activity(action, {"framework": framework.value})

    def register_framework(self, framework: ComplianceFramework) -> None:
        """Register a compliance framework as active."""
        self._set_framework(
            compliance_enum(framework, ComplianceFramework, "framework"),
            active=True)

    def unregister_framework(self, framework: ComplianceFramework) -> None:
        """Unregister a compliance framework."""
        self._set_framework(
            compliance_enum(framework, ComplianceFramework, "framework"),
            active=False)

    def is_framework_active(self, framework: ComplianceFramework) -> bool:
        """Check if a framework is active."""
        try:
            framework = compliance_enum(
                framework, ComplianceFramework, "framework")
        except ValueError:
            return False
        if type(self._frameworks) is not dict:
            return False
        return dict.get(self._frameworks, framework) is True

    def list_active_frameworks(self) -> list[ComplianceFramework]:
        """List all active frameworks (exact True only)."""
        if type(self._frameworks) is not dict:
            return []
        from itertools import islice

        return [f for f, active in islice(dict.items(self._frameworks), 100)
                if type(f) is ComplianceFramework and active is True]

    # ---- Control Management ----

    def register_control(
        self,
        control_id: str,
        title: str,
        description: str,
        framework: ComplianceFramework,
        framework_control_id: str,
        category: str = "",
        priority: str = "medium",
        owner: Optional[str] = None,
    ) -> ComplianceControl:
        """Register a compliance control."""
        cid = compliance_id(control_id)
        if cid is None:
            raise ValueError("invalid compliance control_id")
        if type(self._controls) is not dict:
            self._controls = {}
        if exact_store_get(self._controls, cid,
                           ComplianceControl, "control_id") is not None:
            # Re-registering must not wipe collected evidence linkage.
            raise ValueError("duplicate compliance control_id")
        control_id = cid
        framework = compliance_enum(framework, ComplianceFramework,
                                    "framework")
        control = ComplianceControl(
            control_id=control_id,
            title=compliance_text(title, "title"),
            description=compliance_optional_text(description, "description"),
            framework=framework,
            framework_control_id=compliance_text(
                framework_control_id, "framework_control_id"),
            category=compliance_optional_text(category, "category"),
            priority=compliance_priority(priority),
            owner=compliance_id(owner),
        )
        self._controls[control_id] = control
        self._log_activity("control_registered", {"control_id": control_id, "framework": framework.value})
        return control

    def get_control(self, control_id: str) -> Optional[ComplianceControl]:
        """Get a control by ID."""
        cid = compliance_id(control_id)
        return exact_store_get(self._controls, cid,
                               ComplianceControl, "control_id") \
            if cid else None

    def list_controls(
        self,
        framework: Optional[ComplianceFramework] = None,
        status: Optional[ControlStatus] = None,
        category: Optional[str] = None,
        owner: Optional[str] = None,
    ) -> list[ComplianceControl]:
        """List controls with optional exact filters; garbage
        filters match nothing, evil-eq never matches all."""
        controls = self._control_rows()
        if framework is not None:
            try:
                framework = compliance_enum(
                    framework, ComplianceFramework, "framework")
            except ValueError:
                return []
            controls = [c for c in controls
                        if self._field(c, "framework") is framework]
        if status is not None:
            try:
                status = compliance_enum(status, ControlStatus, "status")
            except ValueError:
                return []
            controls = [c for c in controls
                        if self._field(c, "status") is status]
        if category is not None:
            judged = compliance_exact_text_or_none(category)
            if judged is None:
                return []
            controls = [c for c in controls
                        if self._field(c, "category") == judged
                        and type(self._field(c, "category")) is str]
        if owner is not None:
            judged = compliance_id(owner)
            if judged is None:
                return []
            controls = [c for c in controls
                        if type(self._field(c, "owner")) is str
                        and self._field(c, "owner") == judged]
        return controls

    def update_control_status(
        self, control_id: str, status: ControlStatus, details: str = ""
    ) -> bool:
        """Update a control's implementation status."""
        control = self.get_control(control_id)
        if control is None:
            return False
        try:
            status = compliance_enum(status, ControlStatus, "status")
            details = compliance_optional_text(details, "details")
        except ValueError:
            return False
        control.status = status
        control.last_updated = time.time()
        if details:
            control.implementation_details = details
        self._log_activity(
            "control_status_updated",
            {"control_id": control_id, "new_status": status.value},
        )
        return True

    def set_control_owner(self, control_id: str, owner: str) -> bool:
        """Assign an owner to a control."""
        control = self.get_control(control_id)
        owner = compliance_id(owner)
        if control is None or owner is None:
            return False
        control.owner = owner
        control.last_updated = time.time()
        return True

    # ---- Cross-Framework Mapping ----

    def map_controls(self, control_id_1: str, control_id_2: str) -> bool:
        """Create a bidirectional mapping between two controls."""
        c1 = self.get_control(control_id_1)
        c2 = self.get_control(control_id_2)
        control_id_1, control_id_2 = compliance_id(control_id_1), compliance_id(control_id_2)
        if c1 is None or c2 is None:
            return False
        for control, other in ((c1, control_id_2), (c2, control_id_1)):
            mapped = compliance_control_ids(
                self._field(control, "mapped_controls"))
            if other not in mapped:
                mapped.append(other)
            control.mapped_controls = mapped
        self._log_activity(
            "controls_mapped",
            {"control_1": control_id_1, "control_2": control_id_2},
        )
        return True

    def get_mapped_controls(
        self, control_id: str, target_framework: Optional[ComplianceFramework] = None
    ) -> list[ComplianceControl]:
        """Get controls mapped to the given control, optionally filtered."""
        control = self.get_control(control_id)
        if control is None:
            return []
        target = None
        if target_framework is not None:
            try:
                target = compliance_enum(
                    target_framework, ComplianceFramework, "framework")
            except ValueError:
                return []
        mapped = []
        for mapped_id in compliance_control_ids(
                self._field(control, "mapped_controls")):
            mapped_control = self.get_control(mapped_id)
            if mapped_control is None:
                continue
            if target is not None and \
                    self._field(mapped_control, "framework") is not target:
                continue
            mapped.append(mapped_control)
        return mapped

    def get_common_controls(
        self, framework_1: ComplianceFramework, framework_2: ComplianceFramework
    ) -> list[tuple[ComplianceControl, ComplianceControl]]:
        """Get all control mappings between two frameworks."""
        pairs = []
        for control in self.list_controls(framework=framework_1):
            mapped = self.get_mapped_controls(control.control_id, framework_2)
            for m in mapped:
                pairs.append((control, m))
        return pairs

    # ---- Evidence Management ----

    def add_evidence(
        self,
        title: str,
        description: str = "",
        evidence_type: str = "",
        control_ids: Optional[list[str]] = None,
        location: str = "",
        collected_by: str = "",
    ) -> EvidenceRecord:
        """Add evidence for one or more controls."""
        title = compliance_text(title, "title")
        evidence = EvidenceRecord(
            evidence_id=str(uuid.uuid4()),
            title=title,
            description=compliance_optional_text(description, "description"),
            evidence_type=compliance_optional_text(
                evidence_type, "evidence_type"),
            status=EvidenceStatus.COLLECTED,
            control_ids=compliance_control_ids(control_ids),
            collected_at=time.time(),
            collected_by=compliance_optional_text(
                collected_by, "collected_by"),
            location=compliance_optional_text(location, "location"),
        )
        if type(self._evidence) is not dict:
            self._evidence = {}
        self._evidence[evidence.evidence_id] = evidence

        # Link to controls (exact rows/fields only)
        for control_id in evidence.control_ids:
            control = self.get_control(control_id)
            if control is not None:
                ids = compliance_control_ids(
                    self._field(control, "evidence_ids"))
                if evidence.evidence_id not in ids:
                    ids.append(evidence.evidence_id)
                    control.evidence_ids = ids
                if self._field(control, "status") is \
                        ControlStatus.NOT_STARTED:
                    control.status = ControlStatus.EVIDENCE_COLLECTED

        self._log_activity(
            "evidence_added",
            {"evidence_id": evidence.evidence_id, "title": title},
        )
        return evidence

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceRecord]:
        """Get evidence by ID."""
        eid = compliance_id(evidence_id)
        return exact_store_get(self._evidence, eid,
                               EvidenceRecord, "evidence_id") \
            if eid else None

    def list_evidence(
        self,
        control_id: Optional[str] = None,
        status: Optional[EvidenceStatus] = None,
        evidence_type: Optional[str] = None,
    ) -> list[EvidenceRecord]:
        """List evidence with optional exact filters."""
        evidence = self._evidence_rows()
        if control_id is not None:
            cid = compliance_id(control_id)
            if cid is None:
                return []
            evidence = [e for e in evidence
                        if cid in compliance_control_ids(
                            self._field(e, "control_ids"))]
        if status is not None:
            try:
                status = compliance_enum(status, EvidenceStatus, "status")
            except ValueError:
                return []
            evidence = [e for e in evidence
                        if self._field(e, "status") is status]
        if evidence_type is not None:
            etype = compliance_exact_text_or_none(evidence_type)
            if etype is None:
                return []
            evidence = [e for e in evidence
                        if type(self._field(e, "evidence_type")) is str
                        and self._field(e, "evidence_type") == etype]
        return evidence

    def review_evidence(self, evidence_id: str, reviewer: str, approved: bool) -> bool:
        """Review evidence and mark as approved or rejected."""
        evidence = self.get_evidence(evidence_id)
        reviewer = compliance_id(reviewer)
        if evidence is None or reviewer is None:
            return False
        evidence.reviewer = reviewer
        evidence.reviewed_at = time.time()
        evidence.status = (
            EvidenceStatus.APPROVED if compliance_approved(approved)
            else EvidenceStatus.NEEDED
        )
        return True

    # ---- Gap Analysis ----

    def identify_gaps(self) -> list[GapFinding]:
        """Identify all compliance gaps (non-implemented controls).

        Tampered/secret fields are neutralized, never ride into
        gap descriptions or remediation steps."""
        gaps = []
        if type(self._gaps) is not dict:
            self._gaps = {}
        for control in self._control_rows():
            status = self._field(control, "status")
            framework = self._field(control, "framework")
            if not valid_enum_member(status, ControlStatus):
                continue
            if not valid_enum_member(framework, ComplianceFramework):
                continue
            if status in (ControlStatus.NOT_STARTED, ControlStatus.FAILED):
                title = compliance_exact_text_or_none(
                    self._field(control, "title")) or "control"
                fcid = compliance_exact_text_or_none(
                    self._field(control, "framework_control_id"),
                    cap=256) or "control"
                description = compliance_exact_text_or_none(
                    self._field(control, "description")) or ""
                priority = self._field(control, "priority")
                gap = GapFinding(
                    gap_id=str(uuid.uuid4()),
                    control_id=control.control_id,
                    framework=framework,
                    description=f"Control {fcid} - {title}: {status.value}",
                    severity=priority if type(priority) is str
                    and priority in ("high", "critical") else "medium",
                    remediation_steps=[
                        f"Implement control: {title}",
                        f"Review requirements: {description[:100]}",
                        "Collect evidence of implementation",
                    ],
                    owner=compliance_id(self._field(control, "owner")),
                )
                self._gaps[gap.gap_id] = gap
                gaps.append(gap)
        return gaps

    def add_gap(
        self,
        control_id: str,
        description: str,
        severity: str = "medium",
        remediation_steps: Optional[list[str]] = None,
    ) -> GapFinding:
        """Manually add a gap finding."""
        control = self.get_control(control_id)
        cid = compliance_id(control_id)
        if cid is None:
            raise ValueError("invalid compliance control_id")
        stored = self._field(control, "framework") if control else None
        framework = stored if valid_enum_member(
            stored, ComplianceFramework) else ComplianceFramework.GDPR
        gap = GapFinding(
            gap_id=str(uuid.uuid4()),
            control_id=cid,
            framework=framework,
            description=compliance_text(description, "description"),
            severity=compliance_priority(severity),
            remediation_steps=compliance_control_ids(remediation_steps),
        )
        if type(self._gaps) is not dict:
            self._gaps = {}
        self._gaps[gap.gap_id] = gap
        return gap

    def close_gap(self, gap_id: str) -> bool:
        """Close a gap as resolved."""
        gid = compliance_id(gap_id)
        gap = exact_store_get(self._gaps, gid, GapFinding, "gap_id") \
            if gid else None
        if gap is None:
            return False
        gap_id = gid
        gap.status = "closed"
        gap.closed_at = time.time()
        self._log_activity("gap_closed", {"gap_id": gap_id})
        return True

    def get_open_gaps(self, severity: Optional[str] = None) -> list[GapFinding]:
        """Get open gaps, optionally filtered by exact severity."""
        # Same judged open-status as deadline rows: shadow
        # spellings count once, never vanish (deadline-check-d).
        from src.common.deadline_value import deadline_status_is_open

        gaps = [g for g in self._gap_rows()
                if deadline_status_is_open(self._field(g, "status"))]
        if severity is not None:
            judged = compliance_exact_text_or_none(severity, cap=256)
            if judged is None:
                return []
            gaps = [g for g in gaps
                    if type(self._field(g, "severity")) is str
                    and self._field(g, "severity") == judged]
        return gaps

    # ---- Compliance Reporting ----

    def generate_report(
        self,
        frameworks: Optional[list[ComplianceFramework]] = None,
    ) -> ComplianceReport:
        """Generate a comprehensive compliance report.

        Args:
            frameworks: List of frameworks to include. Defaults to all active.

        Returns:
            ComplianceReport with status summary.
        """
        if frameworks is None:
            target_frameworks = self.list_active_frameworks()
        else:
            raw = [frameworks] if type(frameworks) in (
                str, ComplianceFramework) else frameworks
            if type(raw) not in (list, tuple) or len(raw) > 100:
                raise ValueError("invalid compliance frameworks")
            target_frameworks = []
            for fw in raw:
                judged = compliance_enum(fw, ComplianceFramework, "framework")
                if judged not in target_frameworks:
                    target_frameworks.append(judged)

        controls = [
            c for c in self._control_rows()
            if valid_enum_member(self._field(c, "framework"),
                                 ComplianceFramework)
            and self._field(c, "framework") in target_frameworks
        ]

        total = len(controls)

        # Count by status
        by_status: dict[str, int] = {}
        for control in controls:
            status = self._field(control, "status")
            if not valid_enum_member(status, ControlStatus):
                continue  # tampered status never counts as implemented
            status_key = status.value
            by_status[status_key] = by_status.get(status_key, 0) + 1

        # Count by framework
        by_framework: dict[str, dict[str, int]] = {}
        for fw in target_frameworks:
            fw_controls = [c for c in controls
                           if self._field(c, "framework") is fw]
            implemented = sum(
                1 for c in fw_controls
                if valid_enum_member(self._field(c, "status"), ControlStatus)
                and self._field(c, "status") in (ControlStatus.IMPLEMENTED, ControlStatus.CERTIFIED, ControlStatus.EVIDENCE_COLLECTED)
            )
            by_framework[fw.value] = {
                "total": len(fw_controls),
                "implemented": implemented,
                "in_progress": sum(1 for c in fw_controls if self._field(c, "status") is ControlStatus.IN_PROGRESS),
                "not_started": sum(1 for c in fw_controls if self._field(c, "status") is ControlStatus.NOT_STARTED),
            }

        # Evidence status
        evidence_status_counts: dict[str, int] = {}
        for evidence in self._evidence_rows():
            status = self._field(evidence, "status")
            if not valid_enum_member(status, EvidenceStatus):
                continue  # tampered evidence status never counts
            key = status.value
            evidence_status_counts[key] = evidence_status_counts.get(key, 0) + 1

        # Gaps (one tampered row never poisons the report)
        open_gaps = self.get_open_gaps()
        critical_gaps = [g for g in open_gaps
                         if self._field(g, "severity") == "critical"
                         and type(self._field(g, "severity")) is str]
        high_gaps = [g for g in open_gaps
                     if self._field(g, "severity") == "high"
                     and type(self._field(g, "severity")) is str]

        # Framework scores
        framework_scores: dict[str, float] = {}
        for fw in target_frameworks:
            fw_controls = [c for c in controls
                           if self._field(c, "framework") is fw]
            if fw_controls:
                implemented = sum(
                    1 for c in fw_controls
                    if valid_enum_member(self._field(c, "status"), ControlStatus)
                    and self._field(c, "status") in (ControlStatus.IMPLEMENTED, ControlStatus.CERTIFIED, ControlStatus.EVIDENCE_COLLECTED)
                )
                in_progress = sum(1 for c in fw_controls if self._field(c, "status") is ControlStatus.IN_PROGRESS)
                score = ((implemented + 0.5 * in_progress) / len(fw_controls)) * 100
                framework_scores[fw.value] = round(score, 1)

        # Overall score
        overall_score = (
            sum(framework_scores.values()) / len(framework_scores)
            if framework_scores else 0.0
        )

        # Recommendations
        recommendations = []
        if critical_gaps:
            recommendations.append(
                f"Address {len(critical_gaps)} critical gaps immediately"
            )
        if high_gaps:
            recommendations.append(
                f"Prioritize {len(high_gaps)} high-severity gaps"
            )
        evidence_needed = sum(
            1 for c in controls
            if valid_enum_member(self._field(c, "status"), ControlStatus)
            and self._field(c, "status") in (ControlStatus.IMPLEMENTED, ControlStatus.IN_PROGRESS)
            and not compliance_control_ids(
                self._field(c, "evidence_ids"))
        )
        if evidence_needed > 0:
            recommendations.append(
                f"Collect evidence for {evidence_needed} implemented controls"
            )

        summary = (
            f"Compliance report for {', '.join(f.value for f in target_frameworks)}. "
            f"Total controls: {total}. "
            f"Overall compliance score: {overall_score:.1f}%. "
            f"{len(open_gaps)} open gaps ({len(critical_gaps)} critical, {len(high_gaps)} high)."
        )

        return ComplianceReport(
            report_id=str(uuid.uuid4()),
            generated_at=time.time(),
            frameworks=target_frameworks,
            total_controls=total,
            controls_by_status=by_status,
            controls_by_framework=by_framework,
            evidence_status=evidence_status_counts,
            open_gaps=len(open_gaps),
            critical_gaps=len(critical_gaps),
            high_gaps=len(high_gaps),
            overall_compliance_score=round(overall_score, 1),
            framework_scores=framework_scores,
            summary=summary,
            recommendations=recommendations,
        )

    # ---- Dashboard ----

    def get_dashboard_data(self) -> DashboardData:
        """Get compliance dashboard summary data."""
        report = self.generate_report()

        # Recent activities (last 10, exact judged entries only)
        recent = self.get_activity_log(limit=10)

        # Upcoming deadlines (gap target dates): judged rows only;
        # NaN/inf/astronomical targets and container fields never
        # ride to the frontend or sort as fake deadlines.
        from src.common.deadline_value import upcoming_deadline_row

        # Deadline rows judge field shapes themselves (duck rows
        # included); exact-type store filtering here silently
        # emptied the dashboard for every non-GapFinding row.
        from itertools import islice

        raw_gaps = (islice(dict.values(self._gaps), 10000)
                    if type(self._gaps) is dict else ())
        deadlines = [row for row in
                     (upcoming_deadline_row(gap) for gap in raw_gaps)
                     if row is not None]
        deadlines.sort(key=lambda d: d["target_date"])

        return DashboardData(
            overall_score=report.overall_compliance_score,
            total_controls=report.total_controls,
            implemented_controls=report.controls_by_status.get("implemented", 0)
            + report.controls_by_status.get("evidence_collected", 0)
            + report.controls_by_status.get("certified", 0),
            open_gaps=report.open_gaps,
            critical_gaps=report.critical_gaps,
            evidence_needed=report.evidence_status.get("needed", 0),
            evidence_collected=report.evidence_status.get("collected", 0)
            + report.evidence_status.get("approved", 0),
            framework_scores=report.framework_scores,
            recent_activities=recent,
            upcoming_deadlines=deadlines[:5],
        )

    # ---- Activity Logging ----

    def _log_activity(self, action: str, details: dict[str, Any]) -> None:
        """Log a compliance activity."""
        entry = {
            "timestamp": time.time(),
            "action": action,
            "details": details,
        }
        if type(self._activity_log) is not list:
            self._activity_log = []
        self._activity_log.append(entry)
        if len(self._activity_log) > 10000:
            del self._activity_log[:-10000]

        # Notify listeners: judged snapshot; each listener gets its
        # own copy so it can never rewrite the activity log entry
        # (callback-check-b: action/secret injection via mutation).
        import copy

        for listener in judged_callbacks(self._listeners):
            try:
                listener(copy.deepcopy(entry))
            except Exception:
                pass

    def add_listener(self, callback: Callable[[dict[str, Any]], None]) -> None:
        """Add a listener for compliance events."""
        self._listeners = register_callback(self._listeners, callback)

    def get_activity_log(self, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent activity log entries (exact list/dict only,
        bounded; tampered entries never ride)."""
        limit = compliance_limit(limit)
        if type(self._activity_log) is not list or not limit:
            return []
        rows = self._activity_log[-10000:]
        entries = [dict(entry) for entry in rows
                   if type(entry) is dict]
        return entries[-limit:]
