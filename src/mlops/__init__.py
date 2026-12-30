"""MLOps Module for Jarvis AI OS.

Provides MLOps capabilities including:
- Model registry with staging and approval workflows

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

__all__ = [
    # Model registry (MLOps)
    "ModelStage",
    "MlopsApprovalStatus",
    "ModelVersionMLOps",
    "ModelLineage",
    "MlopsApprovalRequest",
    "StageTransition",
    "MLOpsModelRegistry",
]
