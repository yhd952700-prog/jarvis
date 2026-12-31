"""Text-metric sole authorities: sacrebleu (BLEU) + rouge-score (ROUGE).

Hand-written BLEU/ROUGE/LCS in src/evaluation/metrics.py is replaced by the
specialist mature libraries (oss-niche-be shard C, 2026-12-20).  These tests
pin the preserved public contract plus the fail-closed tightening.
"""

from pathlib import Path

import pytest

from src.evaluation.metrics import bleu_score, rouge_l, rouge_n

ROOT = Path(__file__).resolve().parents[1]


def test_bleu_identical_and_disjoint():
    assert bleu_score("the cat sat on the mat", "the cat sat on the mat") == pytest.approx(1.0)
    assert bleu_score("apple banana cherry date", "dog elephant fox goat") == pytest.approx(0.0)
    assert bleu_score("", "the cat") == 0.0
    assert bleu_score("the cat", "") == 0.0


def test_bleu_brevity_and_partial_in_range():
    score = bleu_score("the cat sat on the mat today", "the cat sat")
    assert 0.0 < score < 1.0


def test_bleu_weights_and_max_n_fail_closed():
    with pytest.raises(ValueError, match="max_n|weights|positive"):
        bleu_score("a b c d", "a b c d", max_n=0)
    with pytest.raises(ValueError, match="max_n|weights|positive"):
        bleu_score("a b c d", "a b c d", max_n=4, weights=[0.5, 0.5])
    with pytest.raises(ValueError, match="max_n|weights|positive"):
        bleu_score("a b c d", "a b c d", weights=[0.25, 0.25, 0.25, -0.25])


def test_rouge_punctuation_insensitive_tokenization():
    # rouge-score tokenizes on word characters: trailing punctuation must not
    # turn an identical sentence into a partial match (hand whitespace
    # tokenizer scored this < 1.0).
    result = rouge_n("The cat sat.", "the cat sat", n=1)
    assert result == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    assert rouge_l("The cat sat.", "the cat sat")["f1"] == 1.0


def test_rouge_partial_and_empty():
    result = rouge_n("the quick brown fox", "the quick red fox", n=1)
    assert result["precision"] == pytest.approx(0.75)
    assert result["recall"] == pytest.approx(0.75)
    assert rouge_n("", "x", n=1) == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    assert rouge_l("the cat", "") == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_rouge_n_fail_closed():
    with pytest.raises(ValueError, match="max_n|weights|positive"):
        rouge_n("a b", "a b", n=0)


def test_handwritten_bleu_rouge_deleted():
    source = (ROOT / "src/evaluation/metrics.py").read_text(encoding="utf-8")
    assert "import sacrebleu" in source or "from sacrebleu" in source
    assert "rouge_score" in source
    # Hand LCS dynamic-programming table and hand brevity penalty are gone.
    assert "dp = [[" not in source
    assert "Brevity penalty" not in source
