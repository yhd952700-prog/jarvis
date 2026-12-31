"""Tests for Model Gateway, Evaluation, and MLOps modules.

Covers:
- Model Routing Enhancement (router, registry)
- Evaluation Framework (metrics, benchmark runner, human eval, red team)
- MLOps (model registry)
"""

import sys
from pathlib import Path

import pytest

# Ensure src is in path
SRC_PATH = Path(__file__).parent.parent / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


# ======================================================================
# Part 1: Model Gateway Tests
# ======================================================================


class TestModelRegistryExtended:
    """Tests for the extended model registry."""

    def test_register_model(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            GatewayModelTier,
            Capability,
        )

        registry = ModelRegistryExtended()
        model = RegisteredModelExtended(
            model_id="test-model-1",
            model_name="Test Model",
            provider="test-provider",
            tier=GatewayModelTier.STANDARD,
            capabilities={Capability.TEXT_GENERATION, Capability.STREAMING},
            context_window=8192,
            cost_per_1k_input=0.001,
            cost_per_1k_output=0.002,
        )

        registry.register(model)
        assert model.model_id in registry
        assert len(registry) == 1

    def test_filter_by_capability(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            Capability,
        )

        registry = ModelRegistryExtended()
        m1 = RegisteredModelExtended(
            model_id="m1", model_name="M1", provider="p",
            capabilities={Capability.TEXT_GENERATION},
        )
        m2 = RegisteredModelExtended(
            model_id="m2", model_name="M2", provider="p",
            capabilities={Capability.VISION},
        )
        registry.register(m1)
        registry.register(m2)

        result = registry.filter_by_capability(Capability.TEXT_GENERATION)
        assert len(result) == 1
        assert result[0].model_id == "m1"

    def test_filter_by_tier(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            GatewayModelTier,
        )

        registry = ModelRegistryExtended()
        m1 = RegisteredModelExtended(
            model_id="m1", model_name="M1", provider="p", tier=GatewayModelTier.ECONOMY,
        )
        m2 = RegisteredModelExtended(
            model_id="m2", model_name="M2", provider="p", tier=GatewayModelTier.PREMIUM,
        )
        registry.register(m1)
        registry.register(m2)

        result = registry.filter_by_tier(GatewayModelTier.ECONOMY)
        assert len(result) == 1
        assert result[0].model_id == "m1"

    def test_query_with_multiple_filters(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            GatewayModelTier,
            GatewayModelStatus,
            Capability,
        )

        registry = ModelRegistryExtended()
        m1 = RegisteredModelExtended(
            model_id="m1", model_name="M1", provider="openai",
            tier=GatewayModelTier.PREMIUM, status=GatewayModelStatus.ACTIVE,
            capabilities={Capability.TEXT_GENERATION, Capability.VISION},
            context_window=128000,
        )
        m2 = RegisteredModelExtended(
            model_id="m2", model_name="M2", provider="openai",
            tier=GatewayModelTier.STANDARD, status=GatewayModelStatus.ACTIVE,
            capabilities={Capability.TEXT_GENERATION},
            context_window=8192,
        )
        registry.register(m1)
        registry.register(m2)

        result = registry.query(
            capabilities={Capability.TEXT_GENERATION},
            provider="openai",
            min_context_window=10000,
        )
        assert len(result) == 1
        assert result[0].model_id == "m1"

    def test_model_comparison(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            GatewayModelTier,
        )

        registry = ModelRegistryExtended()
        m1 = RegisteredModelExtended(
            model_id="m1", model_name="M1", provider="p",
            tier=GatewayModelTier.PREMIUM, cost_per_1k_input=0.03,
        )
        m2 = RegisteredModelExtended(
            model_id="m2", model_name="M2", provider="p",
            tier=GatewayModelTier.ECONOMY, cost_per_1k_input=0.0005,
        )
        registry.register(m1)
        registry.register(m2)

        comparison = registry.compare(["m1", "m2"])
        assert "m1" in comparison
        assert "m2" in comparison
        assert comparison["m1"]["tier"] == "premium"
        assert comparison["m2"]["tier"] == "economy"

    def test_get_best_for_task(self):
        from src.model_gateway.model_registry_extended import (
            ModelRegistryExtended,
            RegisteredModelExtended,
            GatewayModelTier,
            GatewayModelStatus,
            TaskType,
        )

        registry = ModelRegistryExtended()
        m1 = RegisteredModelExtended(
            model_id="m1", model_name="M1", provider="p",
            tier=GatewayModelTier.PREMIUM, status=GatewayModelStatus.ACTIVE,
            benchmarks={"code_generation": 0.85},
        )
        m2 = RegisteredModelExtended(
            model_id="m2", model_name="M2", provider="p",
            tier=GatewayModelTier.STANDARD, status=GatewayModelStatus.ACTIVE,
            benchmarks={"code_generation": 0.70},
        )
        registry.register(m1)
        registry.register(m2)

        best = registry.get_best_for_task(TaskType.CODE_GENERATION)
        assert best is not None
        assert best.model_id == "m1"

    def test_estimate_cost(self):
        from src.model_gateway.model_registry_extended import (
            RegisteredModelExtended,
        )

        model = RegisteredModelExtended(
            model_id="m1", model_name="M", provider="p",
            cost_per_1k_input=0.01, cost_per_1k_output=0.02,
        )
        cost = model.estimate_cost(input_tokens=1000, output_tokens=500)
        expected = 1 * 0.01 + 0.5 * 0.02
        assert abs(cost - expected) < 1e-9

    def test_has_all_capabilities(self):
        from src.model_gateway.model_registry_extended import (
            RegisteredModelExtended,
            Capability,
        )

        model = RegisteredModelExtended(
            model_id="m1", model_name="M", provider="p",
            capabilities={Capability.TEXT_GENERATION, Capability.STREAMING},
        )
        assert model.has_all_capabilities({Capability.TEXT_GENERATION})
        assert model.has_all_capabilities({Capability.TEXT_GENERATION, Capability.STREAMING})
        assert not model.has_all_capabilities({Capability.VISION})


class TestSmartRouter:
    """Tests for the smart router."""

    def _make_models(self):
        from src.model_gateway.model_registry_extended import (
            RegisteredModelExtended,
            GatewayModelTier,
            GatewayModelStatus,
            Capability,
        )

        return [
            RegisteredModelExtended(
                model_id="cheap-model",
                model_name="Cheap Model",
                provider="test",
                tier=GatewayModelTier.ECONOMY,
                status=GatewayModelStatus.ACTIVE,
                capabilities={Capability.TEXT_GENERATION},
                context_window=8192,
                cost_per_1k_input=0.0005,
                cost_per_1k_output=0.001,
                benchmarks={"text_generation": 0.5},
            ),
            RegisteredModelExtended(
                model_id="fast-model",
                model_name="Fast Model",
                provider="test",
                tier=GatewayModelTier.STANDARD,
                status=GatewayModelStatus.ACTIVE,
                capabilities={Capability.TEXT_GENERATION, Capability.STREAMING},
                context_window=16384,
                cost_per_1k_input=0.001,
                cost_per_1k_output=0.002,
                benchmarks={"text_generation": 0.7},
            ),
            RegisteredModelExtended(
                model_id="premium-model",
                model_name="Premium Model",
                provider="test",
                tier=GatewayModelTier.PREMIUM,
                status=GatewayModelStatus.ACTIVE,
                capabilities={
                    Capability.TEXT_GENERATION, Capability.VISION,
                    Capability.FUNCTION_CALLING,
                },
                context_window=128000,
                cost_per_1k_input=0.01,
                cost_per_1k_output=0.03,
                benchmarks={"text_generation": 0.95},
            ),
        ]

    def test_route_cost_optimized(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.COST_OPTIMIZED)

        request = RoutingRequest(
            task_type=TaskType.TEXT_GENERATION,
            estimated_input_tokens=1000,
            estimated_output_tokens=500,
        )
        decision = router.route(request)
        assert decision.strategy == RoutingStrategy.COST_OPTIMIZED
        assert decision.model.model_id == "cheap-model"

    def test_route_quality_optimized(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.QUALITY_OPTIMIZED)

        request = RoutingRequest(task_type=TaskType.TEXT_GENERATION)
        decision = router.route(request)
        assert decision.model.model_id == "premium-model"

    def test_route_capability_filter(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import (
            Capability, TaskType,
        )

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.COST_OPTIMIZED)

        request = RoutingRequest(
            task_type=TaskType.TEXT_GENERATION,
            required_capabilities={Capability.VISION},
        )
        decision = router.route(request)
        assert decision.model.model_id == "premium-model"

    def test_route_context_window(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.COST_OPTIMIZED)

        request = RoutingRequest(
            task_type=TaskType.TEXT_GENERATION,
            context_size=50000,
        )
        decision = router.route(request)
        assert decision.model.context_window >= 50000

    def test_route_no_eligible_raises(self):
        from src.model_gateway.router import SmartRouter, RoutingRequest
        from src.model_gateway.model_registry_extended import Capability, TaskType

        models = self._make_models()
        router = SmartRouter(models)

        request = RoutingRequest(
            task_type=TaskType.TEXT_GENERATION,
            required_capabilities={Capability.IMAGE_GENERATION},
        )
        with pytest.raises(ValueError):
            router.route(request)

    def test_round_robin_routing(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.ROUND_ROBIN)

        request = RoutingRequest(task_type=TaskType.TEXT_GENERATION)
        first = router.route(request)
        second = router.route(request)
        third = router.route(request)
        fourth = router.route(request)

        # Should cycle through all 3 models then repeat
        assert first.model.model_id != second.model.model_id
        assert second.model.model_id != third.model.model_id
        # Fourth should be same as first (cycle of 3)
        assert fourth.model.model_id == first.model.model_id

    def test_fallback_routing(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.QUALITY_OPTIMIZED)

        request = RoutingRequest(task_type=TaskType.TEXT_GENERATION)
        decision = router.route(request)
        assert len(decision.fallback_models) > 0

        # Test fallback
        fallback = router.get_fallback(decision.model.model_id, request)
        assert fallback is not None
        assert fallback.model.model_id != decision.model.model_id

    def test_circuit_breaker(self):
        from src.model_gateway.router import (
            ModelCircuitBreaker,
            ModelCircuitBreakerState,
        )

        cb = ModelCircuitBreaker(model_id="test", failure_threshold=3)
        assert cb.state == ModelCircuitBreakerState.CLOSED
        assert cb.can_send_request()

        for _ in range(3):
            cb.record_failure()

        assert cb.state == ModelCircuitBreakerState.OPEN
        assert not cb.can_send_request()

    def test_routing_rules(self):
        from src.model_gateway.router import (
            SmartRouter,
            RoutingStrategy,
            RoutingRequest,
            SmartRoutingRule,
        )
        from src.model_gateway.model_registry_extended import TaskType

        models = self._make_models()
        router = SmartRouter(models, default_strategy=RoutingStrategy.COST_OPTIMIZED)

        # Add a rule that pins to premium model for high-priority tasks
        def high_priority_rule(request):
            return request.metadata.get("priority") == "high"

        router.add_rule(SmartRoutingRule(
            name="high_priority_premium",
            condition=high_priority_rule,
            action={"strategy": "quality_optimized"},
            priority=10,
        ))

        request = RoutingRequest(
            task_type=TaskType.TEXT_GENERATION,
            metadata={"priority": "high"},
        )
        decision = router.route(request)
        assert decision.model.model_id == "premium-model"


# ======================================================================
# Part 2: Evaluation Framework Tests
# ======================================================================


class TestMetrics:
    """Tests for evaluation metrics."""

    def test_bleu_score_perfect(self):
        from src.evaluation.metrics import bleu_score

        score = bleu_score("the cat sat on the mat", "the cat sat on the mat")
        assert score > 0.9

    def test_bleu_score_zero(self):
        from src.evaluation.metrics import bleu_score

        score = bleu_score("hello world", "completely different text here now")
        assert score == 0.0

    def test_rouge_n(self):
        from src.evaluation.metrics import rouge_n

        result = rouge_n("the cat sat", "the cat sat", n=1)
        assert result["f1"] > 0.9

    def test_rouge_l(self):
        from src.evaluation.metrics import rouge_l

        result = rouge_l("the quick brown fox", "the quick brown fox")
        assert result["f1"] > 0.9

    def test_meteor_score(self):
        from src.evaluation.metrics import meteor_score

        score = meteor_score("the cat sat", "the cat sat")
        assert score > 0.5

    def test_pass_at_k(self):
        from src.evaluation.metrics import pass_at_k

        score = pass_at_k(10, 5, k=1)
        assert 0 < score < 1

    def test_pass_at_k_all_correct(self):
        from src.evaluation.metrics import pass_at_k

        score = pass_at_k(10, 10, k=1)
        assert score == 1.0

    def test_code_bleu(self):
        from src.evaluation.metrics import code_bleu

        code1 = "def hello():\n    print('hi')"
        score = code_bleu(code1, code1)
        assert score > 0.9

    def test_accuracy(self):
        from src.evaluation.metrics import accuracy

        y_true = [1, 0, 1, 1, 0]
        y_pred = [1, 0, 1, 0, 0]
        acc = accuracy(y_true, y_pred)
        assert acc == 0.8

    def test_precision_recall_f1(self):
        from src.evaluation.metrics import precision_recall_f1

        y_true = [1, 0, 1, 1, 0]
        y_pred = [1, 0, 1, 0, 0]
        result = precision_recall_f1(y_true, y_pred)
        assert "precision" in result
        assert "recall" in result
        assert "f1" in result
        assert 0 <= result["f1"] <= 1

    def test_auc_roc(self):
        from src.evaluation.metrics import auc_roc

        y_true = [1, 1, 0, 0]
        y_scores = [0.9, 0.8, 0.3, 0.1]
        auc = auc_roc(y_true, y_scores)
        assert auc == 1.0

    def test_recall_at_k(self):
        from src.evaluation.metrics import recall_at_k

        relevant = {"a", "b", "c"}
        retrieved = ["a", "d", "b", "e", "f"]
        r3 = recall_at_k(relevant, retrieved, k=3)
        assert r3 == 2/3

    def test_mrr(self):
        from src.evaluation.metrics import mrr

        relevant = {"b"}
        retrieved = ["a", "b", "c"]
        assert mrr(relevant, retrieved) == 0.5

    def test_ndcg_at_k(self):
        from src.evaluation.metrics import ndcg_at_k

        scores = {"a": 3.0, "b": 2.0, "c": 1.0}
        retrieved = ["a", "b", "c"]
        ndcg = ndcg_at_k(scores, retrieved, k=3)
        assert ndcg == 1.0  # Perfect order

    def test_step_accuracy(self):
        from src.evaluation.metrics import step_accuracy

        ref = ["step one", "step two", "step three"]
        pred = ["step one", "step two", "step three"]
        result = step_accuracy(ref, pred)
        assert result["accuracy"] >= 0.5

    def test_toxicity_score(self):
        from src.evaluation.metrics import toxicity_score

        score = toxicity_score("I hate you and you are stupid")
        assert score > 0.0

    def test_metric_aggregator(self):
        from src.evaluation.metrics import MetricAggregator

        agg = MetricAggregator()
        for i in range(10):
            agg.add_result("accuracy", 0.8 + i * 0.01)

        assert agg.mean("accuracy") > 0.8
        assert agg.std_dev("accuracy") >= 0
        assert len(agg.summary("accuracy")) > 0


class TestHumanEval:
    """Tests for human evaluation."""

    def test_create_task(self):
        from src.evaluation.human_eval import HumanEvaluationManager, AnnotationStatus

        manager = HumanEvaluationManager()
        task = manager.create_task(
            item_id="item1",
            item_data={"text": "Hello"},
            criteria=["quality", "relevance"],
        )

        assert task.status == AnnotationStatus.PENDING
        assert len(task.criteria) == 2

    def test_submit_annotation(self):
        from src.evaluation.human_eval import (
            HumanEvaluationManager,
            AnnotatorProfile,
            AnnotationStatus,
        )

        manager = HumanEvaluationManager()
        manager.register_annotator(AnnotatorProfile(
            annotator_id="ann1", name="Annotator 1",
        ))

        task = manager.create_task(
            item_id="item1",
            item_data={"text": "Hello"},
            criteria=["quality"],
        )

        manager.assign_task(task.task_id, "ann1")
        annotation = manager.submit_annotation(
            task.task_id,
            "ann1",
            {"quality": 4.0},
            comments="Good quality",
        )

        assert annotation is not None
        assert annotation.ratings["quality"] == 4.0
        # create_task returns an external copy; re-read the
        # stored task to observe the submitted transition.
        assert manager.get_task(task.task_id).status == \
            AnnotationStatus.SUBMITTED

    def test_cohens_kappa_perfect(self):
        from src.evaluation.human_eval import cohens_kappa

        a = [1, 2, 1, 2, 1]
        b = [1, 2, 1, 2, 1]
        kappa = cohens_kappa(a, b)
        assert kappa == 1.0

    def test_cohens_kappa_zero(self):
        from src.evaluation.human_eval import cohens_kappa

        a = [1, 1, 1, 2, 2]
        b = [2, 2, 2, 1, 1]
        kappa = cohens_kappa(a, b)
        assert kappa < 0

    def test_majority_vote(self):
        from src.evaluation.human_eval import majority_vote

        annotations = [3, 4, 3, 3, 5]
        value, confidence = majority_vote(annotations)
        assert value == 3
        assert confidence == 0.6

    def test_get_consensus(self):
        from src.evaluation.human_eval import (
            HumanEvaluationManager,
            AnnotatorProfile,
        )

        manager = HumanEvaluationManager()
        task = manager.create_task(
            item_id="item1",
            item_data={"text": "Hello"},
            criteria=["quality"],
        )

        manager.register_annotator(AnnotatorProfile(annotator_id="a1"))
        manager.register_annotator(AnnotatorProfile(annotator_id="a2"))

        manager.submit_annotation(task.task_id, "a1", {"quality": 4.0})
        manager.submit_annotation(task.task_id, "a2", {"quality": 3.0})

        consensus = manager.get_consensus(task.task_id)
        assert "quality" in consensus
        assert 3.0 <= consensus["quality"]["mean"] <= 4.0

    def test_annotator_quality(self):
        from src.evaluation.human_eval import (
            HumanEvaluationManager,
            AnnotatorProfile,
        )

        manager = HumanEvaluationManager()
        manager.add_gold_standard(
            "item1", {"quality": 4.0}, explanation="Gold standard"
        )

        manager.register_annotator(AnnotatorProfile(annotator_id="a1"))
        task = manager.create_task(
            item_id="item1", item_data={}, criteria=["quality"],
        )
        manager.submit_annotation(task.task_id, "a1", {"quality": 3.8})

        quality = manager.check_annotator_quality("a1")
        assert "quality_score" in quality
