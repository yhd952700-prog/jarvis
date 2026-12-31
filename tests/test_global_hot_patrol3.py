"""asyncpg single-exit guard, Hughes 2026-12-30 global hot patrol3."""
from src.common.postgres_dsn import postgres_dsn_check


def test_postgres_dsn_check_parses_without_echoing_secret():
    out = postgres_dsn_check(
        "postgresql://alice:s3cret@db.example.com:5433/shop"
        "?sslmode=require")
    assert out is not None
    assert out["provider"] == "asyncpg"
    assert out["database"] == "shop"
    assert out["hosts"] == [["db.example.com", 5433]]
    assert out["has_credentials"] is True
    assert "s3cret" not in str(out)
    assert "alice" not in str(out)


def test_postgres_dsn_check_rejects_bad_input():
    assert postgres_dsn_check("") is None
    assert postgres_dsn_check("http://example.com") is None
    assert postgres_dsn_check("postgresql://") is None
    assert postgres_dsn_check(None) is None
