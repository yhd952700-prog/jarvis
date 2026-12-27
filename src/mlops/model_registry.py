"""MLOps model registry module for the Phase 4 feedback and continuous learning pipeline."""

from typing import Dict, Any, Optional, List

from src.common import mlops_value as mv


class FeedbackRegisteredModel:
    """A registered model carrying evaluation metadata."""

    def __init__(self, version: str, metrics: Dict[str, Any]):
        self.version = mv.identity_or_raise(version, "model version")
        self.metrics = mv.metric_map(metrics)
        self.registered_at: str = ""

    def __repr__(self):
        return f"FeedbackRegisteredModel(version={self.version}, metrics={self.metrics})"


class FeedbackModelRegistry:
    """Simple version-to-metadata mapping model for A/B rollout and version comparison."""

    def __init__(self):
        self._registry: dict[str, FeedbackRegisteredModel] = {}

    def register(self, version: str, metrics: Dict[str, Any]) -> FeedbackRegisteredModel:
        """Register a model version with its evaluation metadata."""
        model = FeedbackRegisteredModel(version=version, metrics=metrics)
        self._registry[model.version] = model
        return model

    def get(self, version: str) -> Optional[FeedbackRegisteredModel]:
        """Get a registered model by version string."""
        key = mv.lookup_key(version)
        return self._registry.get(key) if key else None

    def list_versions(self) -> List[str]:
        """List all registered model versions."""
        return mv.text_list(list(self._registry.keys()))
