"""pika single-exit guard, Hughes 2026-12-30 global hot patrol5."""
from src.common.amqp_url import amqp_url_check


def test_amqp_url_check_parses_without_echoing_secret():
    out = amqp_url_check(
        "amqps://user:s3cret@mq.example.com:5671/prod?heartbeat=30")
    assert out is not None
    assert out["provider"] == "pika"
    assert out["scheme"] == "amqps"
    assert out["host"] == "mq.example.com"
    assert out["port"] == 5671
    assert out["virtual_host"] == "prod"
    assert out["tls"] is True
    assert out["heartbeat"] == 30
    assert out["has_credentials"] is True
    assert "s3cret" not in str(out)
    assert "user" not in str(out)


def test_amqp_url_check_rejects_bad_input():
    assert amqp_url_check("") is None
    assert amqp_url_check("garbage") is None
    assert amqp_url_check("http://mq.example.com") is None
    assert amqp_url_check("amqp://") is None
    assert amqp_url_check("amqp://user:pass@/") is None
    assert amqp_url_check("amqp://mq.example.com:99999/") is None
    assert amqp_url_check(None) is None
