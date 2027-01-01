"""OTel Collector whole-official-set POC (Actions runner only).

重活预检 (precheck, verified before run):
- Official contrib image otel/opentelemetry-collector-
  contrib:0.167.0 pinned (never latest; Apache-2.0).
  Since v0.110.0 receivers listen on localhost by default,
  so the POC config binds 0.0.0.0 explicitly inside the
  throwaway container, ports published to 127.0.0.1 only.
- Config: health_check extension (13133) + OTLP receiver
  (4318 HTTP) -> debug exporter (verbosity detailed).
  No backend, no credentials, no shipped telemetry.
- Assert health 200, POST one real OTLP/JSON span to
  /v1/traces, then assert the collector log shows the span
  name via the debug exporter (receive->process->export
  whole pipeline, not just process boot).
- Production wiring (endpoint/auth/retention/log privacy)
  NOT_VERIFIED here. Heavy image runs on Actions only,
  never this host (no Docker on the VM by Hughes order).
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

IMAGE = "otel/opentelemetry-collector-contrib:0.167.0@sha256:f563e1c93442c64c14b6922c9ec92ef611b74af509987e17014e685d64f2b8d0"
NAME = "jarvis-otel-collector-poc"
SPAN_NAME = "jarvis-otel-collector-poc-span"

CONFIG = """\
extensions:
  health_check:
    endpoint: 0.0.0.0:13133
receivers:
  otlp:
    protocols:
      http:
        endpoint: 0.0.0.0:4318
exporters:
  debug:
    verbosity: detailed
service:
  extensions: [health_check]
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
"""


def _request(url: str, data: bytes | None = None,
             timeout: float = 5.0) -> tuple[int, str]:
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(4096).decode(
                "utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(4096).decode("utf-8", "replace")


def _span_payload() -> bytes:
    now_ns = str(time.time_ns())
    return json.dumps({"resourceSpans": [{
        "resource": {"attributes": [{
            "key": "service.name",
            "value": {"stringValue": "jarvis-poc"}}]},
        "scopeSpans": [{"spans": [{
            "traceId": "5b8efff798038103d269b633813fc60c",
            "spanId": "eee19b7ec3c1b174",
            "name": SPAN_NAME,
            "kind": 1,
            "startTimeUnixNano": now_ns,
            "endTimeUnixNano": now_ns}]}]}]}).encode()


def main() -> int:
    subprocess.run(["docker", "rm", "-f", NAME], timeout=60,
                   capture_output=True, check=False)
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "config.yaml"
        config.write_text(CONFIG, encoding="utf-8")
        subprocess.run(
            ["docker", "run", "-d", "--name", NAME,
             "-p", "127.0.0.1:4318:4318",
             "-p", "127.0.0.1:13133:13133",
             "-v", f"{config}:/etc/otelcol-contrib/config.yaml:ro",
             IMAGE], check=True, timeout=300)
    try:
        deadline = time.time() + 180
        health = None
        while time.time() < deadline:
            try:
                code, body = _request("http://127.0.0.1:13133/")
                if code == 200:
                    health = body
                    break
            except OSError:
                pass
            time.sleep(3)
        if health is None:
            logs = subprocess.run(
                ["docker", "logs", "--tail", "100", NAME],
                capture_output=True, text=True, check=False, timeout=60)
            print(logs.stdout[-4000:], logs.stderr[-4000:])
            raise AssertionError("collector health never 200")
        print("health:", health.strip()[:300])
        code, body = _request(
            "http://127.0.0.1:4318/v1/traces",
            data=_span_payload(), timeout=15)
        print("OTLP POST status:", code, body[:300])
        assert code == 200, code
        seen = False
        for _ in range(20):
            logs = subprocess.run(
                ["docker", "logs", NAME], capture_output=True,
                text=True, check=False, timeout=60)
            if SPAN_NAME in logs.stdout + logs.stderr:
                seen = True
                break
            time.sleep(2)
        assert seen, "span never reached debug exporter log"
        print("PASS otel collector contrib 0.167.0 whole "
              "official set receive->export span; production "
              "wiring/backend NOT_VERIFIED")
        return 0
    finally:
        subprocess.run(["docker", "rm", "-f", NAME], timeout=60,
                       capture_output=True, check=False)


if __name__ == "__main__":
    raise SystemExit(main())
