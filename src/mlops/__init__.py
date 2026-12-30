"""MLOps Module for Jarvis AI OS.

Provides MLOps capabilities including:
- Model registry with staging and approval workflows
- Model monitoring with drift detection

Note: This module extends the existing MLOps module with
enhanced production-grade features.
"""

from .model_registry_mlops import (
    ModelStage,
    MlopsApprovalStatus,
    ModelVersionMLOps,
    ModelLineage,
    MlopsApprovalRequest,
    StageTransition,
    MLOpsModelRegistry,
)

from .monitoring import (
    DriftType,
    DriftSeverity,
    MlopsAlertLevel,
    DriftResult,
    MonitoringAlert,
    SLAConfig,
    SLAResult,
    ModelMonitor,
    # Statistical functions
    ks_test_statistic,
    psi,
    wasserstein_distance,
    chi_square_test,
)

__all__ = [
    # Model registry (MLOps)
    "ModelStage",
    "MlopsApprovalStatus",
    "ModelVersionMLOps",
    "ModelLineage",
    "MlopsApprovalRequest",
    "StageTransition",
    "MLOpsModelRegistry",
    # Monitoring
    "DriftType",
    "DriftSeverity",
    "MlopsAlertLevel",
    "DriftResult",
    "MonitoringAlert",
    "SLAConfig",
    "SLAResult",
    "ModelMonitor",
    "ks_test_statistic",
    "psi",
    "wasserstein_distance",
    "chi_square_test",
]
