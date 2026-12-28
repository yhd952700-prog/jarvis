"""MLOps trainer module for the Phase 4 feedback and continuous learning pipeline."""

from typing import Any, Dict
from src.common import mlops_value as mv
from .experiment import MlopsExperiment, TrainingJob


class Trainer:
    """Trainer that executes a TrainingJob and returns results."""

    def train(self, experiment: MlopsExperiment) -> Dict[str, Any]:
        """Run the training job for the given experiment."""
        if type(experiment) is not MlopsExperiment:
            raise TypeError("experiment must be a MlopsExperiment")
        job = TrainingJob(experiment)
        result = job.run()
        return {
            "experiment_id": mv.identity(experiment.experiment_id),
            "name": mv.text(experiment.name),
            "training_status": job.status,
            "model_version": result["model_version"],
            "metrics": result["metrics"],
        }
