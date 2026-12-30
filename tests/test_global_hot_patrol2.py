"""pymongo single-exit guard, Hughes 2026-12-30 global hot patrol2."""
from src.common.mongo_uri import mongo_uri_check


def test_mongo_uri_check_parses_without_echoing_secret():
    out = mongo_uri_check(
        "mongodb://alice:s3cret@db1.example.com:27017,"
        "db2.example.com/shop?replicaSet=rs0")
    assert out is not None
    assert out["provider"] == "pymongo"
    assert out["database"] == "shop"
    assert out["hosts"] == [["db1.example.com", 27017],
                             ["db2.example.com", 27017]]
    assert out["has_credentials"] is True
    assert "s3cret" not in str(out)
    assert "alice" not in str(out)


def test_mongo_uri_check_rejects_bad_input():
    assert mongo_uri_check("") is None
    assert mongo_uri_check("http://example.com") is None
    assert mongo_uri_check("mongodb://") is None
    assert mongo_uri_check(None) is None
