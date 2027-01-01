"""OTel Collector 管道面守卫：钉版、重活 Actions、状态如实不提前 proven。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ("otel/opentelemetry-collector-contrib:0.167.0@sha256:"
         "f563e1c93442c64c14b6922c9ec92ef611b74af509987e17014e685d64f2b8d0")


def test_status_honest():
    from src.common.otel_collector_status import (
        OTEL_COLLECTOR_IMAGE, otel_collector_status)
    assert OTEL_COLLECTOR_IMAGE == IMAGE
    st = otel_collector_status()
    assert st["licence"] == "Apache-2.0"
    assert st["pinned_version"] == "0.167.0"
    assert st["runs_otel_collector"] is False
    assert st["bundled"] is False
    assert "not yet run" in st["note"]
    assert "NOT_VERIFIED" in st["note"]
    assert "zero self-built" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/"
          "otel-collector-verify.yml").read_text()
    assert IMAGE in wf
    assert ":latest" not in wf
    for path in ("NOTICE.md", "oss-registry.yaml",
                 "docs/compliance/sbom-cyclonedx.json"):
        assert path in wf
    poc = (ROOT / "scripts/otel_collector_poc.py").read_text()
    assert "/v1/traces" in poc
    assert "health_check" in poc
    assert "NOT_VERIFIED" in poc
    assert "proven" not in poc


def test_companion_surfaces():
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "otel-collector" in doc
    assert "0.167.0" in doc
    notice = (ROOT / "NOTICE.md").read_text()
    assert "OpenTelemetry Collector contrib" in notice
    assert "proven" not in notice.split(
        "OpenTelemetry Collector contrib")[1].split("\n")[0]
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "otel-collector-contrib" in registry
