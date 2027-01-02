#!/usr/bin/env python3
"""Notify/cache face POC: ntfy + Valkey whole official usage.

SBOM winner batch 8 (2027-01-01). Licence adjudication first:
- ntfy server dual licensed Apache-2.0 OR GPL-2.0; Jarvis
  elects the Apache-2.0 path only, no GPL code taken or
  distributed. Official image binwiederhier/ntfy digest
  pinned, ephemeral Actions fixture only, never bundled.
  Official usage is plain HTTP: POST publish to a topic
  (Title/Priority/Tags headers), JSON subscribe stream,
  poll/cache replay. No SDK exists to install; stdlib HTTP
  is the official client surface. Single exit
  src/common/ntfy_status.py, entry text-tools ntfy-check.
- Valkey server BSD-3-Clause wins the cache-server face;
  Redis server 8+ AGPLv3 is restricted: never taken, not
  bundled, not a CI fixture. Official client valkey-py
  6.2.0 MIT exercised whole here via hash-pinned CI closure
  only, NOT shipped (redis-py MIT stays the shipped RESP
  client organ; a second shipped client = duplicate).
  Official image valkey/valkey digest pinned fixture only.
  Single exit src/common/valkey_status.py, entry
  text-tools valkey-check.
Production ntfy host/auth/TLS, real phone push, production
Valkey cluster/TLS/auth/persistence: NOT_VERIFIED.
"""
from __future__ import annotations

import json
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PINNED = {"valkey": "6.2.0"}
NTFY_IMAGE = ("binwiederhier/ntfy:v2.41.0@sha256:"
              "08ef0c00ff7d0d6b2bbd706944fdd3e0da30f317905426ffbc76c3d73d33cb90")
VALKEY_IMAGE = ("valkey/valkey:9.2.2-alpine@sha256:"
                "63acba13b60aa26caba528dd1db935fc635607daf043cd49f76162187059784c")
SENTINEL = "jarvis-notify-cache-sentinel-" + "x" * 64


def run(*args, timeout=600):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def digest(image):
    return run("docker", "image", "inspect", image, "--format",
               "{{index .RepoDigests 0}}", timeout=60).stdout.strip()


def http(method, url, data=None, headers=None, timeout=30):
    req = urllib.request.Request(url, data=data, method=method,
                                 headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def ntfy_poc():
    from src.common.ntfy_status import IMAGE, ntfy_status

    assert IMAGE == NTFY_IMAGE
    status = ntfy_status()
    assert status["provider"] == "ntfy", status
    assert status["licence"] == "Apache-2.0", status
    assert status["bundled"] is False and status["runs_ntfy"] is False

    name = "jarvis-ntfy-poc"
    run("docker", "rm", "-f", name, timeout=60)
    proc = run(
        "docker", "run", "-d", "--name", name,
        "-p", "127.0.0.1:18080:80",
        "-e", "NTFY_BASE_URL=http://127.0.0.1:18080",
        "-e", "NTFY_CACHE_FILE=/tmp/cache.db",
        "-e", "NTFY_AUTH_DEFAULT_ACCESS=read-write",
        NTFY_IMAGE, "serve")
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        base = "http://127.0.0.1:18080"
        deadline = time.time() + 180
        while True:
            try:
                code, body = http("GET", base + "/v1/health",
                                  timeout=5)
                if code == 200 and json.loads(body).get("healthy"):
                    break
            except Exception:
                if time.time() > deadline:
                    raise
                time.sleep(2)
        topic = "jarvis-poc-" + secrets.token_hex(6)

        # Live JSON subscribe stream in a thread, then publish.
        received = []

        def subscribe():
            req = urllib.request.Request(
                f"{base}/{topic}/json")
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    for line in resp:
                        if not line.strip():
                            continue
                        event = json.loads(line)
                        received.append(event)
                        if event.get("event") == "message":
                            return
            except Exception as exc:  # surfaced by assert below
                received.append({"event": "error", "error": str(exc)})

        thread = threading.Thread(target=subscribe, daemon=True)
        thread.start()
        time.sleep(2)
        code, body = http(
            "POST", f"{base}/{topic}",
            data=SENTINEL.encode(),
            headers={"Title": "Jarvis POC", "Priority": "4",
                     "Tags": "white_check_mark"})
        assert code == 200, (code, body)
        published = json.loads(body)
        assert published["event"] == "message", published
        assert published["message"] == SENTINEL, published
        assert published["title"] == "Jarvis POC", published
        assert published["priority"] == 4, published
        thread.join(timeout=30)
        messages = [e for e in received if e.get("event") == "message"]
        assert messages and messages[0]["message"] == SENTINEL, received

        # Poll/cache replay of the same message.
        code, body = http(
            "GET", f"{base}/{topic}/json?poll=1&since=all")
        assert code == 200, (code, body)
        polled = [json.loads(line) for line in body.splitlines()
                  if line.strip()]
        assert any(e.get("message") == SENTINEL for e in polled), polled
        print(f"NTFY_POC PASS version=v2.41.0 topic={topic} "
              f"server={NTFY_IMAGE} digest={digest(NTFY_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


def valkey_poc():
    import valkey
    from src.common.valkey_status import IMAGE, valkey_status

    assert IMAGE == VALKEY_IMAGE
    status = valkey_status()
    assert status["provider"] == "valkey", status
    assert status["licence"] == "BSD-3-Clause", status
    assert status["bundled"] is False
    assert status["runs_valkey"] is False

    name = "jarvis-valkey-poc"
    run("docker", "rm", "-f", name, timeout=60)
    proc = run(
        "docker", "run", "-d", "--name", name,
        "-p", "127.0.0.1:16379:6379",
        VALKEY_IMAGE, "valkey-server",
        "--save", "", "--appendonly", "no")
    assert proc.returncode == 0, proc.stderr[-2000:]
    try:
        client = valkey.Valkey(host="127.0.0.1", port=16379,
                               socket_connect_timeout=5)
        deadline = time.time() + 180
        while True:
            try:
                if client.ping():
                    break
            except Exception:
                if time.time() > deadline:
                    raise
                time.sleep(2)
        info = client.info("server")
        server_version = info.get("valkey_version") or info.get(
            "redis_version")
        assert str(server_version).startswith("9.2"), info
        assert client.set("jarvis:poc", SENTINEL, ex=120) is True
        assert client.get("jarvis:poc") == SENTINEL.encode()
        assert 0 < client.ttl("jarvis:poc") <= 120
        assert client.hset("jarvis:hash", mapping={
            "a": "1", "b": "2"}) == 2
        assert client.hgetall("jarvis:hash") == {
            b"a": b"1", b"b": b"2"}
        assert client.rpush("jarvis:list", "x", "y") == 2
        assert client.lrange("jarvis:list", 0, -1) == [b"x", b"y"]
        pipe = client.pipeline()
        pipe.incr("jarvis:count")
        pipe.incrby("jarvis:count", 41)
        assert pipe.execute() == [1, 42]
        assert client.eval(
            "return redis.call('get', KEYS[1])",
            1, "jarvis:poc") == SENTINEL.encode()
        pubsub = client.pubsub()
        pubsub.subscribe("jarvis:chan")
        first = pubsub.get_message(timeout=10)
        assert first and first["type"] == "subscribe", first
        assert client.publish("jarvis:chan", SENTINEL) == 1
        got = pubsub.get_message(timeout=10)
        assert got and got["type"] == "message", got
        assert got["data"] == SENTINEL.encode(), got
        pubsub.close()
        assert client.delete(
            "jarvis:poc", "jarvis:hash", "jarvis:list",
            "jarvis:count") == 4
        assert client.exists("jarvis:poc") == 0
        client.close()
        print(f"VALKEY_POC PASS client={PINNED['valkey']} "
              f"server_version={server_version} "
              f"server={VALKEY_IMAGE} digest={digest(VALKEY_IMAGE)}")
    finally:
        run("docker", "rm", "-f", name, timeout=60)


def main():
    for pkg, want in PINNED.items():
        got = version(pkg)
        assert got == want, f"{pkg} {got} != pinned {want}"
    ntfy_poc()
    valkey_poc()
    print("NOTIFY_CACHE_POC PASS ntfy+valkey whole official "
          "usage; production notify/cache NOT_VERIFIED")


if __name__ == "__main__":
    main()
