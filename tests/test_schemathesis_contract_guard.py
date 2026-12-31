"""Schemathesis (MIT, whitehat suitable dev/CI) guards, 2026-12-25:
dev-extra pin + oss-registry shipped=false + harness importable and
dry-runnable against the repo's own openapi.yaml. No network: the
harness only generates cases from the local contract file.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_schemathesis_dev_only_pin_registered():
    py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    reg = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert '"schemathesis==4.36.5"' in py
    assert reg.count("- name: schemathesis") == 1
    entry = reg.split("- name: schemathesis", 1)[1].split("- name:", 1)[0]
    assert "license: MIT" in entry
    assert "shipped: false" in entry
    runtime = py.split("[project.optional-dependencies]")[0]
    assert "schemathesis" not in runtime


def _load_harness():
    spec = importlib.util.spec_from_file_location(
        "openapi_contract_fuzz", ROOT / "scripts" / "openapi_contract_fuzz.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_harness_importable_without_schemathesis():
    # Import must not require the dev extra (lazy import inside dry_run).
    harness = _load_harness()
    assert callable(harness.dry_run)


def test_harness_dry_run_own_contract_no_network():
    pytest.importorskip("schemathesis")
    harness = _load_harness()
    summary = harness.dry_run(max_operations=3, scan_limit=20)
    assert summary["schema_errors"] == 0
    assert summary["operations"] == 20
    assert summary["dry_cases"] == 3
    assert all(s["path"].startswith("/") for s in summary["samples"])


def test_queue_doc_records_this_slice():
    doc = (ROOT / "docs" / "OSS-QUEUE-B-20261225.md").read_text(encoding="utf-8")
    for token in ("Schemathesis", "fast-check", "secretlint", "YARA-X",
                  "ClusterFuzzLite", "ZAP", "PyRIT", "AgentDojo",
                  "Kingfisher", "cdxgen", "OpenVEX", "capa", "LIEF",
                  "minisign", "Bugcrowd", "{@A.AC"):
        assert token in doc, token
