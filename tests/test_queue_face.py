"""Queue face guard: licence split + whole-official pins.

SBOM winner batch 7: pika (BSD-3-Clause) is the AMQP sole
authority and kafka-python (Apache-2.0) is the Kafka sole
authority -- different wire protocols, not duplicates, so
each protocol keeps its one winner (batch 5/6 precedent).
RabbitMQ server is MPL-2.0 and Kafka server is Apache-2.0;
both are ephemeral digest-pinned CI fixtures only, never
bundled.  This guard pins that adjudication and both
shipped entries.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pika_winner_pin_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"pika>=1.5.2"' in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "pika==1.5.2" in req
    exit_src = (ROOT / "src/common/amqp_url.py").read_text()
    assert "import pika" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "amqp_url.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from pika import" not in text, path
        assert "\nimport pika" not in text, path


def test_kafka_winner_pin_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"kafka-python>=3.0.13"' in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "kafka-python==3.0.13" in req
    exit_src = (ROOT / "src/common/kafka_bootstrap.py").read_text()
    assert "from kafka.cluster import" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name in ("kafka_bootstrap.py",
                         "text_tools_api.py"):
            continue
        text = path.read_text(errors="ignore")
        assert "from kafka import" not in text, path
        assert "from kafka." not in text, path
        assert "\nimport kafka" not in text, path


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"amqp-url-check"' in api
    assert '"kafka-bootstrap-check"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: pika" in registry
    assert "name: kafka-python" in registry
    assert "MPL-2.0" in registry  # RabbitMQ adjudication
    notice = (ROOT / "NOTICE.md").read_text()
    assert "pika (BSD-3-Clause" in notice
    assert "kafka-python (Apache-2.0, 3.0.13)" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    assert "pkg:pypi/pika@1.5.2" in sbom
    assert "pkg:pypi/kafka-python@3.0.13" in sbom


def test_poc_and_workflow_pinned_fixtures_only():
    poc = (ROOT / "scripts/queue_poc.py").read_text()
    assert '"pika": "1.5.2"' in poc
    assert '"kafka-python": "3.0.13"' in poc
    assert "rabbitmq:4.1-alpine@sha256:" in poc
    assert "apache/kafka:4.0.0@sha256:" in poc
    assert "MPL-2.0" in poc and "never bundled" in poc
    assert ":latest" not in poc
    for op in ("BlockingConnection", "confirm_delivery",
               "exchange_declare", "queue_declare", "queue_bind",
               "basic_publish", "basic_get", "basic_ack",
               "basic_nack", "queue_delete", "exchange_delete",
               "KafkaAdminClient", "create_topics",
               "list_topics", "delete_topics", "KafkaProducer",
               "KafkaConsumer", "poll", "commit"):
        assert op in poc, op
    assert "NOT_VERIFIED" in poc
    wf = (ROOT / ".github/workflows"
          / "queue-verify.yml").read_text()
    assert "--require-hashes" in wf
    assert "packaging/ci-queue-poc-requirements.txt" in wf
    req = (ROOT / "packaging"
           / "ci-queue-poc-requirements.txt").read_text()
    assert "pika==1.5.2" in req
    assert "kafka-python==3.0.13" in req
    assert "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf
