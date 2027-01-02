#!/usr/bin/env python3
"""Queue face POC: pika + kafka-python whole official usage.

SBOM winner batch 7 (2027-01-01). Licence adjudication first:
- pika 1.5.2 is BSD-3-Clause (PyPI license field re-read
  2027-01-01; wheel LICENSE read 2026-12-30 patrol5), shipped
  AMQP/RabbitMQ client sole authority, single exit
  src/common/amqp_url.py, entry text-tools amqp-url-check.
- kafka-python 3.0.13 is Apache-2.0 (PyPI license_expression
  re-read 2027-01-01; wheel LICENSE read 2026-12-30 patrol6),
  shipped Kafka client sole authority, single exit
  src/common/kafka_bootstrap.py, entry kafka-bootstrap-check.
- "Pick one" adjudication: AMQP and Kafka are different wire
  protocols, not duplicate organs -- pika cannot speak Kafka
  and kafka-python cannot speak AMQP.  Like batch 5
  (minio+nats) and batch 6 (prometheus+langfuse), each
  protocol keeps its one winner; same-protocol alternative
  clients (aio-pika, confluent-kafka, ...) are the losers and
  are not installed.  Deleting either shipped client would
  delete a capability, not redundancy.
- RabbitMQ server is MPL-2.0 (file-level copyleft): used
  unmodified only as an ephemeral Actions fixture, digest
  pinned, never bundled, never shipped, no modified MPL file
  distributed.  Apache Kafka server is Apache-2.0; official
  image apache/kafka digest pinned as ephemeral fixture only.
  Jarvis queue authority stays LocalScheduler + SQLite
  outbox; no production RabbitMQ/Kafka wiring claimed:
  NOT_VERIFIED.

Whole official usage exercised for real on the runner:
pika BlockingConnection/URLParameters, confirm_delivery,
exchange_declare/queue_declare/queue_bind, basic_publish,
basic_get/basic_ack/basic_nack, queue_delete/exchange_delete
against a real RabbitMQ broker; kafka-python
KafkaAdminClient create_topics/list_topics/delete_topics,
KafkaProducer send/flush, KafkaConsumer poll/commit against
a real single-node KRaft Kafka broker.  Exact PyPI pins via
packaging/ci-queue-poc-requirements.txt (--require-hashes).
Production RabbitMQ/Kafka cluster, TLS/auth, real user
messages: NOT_VERIFIED.
"""
from __future__ import annotations

import secrets
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PINNED = {"pika": "1.5.2", "kafka-python": "3.0.13"}
RABBIT_IMAGE = ("rabbitmq:4.1-alpine@sha256:"
                "2a9fb5a6f038b482dda21de3adb25c250db2dcfbfdc48983"
                "2071cf62309f93d6")
KAFKA_IMAGE = ("apache/kafka:4.0.0@sha256:"
               "3f7b939115cd4872e9cee9369d80bd69712fde55f9902f46d"
               "793f64848dedc75")
SENTINEL = b"jarvis-queue-face-sentinel\n" * 64


def run(*args, timeout=600):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def digest(image):
    return run("docker", "image", "inspect", image, "--format",
               "{{index .RepoDigests 0}}", timeout=60).stdout.strip()


def pika_poc():
    import pika
    from src.common.amqp_url import amqp_url_check

    parsed = amqp_url_check("amqp://mq.example.com:5672/prod")
    assert parsed and parsed["provider"] == "pika", parsed
    assert parsed["host"] == "mq.example.com", parsed
    assert parsed["virtual_host"] == "prod", parsed

    name = "jarvis-rabbit-poc"
    run("docker", "rm", "-f", name, timeout=60)
    user = "poc" + secrets.token_hex(4)
    password = secrets.token_hex(12)
    proc = run(
        "docker", "run", "-d", "--name", name,
        "-p", "127.0.0.1:15673:5672",
        "-e", f"RABBITMQ_DEFAULT_USER={user}",
        "-e", f"RABBITMQ_DEFAULT_PASS={password}",
        RABBIT_IMAGE)
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        url = f"amqp://{user}:{password}@127.0.0.1:15673/%2F"
        deadline = time.time() + 300
        conn = None
        while conn is None:
            try:
                conn = pika.BlockingConnection(
                    pika.URLParameters(url))
            except Exception:
                if time.time() > deadline:
                    raise
                time.sleep(3)
        try:
            channel = conn.channel()
            channel.confirm_delivery()
            channel.exchange_declare(
                exchange="jarvis.poc", exchange_type="direct",
                durable=True)
            declared = channel.queue_declare(
                queue="jarvis.poc.q", durable=True)
            assert declared.method.queue == "jarvis.poc.q"
            channel.queue_bind(queue="jarvis.poc.q",
                               exchange="jarvis.poc",
                               routing_key="sentinel")
            ok = channel.basic_publish(
                exchange="jarvis.poc", routing_key="sentinel",
                body=SENTINEL,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/octet-stream"))
            # pika 1.5.2 confirm mode: nack/unroutable raise,
            # success returns True or None (run 53220549197)
            assert ok is not False, ok
            method, props, body = channel.basic_get(
                queue="jarvis.poc.q", auto_ack=False)
            assert method is not None and body == SENTINEL
            channel.basic_ack(delivery_tag=method.delivery_tag)
            ok = channel.basic_publish(
                exchange="jarvis.poc", routing_key="sentinel",
                body=b"nack-me")
            assert ok is not False, ok
            method, props, body = channel.basic_get(
                queue="jarvis.poc.q", auto_ack=False)
            assert body == b"nack-me", body
            channel.basic_nack(
                delivery_tag=method.delivery_tag, requeue=False)
            method, props, body = channel.basic_get(
                queue="jarvis.poc.q", auto_ack=True)
            assert method is None, method  # queue drained
            channel.queue_delete(queue="jarvis.poc.q")
            channel.exchange_delete(exchange="jarvis.poc")
        finally:
            conn.close()
        print(f"PIKA_POC PASS version={PINNED['pika']} "
              f"bytes={len(SENTINEL)} server={RABBIT_IMAGE} "
              f"digest={digest(RABBIT_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


def kafka_poc():
    from kafka import KafkaConsumer, KafkaProducer
    from kafka.admin import KafkaAdminClient, NewTopic
    from src.common.kafka_bootstrap import kafka_bootstrap_check

    parsed = kafka_bootstrap_check("127.0.0.1:19092")
    assert parsed and parsed["provider"] == "kafka-python", parsed
    assert parsed["brokers"][0]["port"] == 19092, parsed

    name = "jarvis-kafka-poc"
    run("docker", "rm", "-f", name, timeout=60)
    env = {
        "KAFKA_NODE_ID": "1",
        "KAFKA_PROCESS_ROLES": "broker,controller",
        "KAFKA_LISTENERS": "PLAINTEXT://:9092,CONTROLLER://:9093",
        "KAFKA_ADVERTISED_LISTENERS":
            "PLAINTEXT://127.0.0.1:19092",
        "KAFKA_CONTROLLER_LISTENER_NAMES": "CONTROLLER",
        "KAFKA_LISTENER_SECURITY_PROTOCOL_MAP":
            "CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT",
        "KAFKA_CONTROLLER_QUORUM_VOTERS": "1@localhost:9093",
        "KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR": "1",
        "KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR": "1",
        "KAFKA_TRANSACTION_STATE_LOG_MIN_ISR": "1",
        "KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS": "0",
        "KAFKA_AUTO_CREATE_TOPICS_ENABLE": "false",
        "KAFKA_CLUSTER_ID": "MkU3OEVBNTcwNTJENDM2Qk",
    }
    args = ["docker", "run", "-d", "--name", name,
            "-p", "127.0.0.1:19092:9092"]
    for key, value in env.items():
        args += ["-e", f"{key}={value}"]
    args.append(KAFKA_IMAGE)
    proc = run(*args)
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        bootstrap = "127.0.0.1:19092"
        deadline = time.time() + 300
        admin = None
        while admin is None:
            try:
                candidate = KafkaAdminClient(
                    bootstrap_servers=bootstrap,
                    client_id="jarvis-poc-admin",
                    request_timeout_ms=10000)
                candidate.list_topics()
                admin = candidate
            except Exception:
                if time.time() > deadline:
                    raise
                time.sleep(3)
        try:
            admin.create_topics([NewTopic(
                name="jarvis.poc", num_partitions=1,
                replication_factor=1)])
            assert "jarvis.poc" in admin.list_topics()
            producer = KafkaProducer(
                bootstrap_servers=bootstrap, acks="all",
                retries=5)
            try:
                meta = producer.send(
                    "jarvis.poc", key=b"sentinel",
                    value=SENTINEL).get(timeout=60)
                assert meta.topic == "jarvis.poc", meta
                assert meta.offset == 0, meta
                producer.flush(timeout=30)
            finally:
                producer.close()
            consumer = KafkaConsumer(
                "jarvis.poc", bootstrap_servers=bootstrap,
                group_id="jarvis-poc-group",
                auto_offset_reset="earliest",
                enable_auto_commit=False,
                consumer_timeout_ms=60000)
            try:
                records = []
                deadline = time.time() + 120
                while not records and time.time() < deadline:
                    batch = consumer.poll(timeout_ms=10000)
                    for partition_records in batch.values():
                        records.extend(partition_records)
                assert len(records) == 1, records
                assert records[0].key == b"sentinel", records[0]
                assert records[0].value == SENTINEL
                consumer.commit()
            finally:
                consumer.close()
            admin.delete_topics(["jarvis.poc"])
        finally:
            admin.close()
        print(f"KAFKA_POC PASS version={PINNED['kafka-python']} "
              f"bytes={len(SENTINEL)} server={KAFKA_IMAGE} "
              f"digest={digest(KAFKA_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


def main():
    for pkg, want in PINNED.items():
        got = version(pkg)
        assert got == want, f"{pkg} {got} != pinned {want}"
    pika_poc()
    kafka_poc()
    print("QUEUE_POC PASS pika+kafka-python whole official "
          "usage; production RabbitMQ/Kafka NOT_VERIFIED")


if __name__ == "__main__":
    main()
