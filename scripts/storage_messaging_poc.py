#!/usr/bin/env python3
"""Storage/messaging face POC: minio + nats-py whole official usage.

SBOM winner batch 5 (2027-01-01). Licence adjudication first:
- minio-py 7.2.20 client SDK is Apache-2.0 (wheel LICENSE read
  2026-12-30 patrol9) and is the shipped S3 object-storage sole
  authority, single exit src/common/minio_endpoint.py, entry
  text-tools minio-endpoint-check.
- The MinIO *server* is AGPL-3.0, archived/frozen upstream
  (community edition source-only, no security fixes): restricted,
  never taken, never bundled, not even as a CI fixture. The S3
  server side of this POC is SeaweedFS 4.57 (Apache-2.0) official
  image as an ephemeral Actions fixture only -- not shipped, not
  a second storage authority. Production S3 server choice
  (SeaweedFS/RustFS/cloud S3) stays a Hughes host decision:
  NOT_VERIFIED.
- nats-py 2.17.0 client is Apache-2.0 (wheel LICENSE read
  2026-12-30 patrol7), shipped NATS client sole authority,
  single exit src/common/nats_url.py, entry nats-url-check.
  NATS server is Apache-2.0; official image nats:2.15.4-alpine
  exact tag pin as ephemeral Actions fixture with JetStream on.
  Jarvis messaging authority stays LocalScheduler + SQLite
  outbox; no production NATS wiring claimed: NOT_VERIFIED.

Whole official usage exercised for real on the runner:
minio make_bucket/put_object/stat_object/get_object/
list_objects/presigned_get_object/remove_object/remove_bucket
against a real S3 HTTP endpoint, and nats-py connect/subscribe/
publish/request-reply plus JetStream add_stream/publish/
pull_subscribe/fetch/ack/delete_stream. Exact PyPI pins via
packaging/ci-storage-messaging-poc-requirements.txt
(--require-hashes). Real cloud S3 account, real user objects,
production NATS cluster/TLS/auth: NOT_VERIFIED.
"""
from __future__ import annotations

import asyncio
import io
import secrets
import subprocess
import sys
import time
import urllib.request
from datetime import timedelta
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PINNED = {"minio": "7.2.20", "nats-py": "2.17.0"}
NATS_IMAGE = "nats:2.15.4-alpine"
SEAWEED_IMAGE = "chrislusf/seaweedfs:4.57"
SENTINEL = b"jarvis-storage-messaging-face-sentinel\n" * 64


def run(*args, timeout=600):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def wait_http(url, deadline_s=240):
    deadline = time.time() + deadline_s
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return resp.status
        except urllib.error.HTTPError as exc:
            return exc.code  # server answering (e.g. S3 403)
        except Exception as exc:  # not up yet
            last = exc
            time.sleep(3)
    raise AssertionError(f"{url} never answered: {last}")


def digest(image):
    return run("docker", "image", "inspect", image, "--format",
               "{{index .RepoDigests 0}}", timeout=60).stdout.strip()


def minio_poc():
    from minio import Minio
    from src.common.minio_endpoint import minio_endpoint_check

    parsed = minio_endpoint_check("https://s3.example.com/jarvis-poc")
    assert parsed and parsed["provider"] == "minio", parsed
    assert parsed["endpoints"][0]["bucket"] == "jarvis-poc", parsed

    name = "jarvis-seaweed-poc"
    run("docker", "rm", "-f", name, timeout=60)
    access = "poc" + secrets.token_hex(6)
    secret = secrets.token_hex(16)
    proc = run(
        "docker", "run", "-d", "--name", name,
        "-p", "127.0.0.1:18333:8333",
        "-e", f"AWS_ACCESS_KEY_ID={access}",
        "-e", f"AWS_SECRET_ACCESS_KEY={secret}",
        SEAWEED_IMAGE, "server", "-filer", "-s3",
        "-ip.bind=0.0.0.0", "-master.telemetry=false")
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        wait_http("http://127.0.0.1:18333/")
        client = Minio("127.0.0.1:18333", access_key=access,
                       secret_key=secret, secure=False)
        bucket = "jarvis-poc"
        deadline = time.time() + 240
        while True:
            try:
                if not client.bucket_exists(bucket):
                    client.make_bucket(bucket)
                break
            except Exception:
                if time.time() > deadline:
                    raise
                time.sleep(3)
        assert client.bucket_exists(bucket)
        client.put_object(bucket, "sentinel.txt",
                          io.BytesIO(SENTINEL), len(SENTINEL),
                          content_type="text/plain")
        stat = client.stat_object(bucket, "sentinel.txt")
        assert stat.size == len(SENTINEL), stat
        resp = client.get_object(bucket, "sentinel.txt")
        try:
            body = resp.read()
        finally:
            resp.close()
            resp.release_conn()
        assert body == SENTINEL, len(body)
        names = [o.object_name
                 for o in client.list_objects(bucket)]
        assert names == ["sentinel.txt"], names
        url = client.presigned_get_object(
            bucket, "sentinel.txt", expires=timedelta(minutes=5))
        with urllib.request.urlopen(url, timeout=30) as resp:
            assert resp.read() == SENTINEL
        client.remove_object(bucket, "sentinel.txt")
        client.remove_bucket(bucket)
        assert not client.bucket_exists(bucket)
        print(f"MINIO_POC PASS version={PINNED['minio']} "
              f"bytes={len(SENTINEL)} fixture={SEAWEED_IMAGE} "
              f"digest={digest(SEAWEED_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


async def nats_roundtrip():
    import nats
    from src.common.nats_url import nats_url_check

    parsed = nats_url_check("nats://127.0.0.1:14222")
    assert parsed and parsed["provider"] == "nats-py", parsed
    assert parsed["servers"][0]["port"] == 14222, parsed

    nc = await nats.connect("nats://127.0.0.1:14222")
    try:
        sub = await nc.subscribe("jarvis.poc")
        await nc.publish("jarvis.poc", SENTINEL)
        await nc.flush()
        msg = await sub.next_msg(timeout=10)
        assert msg.data == SENTINEL, len(msg.data)

        async def handler(m):
            await m.respond(b"pong:" + m.data)

        await nc.subscribe("jarvis.echo", cb=handler)
        resp = await nc.request("jarvis.echo", b"ping", timeout=10)
        assert resp.data == b"pong:ping", resp.data

        js = nc.jetstream()
        await js.add_stream(name="JARVIS_POC",
                            subjects=["jarvis.js"])
        ack = await js.publish("jarvis.js", SENTINEL)
        assert ack.seq == 1, ack
        psub = await js.pull_subscribe("jarvis.js", "poc-consumer")
        msgs = await psub.fetch(1, timeout=10)
        assert len(msgs) == 1 and msgs[0].data == SENTINEL
        await msgs[0].ack()
        await js.delete_stream("JARVIS_POC")
    finally:
        await nc.drain()


def nats_poc():
    name = "jarvis-nats-poc"
    run("docker", "rm", "-f", name, timeout=60)
    proc = run(
        "docker", "run", "-d", "--name", name,
        "-p", "127.0.0.1:14222:4222",
        "-p", "127.0.0.1:18222:8222",
        NATS_IMAGE, "-js", "-m", "8222")
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        assert wait_http("http://127.0.0.1:18222/healthz") == 200
        asyncio.run(nats_roundtrip())
        print(f"NATS_POC PASS version={PINNED['nats-py']} "
              f"server={NATS_IMAGE} digest={digest(NATS_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


def main():
    for pkg, want in PINNED.items():
        got = version(pkg)
        assert got == want, f"{pkg} {got} != pinned {want}"
    minio_poc()
    nats_poc()
    print("STORAGE_MESSAGING_POC PASS minio+nats-py whole "
          "official usage; real cloud S3/production NATS "
          "NOT_VERIFIED")


if __name__ == "__main__":
    main()
