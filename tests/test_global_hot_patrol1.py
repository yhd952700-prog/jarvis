"""Faker single-exit guard, Hughes 2026-12-30 global hot patrol1."""
from src.common.fake_data import fake_people


def test_fake_people_seeded_deterministic():
    out = fake_people(seed=42, count=3, locale="en_US")
    assert out is not None
    assert out["provider"] == "Faker"
    assert out["count"] == 3
    assert len(out["people"]) == 3
    assert all(p["name"] and "@" in p["email"] for p in out["people"])
    assert fake_people(seed=42, count=3, locale="en_US") == out


def test_fake_people_rejects_bad_input():
    assert fake_people(seed="x", count=3, locale="en_US") is None
    assert fake_people(seed=1, count=0, locale="en_US") is None
    assert fake_people(seed=1, count=99, locale="en_US") is None
    assert fake_people(seed=1, count=3, locale="xx_XX") is None
