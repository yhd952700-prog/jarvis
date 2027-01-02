"""Batch 24 guard: deno + ortools runtime/solver division.

deno 2.9.10 (MIT, Copyright 2018-2026 the Deno authors)
proven whole in Actions POC but Node 24.24.0 (.nvmrc pin)
stays the sole JS/TS runtime authority -- deno pinned
preset, queue class 3, no second runtime authority.
ortools 9.15.6755 (Apache-2.0) proven whole (CP-SAT +
GLOP) as pinned preset, not a runtime dependency, src
zero ortools import, no solver authority. Entries
deno-check / ortools-check status-only. Zero deletion
honest, face not repaid.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_deno_single_exit_entry_and_node_authority():
    src = _read("src/common/deno_status.py")
    assert "'deno', 'MIT', '2.9.10'" in src
    assert "subprocess" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"deno-check": _run_deno_check' in gw
    assert '"deno-check": (' in gw
    assert _read(".nvmrc").strip() == "24.24.0"
    pkg = json.loads(_read("frontend/package.json"))
    deps = {**pkg.get("dependencies", {}),
            **pkg.get("devDependencies", {})}
    assert "deno" not in deps


def test_ortools_single_exit_entry_and_not_shipped():
    src = _read("src/common/ortools_status.py")
    assert '"pinned_version": "9.15.6755"' in src
    assert "import ortools" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"ortools-check": _run_ortools_check' in gw
    assert '"ortools-check": (' in gw
    assert "ortools" not in _read("pyproject.toml")


def test_workflow_and_poc_pins():
    wf = _read(".github/workflows/tools-verify.yml")
    assert "deno + ortools whole-official POC (batch 24)" in wf
    assert "scripts/deno_ortools_poc.py" in wf
    assert "8ce63c0f2940d01c56d01c24669876398f2308ace98791" in wf
    poc = _read("scripts/deno_ortools_poc.py")
    assert "DENO_ORTOOLS_POC" in poc
    assert "cp_model.OPTIMAL" in poc
    req = _read("packaging/ci-runtime-solver-poc-requirements.txt")
    assert "ortools==9.15.6755" in req
    assert "--hash=sha256:" in req


def test_batch24_companion_records_and_batch25_seed():
    assert _read("NOTICE.md").count("batch 24 division") == 2
    registry = _read("oss-registry.yaml")
    assert registry.count("SBOM winner batch 24 division") == 2
    assert "运行时/求解器面分工" in _read(
        "docs/OSS-FACE-REPLACEMENT-20261231.md")
    assert "deno 留3类/or-tools 留2类分工" in _read(
        "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md")
    sbom_gen = _read("scripts/generate_sbom.py")
    assert '("deno", "2.9.10", "MIT"' in sbom_gen
    assert '("ortools", "9.15.6755", "Apache-2.0"' in sbom_gen
    sbom = json.loads(_read("docs/compliance/sbom-cyclonedx.json"))
    by_name = {c["name"]: c for c in sbom["components"]}
    assert by_name["deno"]["version"] == "2.9.10"
    assert by_name["deno"]["scope"] == "excluded"
    assert by_name["ortools"]["version"] == "9.15.6755"
    assert by_name["ortools"]["scope"] == "excluded"
    seed = _read("scripts/autonomous_scheduler.py")
    # QG batch24 review corrected the batch25 seed: crawl4ai
    # face7 loser deleted, graphify batch11 shipped.
    assert "batch 25: eval/stt-fallback faces" in seed
    assert "opik + whisper-cpp whole official set" in seed
