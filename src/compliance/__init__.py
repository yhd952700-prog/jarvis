"""
Compliance module for Jarvis AI OS.

Provides comprehensive compliance framework support including:
- GDPR (gdpr.py) - EU General Data Protection Regulation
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
]
