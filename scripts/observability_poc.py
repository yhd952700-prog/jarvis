#!/usr/bin/env python3
"""Observability face POC: prometheus + langfuse whole official usage.

SBOM winner batch 6 (2027-01-01). Licence adjudication first:
- prometheus-client 0.26.0 (Apache-2.0 AND BSD-2-Clause) is the
  shipped metrics storage/exposition sole authority
  (src/observability/metrics.py + src/reliability/metrics.py shell
  delegating to it; hand-written second exposition deleted in an
  earlier batch), entry GET /v1/metrics/prometheus. The Prometheus
  server is Apache-2.0; official image prom/prometheus:v2.53.3
  pinned by digest (same pin as infra/observability) runs here as
  an ephemeral Actions fixture only -- not bundled, not a second
  storage/alerting authority in production. Production scrape/
  alert wiring stays a Hughes host decision: NOT_VERIFIED.
- langfuse Python SDK 5.4.0 (MIT, Copyright (c) 2022 Finto
  Technologies, wheel LICENSE read) is the shipped Langfuse sole
  authority, single exit src/common/langfuse_status.py, entry
  text-tools langfuse-check. The Langfuse *server* repo is MIT
  core but ee/, web/src/ee/, worker/src/ee/ and
  packages/shared/src/server/ee/ are enterprise-licensed:
  restricted, never taken, never bundled, not even as a CI
  fixture (official server image contains ee code). So the SDK
  side is exercised whole against a local capture stub speaking
  the public ingestion surface (OTLP traces + scores REST) and
  the captured payloads are asserted byte-level; a real Langfuse
  server/host + keys (Hughes's own) is NOT_VERIFIED, exporter
  wiring owed and stated. OpenTelemetry remains sole tracing
  authority; no second tracing authority is created.

Whole official usage exercised for real on the runner:
prometheus_client Counter/Gauge/Histogram/Summary on a private
CollectorRegistry, start_http_server exposition, promtool check
config, Prometheus server scrape + PromQL instant query +
targets/rules API; langfuse Langfuse client
start_as_current_observation (span + generation with model/
usage), score_current_trace, flush/shutdown, OTLP protobuf
(gzip) + scores JSON captured and asserted. Exact PyPI pins via
packaging/ci-observability-poc-requirements.txt
(--require-hashes). Real Langfuse host, production Prometheus
scrape/alerts, real user traces: NOT_VERIFIED.
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.metadata import version
from pathlib import Path

# httpx (langfuse transport) chokes on bracketed IPv6 NO_PROXY
# entries; pin a clean loopback bypass before importing langfuse.
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PINNED = {"langfuse": "5.4.0", "prometheus-client": "0.26.0"}
PROM_IMAGE = ("prom/prometheus:v2.53.3@sha256:"
              "c62e2f333beae2fdac8c3c7a3daaa7ac81110023cbc5857b0ec541f09d997951")
PROM_PORT = 19090


def run(*args, timeout=600):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def get_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read())


def prometheus_face() -> None:
    from prometheus_client import (CollectorRegistry, Counter, Gauge,
                                   Histogram, Summary, start_http_server)

    registry = CollectorRegistry()
    requests = Counter("jarvis_obs_face_requests_total",
                       "POC requests", ["route"], registry=registry)
    depth = Gauge("jarvis_obs_face_queue_depth", "POC depth",
                  registry=registry)
    latency = Histogram("jarvis_obs_face_latency_seconds", "POC latency",
                        buckets=[0.01, 0.1, 1.0], registry=registry)
    sizes = Summary("jarvis_obs_face_size_bytes", "POC sizes",
                    registry=registry)
    requests.labels(route="/poc").inc(3)
    depth.set(7)
    latency.observe(0.05)
    sizes.observe(128)

    server, _thread = start_http_server(0, registry=registry)
    metrics_port = server.server_address[1]
    print(f"exposition on 127.0.0.1:{metrics_port}")

    with tempfile.TemporaryDirectory() as tmp:
        # Container runs as nobody; TemporaryDirectory is 0700.
        os.chmod(tmp, 0o755)
        Path(tmp, "prometheus.yml").write_text(
            "global:\n  scrape_interval: 1s\n  evaluation_interval: 1s\n"
            "rule_files:\n  - rules.yml\n"
            "scrape_configs:\n  - job_name: jarvis-obs-face\n"
            "    static_configs:\n"
            f"      - targets: ['127.0.0.1:{metrics_port}']\n")
        Path(tmp, "rules.yml").write_text(
            "groups:\n  - name: jarvis-obs-face\n    rules:\n"
            "      - record: jarvis:obs_face_requests:total\n"
            "        expr: sum(jarvis_obs_face_requests_total)\n"
            "      - alert: JarvisObsFaceQueueDeep\n"
            "        expr: jarvis_obs_face_queue_depth > 100\n"
            "        for: 1m\n")
        check = run("docker", "run", "--rm", "-v", f"{tmp}:/etc/prometheus:ro",
                    "--entrypoint", "/bin/promtool", PROM_IMAGE,
                    "check", "config", "/etc/prometheus/prometheus.yml")
        print(check.stdout, check.stderr)
        assert check.returncode == 0, "promtool check config failed"

        proc = run("docker", "run", "-d", "--rm", "--network", "host",
                   "-v", f"{tmp}:/etc/prometheus:ro", PROM_IMAGE,
                   "--config.file=/etc/prometheus/prometheus.yml",
                   f"--web.listen-address=127.0.0.1:{PROM_PORT}",
                   "--storage.tsdb.path=/tmp/prom-data",
                   "--storage.tsdb.retention.time=1h")
        assert proc.returncode == 0, proc.stderr
        cid = proc.stdout.strip()
        try:
            deadline = time.time() + 90
            value = None
            while time.time() < deadline:
                try:
                    q = urllib.parse.urlencode(
                        {"query": "sum(jarvis_obs_face_requests_total)"})
                    data = get_json(
                        f"http://127.0.0.1:{PROM_PORT}/api/v1/query?{q}")
                    result = data["data"]["result"]
                    if result:
                        value = float(result[0]["value"][1])
                        if value == 3.0:
                            break
                except Exception:
                    pass
                time.sleep(2)
            assert value == 3.0, f"scraped counter value {value!r} != 3"

            q = urllib.parse.urlencode(
                {"query": "jarvis_obs_face_queue_depth"})
            data = get_json(f"http://127.0.0.1:{PROM_PORT}/api/v1/query?{q}")
            assert float(data["data"]["result"][0]["value"][1]) == 7.0

            targets = get_json(
                f"http://127.0.0.1:{PROM_PORT}/api/v1/targets")
            active = targets["data"]["activeTargets"]
            assert active and active[0]["health"] == "up", active

            rules = get_json(f"http://127.0.0.1:{PROM_PORT}/api/v1/rules")
            names = [r["name"] for g in rules["data"]["groups"]
                     for r in g["rules"]]
            assert "jarvis:obs_face_requests:total" in names, names
            assert "JarvisObsFaceQueueDeep" in names, names
            print("prometheus scrape+PromQL+targets+rules PASS")
        finally:
            run("docker", "stop", cid, timeout=60)
            server.shutdown()


def langfuse_face() -> None:
    hits = []

    class Capture(BaseHTTPRequestHandler):
        def _handle(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            hits.append((self.command, self.path,
                         self.headers.get("Content-Type", ""), body))
            out = b'{"id":"poc","success":true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        do_GET = do_POST = do_PUT = _handle

        def log_message(self, *args):
            pass

    stub = HTTPServer(("127.0.0.1", 0), Capture)
    port = stub.server_address[1]
    threading.Thread(target=stub.serve_forever, daemon=True).start()

    from langfuse import Langfuse

    client = Langfuse(public_key="pk-lf-poc", secret_key="sk-lf-poc",
                      host=f"http://127.0.0.1:{port}", flush_at=1)
    with client.start_as_current_observation(
            as_type="span", name="jarvis-obs-face-span"):
        with client.start_as_current_observation(
                as_type="generation", name="jarvis-obs-face-generation",
                model="poc-model",
                input=[{"role": "user", "content": "ping"}]) as gen:
            gen.update(output="pong",
                       usage_details={"input": 3, "output": 2})
        trace_id = client.get_current_trace_id()
        client.score_current_trace(name="quality", value=0.9)
    client.flush()
    client.shutdown()
    stub.shutdown()

    otlp = [h for h in hits if h[1].startswith("/api/public/otel/v1/traces")]
    scores = [h for h in hits if h[1].startswith("/api/public/scores")]
    assert otlp, f"no OTLP export captured: {[h[1] for h in hits]}"
    payload = b"".join(
        gzip.decompress(h[3]) if h[3][:2] == b"\x1f\x8b" else h[3]
        for h in otlp)
    assert b"jarvis-obs-face-span" in payload
    assert b"jarvis-obs-face-generation" in payload
    assert b"poc-model" in payload
    assert scores, "no scores POST captured"
    score = json.loads(scores[0][3])[0]
    assert score["name"] == "quality" and score["value"] == 0.9, score
    assert score["traceId"] == trace_id, (score, trace_id)
    print(f"langfuse SDK OTLP x{len(otlp)} + scores PASS "
          f"(trace {trace_id}); server/ee never taken")


def main() -> int:
    for pkg, pinned in PINNED.items():
        actual = version(pkg)
        assert actual == pinned, f"{pkg} {actual} != pinned {pinned}"
        print(f"{pkg}=={actual}")
    prometheus_face()
    langfuse_face()
    print("OBSERVABILITY FACE PASS (real Langfuse host / production "
          "Prometheus wiring NOT_VERIFIED)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
