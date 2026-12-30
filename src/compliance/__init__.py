"""
Compliance module for Jarvis AI OS.

Provides comprehensive compliance framework support including:
- GDPR (gdpr.py) - EU General Data Protection Regulation
- Compliance Registry (registry.py) - Unified framework registry
"""

from .gdpr import (
    BreachStatus,
    ConsentManager,
    ConsentRecord,
    ConsentStatus,
    DataBreachManager,
    DataBreachRecord,
    DataCategory,
    DataProcessingRecord,
    DataSubjectRequest,
    DataSubjectRightsManager,
    DpiaAssessment,
    DpiaManager,
    DpiaStatus,
    PrivacyByDesignChecklist,
    PrivacyByDesignChecker,
    ProcessingActivityType,
    ProcessingRecordsManager,
    DataSubjectRight,
)
from .registry import (
    ComplianceControl,
    ComplianceFramework,
    ComplianceRegistry,
    ComplianceReport,
    ControlStatus,
    DashboardData,
    EvidenceRecord,
    EvidenceStatus,
    GapFinding,
)

__all__ = [
    # GDPR
    "BreachStatus",
    "ConsentManager",
    "ConsentRecord",
    "ConsentStatus",
    "DataBreachManager",
    "DataBreachRecord",
    "DataCategory",
    "DataProcessingRecord",
    "DataSubjectRequest",
    "DataSubjectRightsManager",
    "DataSubjectRight",
    "DpiaAssessment",
    "DpiaManager",
    "DpiaStatus",
    "PrivacyByDesignChecklist",
    "PrivacyByDesignChecker",
    "ProcessingActivityType",
    "ProcessingRecordsManager",
    # Registry
    "ComplianceControl",
    "ComplianceFramework",
    "ComplianceRegistry",
    "ComplianceReport",
    "ControlStatus",
    "DashboardData",
    "EvidenceRecord",
    "EvidenceStatus",
    "GapFinding",
]
