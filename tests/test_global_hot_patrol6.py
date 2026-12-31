"""kafka-python single-exit guard, Hughes 2026-12-30 patrol6."""
from src.common.kafka_bootstrap import kafka_bootstrap_check


def test_kafka_bootstrap_check_parses_brokers():
    out = kafka_bootstrap_check(
        "broker1.example.com:9092,broker2.example.com,[::1]:9093")
    assert out is not None
    assert out["provider"] == "kafka-python"
    assert out["broker_count"] == 3
    assert out["brokers"][0] == {
        "host": "broker1.example.com", "port": 9092,
        "family": "unspec"}
    assert out["brokers"][1]["port"] == 9092
    assert out["brokers"][2]["host"] == "::1"
    assert out["brokers"][2]["family"] == "ipv6"


def test_kafka_bootstrap_check_rejects_bad_input():
    assert kafka_bootstrap_check("") is None
    assert kafka_bootstrap_check("garbage:abc") is None
    assert kafka_bootstrap_check("host:99999") is None
    assert kafka_bootstrap_check(":9092") is None
    assert kafka_bootstrap_check("kafka://host:9092") is None
    assert kafka_bootstrap_check("user:pass@host:9092") is None
    assert kafka_bootstrap_check("host:9092,,other:9092") is None
    assert kafka_bootstrap_check(None) is None
