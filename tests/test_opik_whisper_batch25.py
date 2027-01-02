"""Batch 25 guard: opik + whisper-cpp eval/STT division.

opik 2.5.16 (Apache-2.0, Copyright (c) Comet ML, Inc)
proven whole in Actions POC as the shipped sole local
heuristic metrics authority (track=False, telemetry
hard-off, no server, OTel sole tracing authority).
whisper.cpp (MIT, Copyright (c) 2023-2026 The ggml
authors) via pywhispercpp 1.5.3 (MIT, Copyright (c) 2023
Abdeladim Sadiki) proven whole (pinned ggml-tiny.en +
official jfk.wav) as STT fallback only -- faster-whisper
stays sole shipped STT, no second authority. Entries
opik-check / whisper-cpp-check status-only. Zero deletion
honest, face not repaid.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_opik_single_exit_entry_and_authority():
    src = _read("src/common/opik_status.py")
    assert '"pinned_version": "2.5.16"' in src
    assert "import opik" not in src
    assert "find_spec" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"opik-check": _run_opik_check' in gw
    assert '"opik-check": (' in gw
    llm_eval = _read("src/evaluation/llm_eval.py")
    assert "唯一权威" in llm_eval
    assert 'os.environ["OPIK_TRACK_DISABLE"] = "true"' in llm_eval
    assert '"opik>=2.5.13,<3.0.0"' in _read("pyproject.toml")


def test_whisper_single_exit_entry_and_fallback():
    src = _read("src/common/whisper_cpp_status.py")
    assert "2023-2026 The ggml authors" in src
    assert "import pywhispercpp" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"whisper-cpp-check": _run_whisper_cpp_check' in gw
    stt = _read("src/voice/stt.py")
    assert "faster-whisper 首选，whisper.cpp 作后路" in stt
    assert '"pywhispercpp==1.5.3"' in _read("pyproject.toml")
    assert '"faster-whisper>=1.2.1,<2.0"' in _read("pyproject.toml")


def test_workflow_and_poc_pins():
    wf = _read(".github/workflows/tools-verify.yml")
    assert "opik + whisper-cpp whole-official POC (batch 25)" in wf
    assert "scripts/opik_whisper_poc.py" in wf
    assert "921e4cf8686fdd993dcd081a5da5b6c365bfde1162" in wf
    assert "59dfb9a4acb36fe2a2affc14bacbee2920ff435cb" in wf
    poc = _read("scripts/opik_whisper_poc.py")
    assert "OPIK_WHISPER_POC" in poc
    assert "LevenshteinRatio" in poc
    assert "from pywhispercpp.model import Model" in poc
    req = _read("packaging/ci-eval-stt-poc-requirements.txt")
    assert "opik==2.5.16" in req
    assert "pywhispercpp==1.5.3" in req
    assert "--hash=sha256:" in req


def test_batch25_companion_records_and_batch26_seed():
    assert _read("NOTICE.md").count("batch 25 division") == 2
    registry = _read("oss-registry.yaml")
    assert registry.count("SBOM winner batch 25 division") == 2
    assert "评估/STT后路面分工" in _read(
        "docs/OSS-FACE-REPLACEMENT-20261231.md")
    assert "opik/whisper-cpp 留1类分工" in _read(
        "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md")
    sbom_gen = _read("scripts/generate_sbom.py")
    assert '("pywhispercpp", "1.5.3", "MIT"' in sbom_gen
    sbom = json.loads(_read("docs/compliance/sbom-cyclonedx.json"))
    by_name = {}
    for comp in sbom["components"]:
        assert comp["name"] not in by_name, comp["name"]
        by_name[comp["name"]] = comp
    # opik already a required component: registered once, no dup.
    assert by_name["opik"]["version"] == "2.5.16"
    assert by_name["opik"].get("scope") is None
    assert by_name["pywhispercpp"]["version"] == "1.5.3"
    assert by_name["pywhispercpp"]["scope"] == "optional"
    seed = _read("scripts/autonomous_scheduler.py")
    assert "batch 25: eval/stt-fallback faces" in seed
    assert "opik + whisper-cpp whole official set" in seed
    assert "batch 26: desktop/mesh faces" in seed
    assert "tauri + netbird whole official set" in seed
    assert "batch 25: crawl/code-graph faces" not in seed
