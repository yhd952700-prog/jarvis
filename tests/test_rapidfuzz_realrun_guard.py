"""RapidFuzz real-run guard: fuzzy matching via mature MIT library."""
from src.common.fuzzy_match import best_match, similarity


def test_similarity_real_scores():
    assert similarity("jarvis", "jarvis") == 100.0
    assert 80.0 < similarity("贾维斯工作台", "贾维斯工作臺") < 100.0
    assert similarity("calendar", "贾维斯") < 50.0


def test_best_match_picks_closest():
    hit = best_match("jarvis workbench", ["calendar", "jarvis workbench", "贾维斯"])
    assert hit is not None and hit[0] == "jarvis workbench" and hit[1] == 100.0


def test_best_match_cutoff_and_garbage():
    assert best_match("zzzzzz", ["calendar"], score_cutoff=90.0) is None
    assert best_match("", ["calendar"]) is None
    assert best_match("x", []) is None
    assert best_match(None, ["calendar"]) is None
    assert similarity(None, "x") is None
    assert similarity("x", 123) is None
