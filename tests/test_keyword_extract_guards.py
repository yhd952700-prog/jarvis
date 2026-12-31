"""Guards: keyword extraction/replacement via flashtext single exit (patrol-q)."""
from src.common.keyword_extract import extract_keywords, replace_keywords


def test_extract_chinese_and_english_aliases():
    keywords = {"贾维斯": "JARVIS", "工作台": "工作台", "New York": "NYC"}
    text = "贾维斯打开工作台，去New York开会，贾维斯"
    assert extract_keywords(text, keywords) == ["JARVIS", "工作台", "NYC", "JARVIS"]


def test_replace_and_case_insensitive():
    assert replace_keywords("Jarvis和贾维斯", {"产品名": ["贾维斯", "Jarvis"]}) == "产品名和产品名"
    assert extract_keywords("jarvis JARVIS", ["Jarvis"]) == ["Jarvis", "Jarvis"]


def test_blind_random_and_garbage():
    import random

    rng = random.Random(20261229)
    words = [f"关键词{rng.randint(1, 99999)}" for _ in range(3)]
    text = "、".join(words)
    assert extract_keywords(text, words) == words
    assert extract_keywords(None, ["贾维斯"]) is None
    assert extract_keywords("贾维斯", None) is None
    assert extract_keywords("贾维斯", []) is None
    assert extract_keywords("", ["贾维斯"]) == []
    assert replace_keywords(None, {"x": ["y"]}) is None
    assert replace_keywords("贾维斯", {"": ["贾维斯"]}) is None
    assert extract_keywords(True, ["贾维斯"]) is None
