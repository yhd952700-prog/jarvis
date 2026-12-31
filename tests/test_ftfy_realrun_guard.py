"""ftfy real-run guard: mojibake repair via mature Apache-2.0 library."""
from src.common.text_repair import repair_text


def test_repairs_mojibake():
    assert repair_text("cafÃ© â€“ Jarvis") == "café – Jarvis"
    assert repair_text("â€œhelloâ€\x9d") == '"hello"'


def test_clean_text_unchanged():
    assert repair_text("贾维斯工作台") == "贾维斯工作台"
    assert repair_text("plain ascii") == "plain ascii"


def test_garbage_none():
    assert repair_text(None) is None
    assert repair_text(123) is None
    assert repair_text(b"bytes") is None
