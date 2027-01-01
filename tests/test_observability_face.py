"""Observability face guard: licence split + whole-official pins.

SBOM winner batch 6: prometheus-client + Prometheus server are
Apache-2.0 (server only an ephemeral CI fixture, digest-pinned);
langfuse SDK is MIT while the Langfuse server ee/ enterprise code
is restricted and never taken -- not bundled, not a CI fixture.
This guard pins that adjudication and both shipped entries.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_prometheus_winner_pin_and_entry():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"prometheus-client>=0.19.0"' in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "prometheus-client==0.26.0" in req
    metrics = (ROOT / "src/observability/metrics.py").read_text()
    assert "from prometheus_client import" in metrics
    gateway = (ROOT / "src/gateway/observability.py").read_text()
    assert "/v1/metrics/prometheus" in gateway


def test_langfuse_sdk_winner_pin_single_exit_ee_absent():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"langfuse>=5.4.0"' in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "langfuse==5.4.0" in req
    exit_src = (ROOT / "src/common/langfuse_status.py").read_text()
    assert "ee" in exit_src and "NOT taken" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "langfuse_status.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from langfuse import" not in text, path
        assert "\nimport langfuse" not in text, path


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"langfuse-check"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: prometheus-client" in registry
    assert "name: langfuse" in registry
    assert "ee/" in registry  # enterprise adjudication recorded
    notice = (ROOT / "NOTICE.md").read_text()
    assert "langfuse (MIT" in notice
    assert "prometheus-client 0.26.0" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    assert "pkg:pypi/langfuse@5.4.0" in sbom
    assert "pkg:pypi/prometheus-client@0.26.0" in sbom


def test_poc_and_workflow_pinned_ee_server_absent():
    poc = (ROOT / "scripts/observability_poc.py").read_text()
    assert '"langfuse": "5.4.0"' in poc
    assert '"prometheus-client": "0.26.0"' in poc
    assert "prom/prometheus:v2.53.3@sha256:" in poc
    assert "never taken" in poc
    assert "langfuse/langfuse" not in poc  # ee server image absent
    assert ":latest" not in poc
    for op in ("start_http_server", "promtool",
               "/api/v1/query", "/api/v1/targets", "/api/v1/rules",
               "start_as_current_observation", "score_current_trace",
               "/api/public/otel/v1/traces", "/api/public/scores"):
        assert op in poc, op
    assert "NOT_VERIFIED" in poc
    wf = (ROOT / ".github/workflows"
          / "observability-verify.yml").read_text()
    assert "--require-hashes" in wf
    assert "packaging/ci-observability-poc-requirements.txt" in wf
    req = (ROOT / "packaging"
           / "ci-observability-poc-requirements.txt").read_text()
    assert "langfuse==5.4.0" in req
    assert "prometheus-client==0.26.0" in req
    assert "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf
