"""ci-other-cluster-b7 guards (Hughes 2026-12-30 backlog).

1. A long compound topic whose only PII token is ``name``
   (pytest tmp dir ``test_commit_default_name_write0``, the
   first-run data directory under it) read as a labelled name
   value, so ``ensure_integrity_key`` refused the data
   directory and first-run commit failed.  Short label forms
   and prefixes carrying another PII label still refuse.
2. Reflection journal truncation: long strengths are capped
   by the engine at exactly 3999 chars with a ``<truncated>``
   tail, cutting listed items mid-item; result
   reconciliation read that engine shape as a fabricated
   strengths list and ``reflect`` crashed.  A short forged
   ``<truncated>`` tail still refuses.
"""
import time

import pytest

from src.ai.reasoning.reflection import (
    CritiqueScore, CritiqueDimension, ReflectionEngine,
    ReflectionEntry, ReflectionPhase, ReflectionResult,
    SelfCritique)
from src.common.catalog_value import label_or_none
from src.common.key_value import judged_key_path

NOW = time.time()


def test_name_only_topic_path_segment_keeps_label_refuses():
    for good in ("test_commit_default_name_write0",
                 "test_commit_saves_custom_workspace_name0",
                 "test_wizard_default_name_writes_no_settings_file0",
                 "test_space_and_name_gates0",
                 "test_commit_default_name_write_1234",
                 "test_commit_saves_custom_workspace_name1234"):
        assert judged_key_path("/tmp/" + good) is not None, good
        assert label_or_none(good, 4096) == good, good
    for bad in ("full_name_1234", "workspace_name1234",
                "magic_link-abc123.txt",
                "身份证号-110101199001011234.txt",
                "test_phone_name_write1234"):
        assert judged_key_path("/tmp/" + bad) is None, bad
        assert label_or_none(bad, 4096) is None, bad


def _critique(strengths):
    return SelfCritique(0.5, [], "s", strengths, [], [])


def test_reflect_long_strengths_truncated_journal_keeps():
    engine = ReflectionEngine(max_iterations=1, target_score=0.99)
    result = engine.reflect(
        lambda ctx, critique=None: "out",
        lambda out, ctx: _critique(["x" * 4000, "y" * 4000]))
    assert result.final_score == 0.5
    assert all(len(e.content) <= 4096 for e in result.journal)


def test_forged_short_truncated_strengths_still_refuses():
    critique = SelfCritique(
        0.5, [CritiqueScore(CritiqueDimension.ACCURACY, 0.5, "ok")],
        "summary", ["fabricated"], [], ["fix it"])
    journal = [
        ReflectionEntry("a1", 1, ReflectionPhase.ACTION, "out",
                        None, {}, NOW + 1),
        ReflectionEntry("o1", 1, ReflectionPhase.OBSERVATION,
                        "Score: 0.50", critique, {"score": 0.5},
                        NOW + 2),
        ReflectionEntry(
            "r1", 1, ReflectionPhase.REFLECTION,
            "Overall score: 0.500\nStrengths (1):\n"
            "  + fab\n<truncated>",
            None, {"score": 0.5, "previous_score": None},
            NOW + 3),
    ]
    with pytest.raises(ValueError):
        ReflectionResult(1, "out", 0.5, [], journal, False, 1.0)
