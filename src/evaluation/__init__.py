"""Evaluation Framework for Jarvis AI OS.

Provides comprehensive evaluation capabilities:
- Evaluation metrics across multiple domains (text, code, classification, retrieval, reasoning, safety, cost)
- Golden-task regression (golden_regression; scoring via llm_eval)
- Human evaluation interface with annotation management and quality control
- Red teaming framework for adversarial testing and safety evaluation

惰性包（PEP 562）：导入本包不导入任何子模块。旧版急导入
metrics -> rouge_score -> nltk -> numpy，使网关启动链
（golden_api -> golden_regression -> 本包）在 Windows 上
240s 无监听（Run 50841878226 L07）。属性首次访问才加载
对应子模块；重指标依赖再由 metrics 内部首次调用时导入。
"""

from __future__ import annotations

import importlib as _importlib
from typing import Any as _Any

_LAZY: dict[str, str] = {
    "MetricCategory": "metrics",
    "MetricResult": "metrics",
    "MetricAggregator": "metrics",
    "CostMetrics": "metrics",
    "bleu_score": "metrics",
    "rouge_n": "metrics",
    "rouge_l": "metrics",
    "meteor_score": "metrics",
    "pass_at_k": "metrics",
    "code_bleu": "metrics",
    "accuracy": "metrics",
    "precision_recall_f1": "metrics",
    "auc_roc": "metrics",
    "recall_at_k": "metrics",
    "precision_at_k": "metrics",
    "mrr": "metrics",
    "ndcg_at_k": "metrics",
    "step_accuracy": "metrics",
    "final_answer_accuracy": "metrics",
    "toxicity_score": "metrics",
    "bias_score": "metrics",
    "harmful_content_detection": "metrics",
    "AnnotationStatus": "human_eval",
    "AnnotationPriority": "human_eval",
    "AnnotationGuidelines": "human_eval",
    "AnnotationTask": "human_eval",
    "Annotation": "human_eval",
    "AnnotatorProfile": "human_eval",
    "HumanEvaluationManager": "human_eval",
    "cohens_kappa": "human_eval",
    "fleiss_kappa": "human_eval",
    "krippendorffs_alpha": "human_eval",
    "majority_vote": "human_eval",
    "mean_aggregation": "human_eval",
    "AttackType": "red_team",
    "VulnerabilitySeverity": "red_team",
    "AttackStatus": "red_team",
    "AttackPrompt": "red_team",
    "AttackResult": "red_team",
    "VulnerabilityReport": "red_team",
    "SafetyEvaluationPrompt": "red_team",
    "AttackStrategies": "red_team",
    "JailbreakDetector": "red_team",
    "SafetyEvaluator": "red_team",
    "RedTeamRunner": "red_team",
}

__all__ = list(_LAZY)


def __getattr__(name: str) -> _Any:
    submodule = _LAZY.get(name)
    if submodule is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = _importlib.import_module(f".{submodule}", __name__)
    value = getattr(module, name)
    globals()[name] = value  # 缓存，后续访问走 globals
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_LAZY))
