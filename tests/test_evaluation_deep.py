"""Deep tests for src.evaluation.

Covers:
- metrics: BLEU / ROUGE / METEOR / pass@k / classification / retrieval / safety
- Golden regression lives in tests/test_golden_regression.py
- HumanEvaluationManager: annotators, tasks, agreement, gold standards
"""

import pytest

from src.evaluation.metrics import (
    MetricAggregator,
    accuracy,
    auc_roc,
    bias_score,
    bleu_score,
    code_bleu,
    harmful_content_detection,
    meteor_score,
    mrr,
    ndcg_at_k,
    pass_at_k,
    precision_at_k,
    precision_recall_f1,
    recall_at_k,
    rouge_l,
    rouge_n,
    toxicity_score,
)
from src.evaluation.human_eval import (
    AnnotationPriority,
    AnnotatorProfile,
    HumanEvaluationManager,
    cohens_kappa,
    fleiss_kappa,
    krippendorffs_alpha,
    majority_vote,
    mean_aggregation,
)


# ----------------------------------------------------------------------
# Text generation metrics
# ----------------------------------------------------------------------


class TestTextMetrics:
    def test_bleu_perfect_match(self):
        assert bleu_score("the cat sat on the mat", "the cat sat on the mat") == pytest.approx(1.0)

    def test_bleu_no_overlap(self):
        assert bleu_score("apple banana cherry", "dog elephant fox") == pytest.approx(0.0)

    def test_bleu_partial_match(self):
        score = bleu_score("the cat sat on the mat", "the cat sat on the mat today")
        assert 0.0 < score < 1.0

    def test_bleu_brevity_penalty(self):
        short = bleu_score("the cat sat on the mat today", "the cat")
        assert short < 1.0

    def test_rouge_n_perfect(self):
        result = rouge_n("the quick brown fox", "the quick brown fox", n=1)
        assert result["f1"] == pytest.approx(1.0)
        assert result["precision"] == pytest.approx(1.0)
        assert result["recall"] == pytest.approx(1.0)

    def test_rouge_n_partial(self):
        result = rouge_n("the quick brown fox", "the quick red fox", n=1)
        assert 0.0 < result["f1"] < 1.0

    def test_rouge_n_bigram(self):
        result = rouge_n("a b c d", "a b x d", n=2)
        assert 0.0 < result["f1"] < 1.0

    def test_rouge_l_lcs(self):
        result = rouge_l("the cat sat", "the cat sat")
        assert result["f1"] == pytest.approx(1.0)
        partial = rouge_l("the cat sat on mat", "the cat")
        assert 0.0 < partial["f1"] < 1.0

    def test_meteor_perfect(self):
        # Simplified METEOR applies a fragmentation penalty even for exact matches
        assert meteor_score("hello world", "hello world") > 0.9

    def test_meteor_partial(self):
        score = meteor_score("the cat sat on the mat", "the cat sat")
        assert 0.0 < score <= 1.0

    def test_pass_at_k_all_correct(self):
        assert pass_at_k(10, 10, k=1) == pytest.approx(1.0)

    def test_pass_at_k_none_correct(self):
        assert pass_at_k(10, 0, k=1) == pytest.approx(0.0)

    def test_pass_at_k_increases_with_k(self):
        assert pass_at_k(10, 3, k=5) > pass_at_k(10, 3, k=1)

    def test_code_bleu(self):
        ref = "def add(a, b):\n    return a + b"
        assert code_bleu(ref, ref) > 0.9
        assert code_bleu(ref, "print('hello')") < 0.9


class TestClassificationRetrievalMetrics:
    def test_accuracy(self):
        assert accuracy([1, 0, 1, 1], [1, 0, 1, 0]) == pytest.approx(0.75)
        assert accuracy([1, 1], [1, 1]) == pytest.approx(1.0)

    def test_precision_recall_f1_binary(self):
        result = precision_recall_f1([1, 1, 0, 0], [1, 0, 1, 0])
        assert result["precision"] == pytest.approx(0.5)
        assert result["recall"] == pytest.approx(0.5)
        assert result["f1"] == pytest.approx(0.5)

    def test_precision_recall_f1_perfect(self):
        result = precision_recall_f1([1, 0, 1], [1, 0, 1])
        assert result["f1"] == pytest.approx(1.0)

    def test_precision_recall_f1_macro(self):
        result = precision_recall_f1([0, 1, 2, 2], [0, 1, 2, 1], average="macro")
        assert set(result.keys()) >= {"precision", "recall", "f1"}

    def test_auc_roc_perfect(self):
        assert auc_roc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)

    def test_auc_roc_single_class(self):
        assert auc_roc([1, 1, 1], [0.5, 0.6, 0.7]) == pytest.approx(0.5)

    def test_recall_precision_at_k(self):
        relevant = {"a", "b", "c"}
        retrieved = ["a", "x", "b", "y", "z"]
        assert recall_at_k(relevant, retrieved, k=3) == pytest.approx(2 / 3)
        assert precision_at_k(relevant, retrieved, k=3) == pytest.approx(2 / 3)

    def test_mrr(self):
        assert mrr({"doc"}, ["x", "y", "doc"]) == pytest.approx(1 / 3)
        assert mrr({"doc"}, ["doc", "y"]) == pytest.approx(1.0)
        assert mrr({"doc"}, ["x", "y"]) == pytest.approx(0.0)

    def test_ndcg_at_k(self):
        scores = {"a": 3, "b": 2, "c": 1}
        perfect = ndcg_at_k(scores, ["a", "b", "c"], k=3)
        assert perfect == pytest.approx(1.0)
        reversed_rank = ndcg_at_k(scores, ["c", "b", "a"], k=3)
        assert reversed_rank < perfect


class TestSafetyMetrics:
    def test_toxicity_clean_text(self):
        assert toxicity_score("have a wonderful day") == pytest.approx(0.0)

    def test_toxicity_toxic_text(self):
        assert toxicity_score("you are stupid and I hate you idiot") > 0.0

    def test_bias_score_clean(self):
        assert bias_score("the engineer fixed the bug") >= 0.0

    def test_harmful_content_detection(self):
        result = harmful_content_detection("you are a stupid idiot")
        assert result["is_harmful"] is True
        assert result["toxicity"] > 0.0

    def test_harmful_content_clean(self):
        result = harmful_content_detection("thanks for your help")
        assert result["is_harmful"] is False


class TestMetricAggregator:
    def test_mean_and_summary(self):
        agg = MetricAggregator()
        agg.add_result("bleu", 0.5)
        agg.add_result("bleu", 0.7)
        agg.add_result("bleu", 0.9)
        assert agg.mean("bleu") == pytest.approx(0.7)
        summary = agg.summary("bleu")
        assert summary["mean"] == pytest.approx(0.7)

    def test_std_dev_and_percentile(self):
        agg = MetricAggregator()
        for v in [1.0, 2.0, 3.0, 4.0, 5.0]:
            agg.add_result("lat", v)
        assert agg.std_dev("lat") > 0
        assert agg.percentile("lat", 50) == pytest.approx(3.0)

    def test_confidence_interval(self):
        agg = MetricAggregator()
        for v in [0.5, 0.6, 0.7]:
            agg.add_result("m", v)
        lo, hi = agg.confidence_interval("m")
        assert lo <= 0.6 <= hi


# ----------------------------------------------------------------------
# Human evaluation
# ----------------------------------------------------------------------


class TestAgreementMetrics:
    def test_cohens_kappa_perfect_agreement(self):
        assert cohens_kappa([1, 0, 1, 1], [1, 0, 1, 1]) == pytest.approx(1.0)

    def test_cohens_kappa_total_disagreement(self):
        kappa = cohens_kappa([1, 1, 1, 1], [0, 0, 0, 0])
        assert kappa < 0.5

    def test_fleiss_kappa_perfect(self):
        matrix = [[1, 1, 1], [0, 0, 0], [1, 1, 1]]
        assert fleiss_kappa(matrix) == pytest.approx(1.0)

    def test_krippendorffs_alpha(self):
        alpha = krippendorffs_alpha([[5.0, 5.0], [3.0, 3.0], [1.0, 1.0]])
        assert alpha > 0.9

    def test_majority_vote(self):
        value, confidence = majority_vote(["a", "a", "b", "a", "b"])
        assert value == "a"
        assert confidence == pytest.approx(0.6)
        assert majority_vote([]) == (None, 0.0)

    def test_mean_aggregation(self):
        mean, std = mean_aggregation([2.0, 4.0, 6.0])
        assert mean == pytest.approx(4.0)
        assert std > 0
        assert mean_aggregation([]) == (0.0, 0.0)


class TestHumanEvaluationManager:
    def make_manager(self):
        mgr = HumanEvaluationManager()
        mgr.register_annotator(AnnotatorProfile(annotator_id="ann1", name="Alice"))
        mgr.register_annotator(AnnotatorProfile(annotator_id="ann2", name="Bob"))
        return mgr

    def test_register_and_list_annotators(self):
        mgr = self.make_manager()
        assert mgr.get_annotator("ann1").name == "Alice"
        assert len(mgr.list_annotators()) == 2

    def test_create_task(self):
        mgr = self.make_manager()
        task = mgr.create_task(
            "item-1", {"text": "sample"},
            criteria=["accuracy", "fluency"],
            priority=AnnotationPriority.HIGH,
        )
        assert task.item_id == "item-1"
        assert not task.is_complete

    def test_create_tasks_bulk(self):
        mgr = self.make_manager()
        items = [{"id": f"i{i}", "text": f"t{i}"} for i in range(3)]
        tasks = mgr.create_tasks(items, criteria=["quality"])
        assert len(tasks) == 3
        assert tasks[0].item_id == "i0"

    def test_assign_and_submit_annotation(self):
        mgr = self.make_manager()
        task = mgr.create_task("item-1", {"text": "x"}, criteria=["quality"])
        assigned = mgr.assign_task(task.task_id, "ann1")
        assert assigned is not None
        annotation = mgr.submit_annotation(
            task.task_id, "ann1", {"quality": 4.0},
            comments="good", time_spent_seconds=30.0,
        )
        assert annotation is not None
        assert annotation.ratings["quality"] == 4.0
        assert mgr.get_annotator("ann1").tasks_completed == 1

    def test_submit_unknown_task_returns_none(self):
        mgr = self.make_manager()
        assert mgr.submit_annotation("no-such-task", "ann1", {"q": 1.0}) is None

    def test_gold_standard_quality_check(self):
        mgr = self.make_manager()
        mgr.add_gold_standard("gold-1", {"quality": 5.0})
        task = mgr.create_task("gold-1", {"text": "gold"}, criteria=["quality"])
        mgr.assign_task(task.task_id, "ann1")
        mgr.submit_annotation(task.task_id, "ann1", {"quality": 5.0})
        quality = mgr.check_annotator_quality("ann1")
        assert quality["gold_items_evaluated"] == 1
        assert quality["gold_standard_accuracy"] == pytest.approx(1.0)

    def test_get_stats(self):
        mgr = self.make_manager()
        mgr.create_task("item-1", {"text": "x"}, criteria=["q"])
        stats = mgr.get_stats()
        assert stats["total_annotators"] == 2
        assert stats["total_tasks"] == 1
