"""Prometheus HTTP 计数接线回归（Deployed Stack run 51058227339 L5）。

根因链：H 片把后台预热推迟到首屏后空闲窗（最短 120s），而
``http_requests_total`` 的 recorder 只在预热步 ``_ensure_http_metrics``
里接线。exporter 端点第一次被抓取时其实已经 import 了 metrics 模块
（家族在 exposition 里活着），但 recorder 仍是 None——预热完成前的
真实请求（包括闭环门 prime+burst 的 404）只进延迟窗、不进
Prometheus 计数，``LoopProbeHttp404Burst`` 永远不 firing。

修法口径：metrics 模块一被 import（exporter 抓取或预热，任一先到）
就把 recorder/collector 注册进轻量 holder，中间件读 holder；
预热推迟不再让计数失明到第一次抓取之后。
"""

from __future__ import annotations

import importlib.util
import os
import pathlib
import subprocess
import sys
import textwrap

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_exporter_import_wires_recorder_in_fresh_process():
    """全新进程：先抓 exporter，recorder 必须随即接线且计数可见。"""
    script = textwrap.dedent(
        """
        from src.observability.http_latency import http_prometheus_recorder
        assert http_prometheus_recorder() is None, "fresh process must start unwired"
        from src.observability.production import prometheus_response
        body, _ = prometheus_response()
        assert b"http_requests_total" in body
        recorder = http_prometheus_recorder()
        assert recorder is not None, (
            "exporter scrape imported metrics but recorder stayed unwired; "
            "requests before warmup are invisible to Prometheus alerts"
        )
        recorder("GET", {}, 404, 0.001)
        body, _ = prometheus_response()
        text = body.decode()
        hits = [ln for ln in text.splitlines()
                if ln.startswith("http_requests_total{") and 'status="404"' in ln]
        assert hits, text
        print("WIRED", hits[0])
        """
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT)
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "WIRED" in proc.stdout


def _status404_total(text: str) -> float:
    total = 0.0
    for line in text.splitlines():
        if line.startswith("http_requests_total{") and 'status="404"' in line:
            total += float(line.rsplit(" ", 1)[1])
    return total


def test_middleware_counts_404_without_warmup(monkeypatch):
    """预热步未跑（attempted=False）时，中间件经 holder 照常计数。

    与子进程用例合起来覆盖完整链：exporter import 注册 holder
    （子进程），中间件读 holder 计数（本用例），闭环门 prime+burst
    的 404 因此进得了 Prometheus。
    """
    monkeypatch.setenv("JARVIS_WARMUP_GRACE_S", "3600")
    monkeypatch.setenv("JARVIS_METRICS_TOKEN", "ci-test-scrape-token")
    from fastapi.testclient import TestClient

    from src.gateway import main as main_module
    from src.gateway.main import get_app
    import importlib

    importlib.import_module("src.observability.metrics")  # 注册 holder

    monkeypatch.setattr(main_module, "_metrics_import_attempted", False)
    headers = {"Authorization": "Bearer ci-test-scrape-token"}
    with TestClient(get_app()) as client:
        before = client.get("/v1/metrics/prometheus", headers=headers)
        assert before.status_code == 200, before.text
        base = _status404_total(before.text)
        for _ in range(11):
            resp = client.get("/v1/__obs_loop_probe_not_found__")
            assert resp.status_code == 404, resp.text
        after = client.get("/v1/metrics/prometheus", headers=headers)
        assert after.status_code == 200, after.text
        assert _status404_total(after.text) - base == 11


def _load_verify_script():
    path = ROOT / "scripts" / "verify_observability_loop.py"
    spec = importlib.util.spec_from_file_location("verify_observability_loop", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_gate_counter_series_detection_requires_real_samples():
    """闭环门 prime 前的确定性等待只认真实样本行，不认 HELP/TYPE 家族行。"""
    mod = _load_verify_script()
    family_only = (
        "# HELP http_requests_total Total HTTP requests\n"
        "# TYPE http_requests_total counter\n"
    )
    assert mod.counter_has_samples(family_only) is False
    with_sample = family_only + (
        'http_requests_total{endpoint="/v1/health",method="GET",'
        'status="200"} 3.0\n'
    )
    assert mod.counter_has_samples(with_sample) is True
    # _created 伴生序列不是计数样本，不能冒充 recorder 已接线。
    created_only = family_only + (
        'http_requests_total_created{endpoint="/v1/health",method="GET",'
        'status="200"} 1.7e+09\n'
    )
    assert mod.counter_has_samples(created_only) is False
