"""E6 526-550 vault strength + usage report helpers."""
from src.gateway.vault import password_strength

def test_strength_weak_and_strong():
    assert password_strength("abc")["score"] <= 1
    assert password_strength("Str0ng!Passw0rd#2026")["score"] == 4
    assert password_strength("")["label"] == "很弱"
