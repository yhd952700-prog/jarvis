"""Batch 22 guard: ollama + llama.cpp local inference division.

ollama v0.40.26 (MIT, Copyright (c) Ollama) and llama.cpp
b13895 (MIT, Copyright (c) 2023-2026 The ggml authors) whole
official binaries proven in Actions POC (ollama serve/pull/
generate with tiny smollm:135m, llama-server completing from
the same sha256-pinned GGUF blob; weights CI-only, never
bundled), but the shipped Jarvis provider layer stays sole
model authority, llama-cpp-python stays optional local-model
extra, entries ollama-check / llama-cpp-check status-only.
Zero deletion honest, face not repaid.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def _src_import_hits(pattern):
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(pattern, text, re.M):
            hits.append(str(path.relative_to(ROOT)))
    return hits


def test_ollama_single_exit_entry_and_no_src_import():
    src = _read("src/common/ollama_status.py")
    assert "pinned_version='0.40.26'" in src
    assert "subprocess" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"ollama-check": _run_ollama_check' in gw
    assert '"ollama-check": (' in gw
    assert _src_import_hits(
        r"^\s*(import ollama\b|from ollama\b)") == []
    assert '"ollama' not in _read("pyproject.toml")


def test_llama_cpp_single_exit_entry_and_extra_only():
    src = _read("src/common/llama_cpp_status.py")
    assert "pinned_version='b13895'" in src
    assert "subprocess" not in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"llama-cpp-check": _run_llama_cpp_check' in gw
    assert '"llama-cpp-check": (' in gw
    # llama_cpp import stays the guarded local-model fallback.
    assert _src_import_hits(
        r"^\s*(import llama_cpp\b|from llama_cpp\b)") == [
        "src/ai/local_model.py"]
    assert '"llama-cpp-python>=0.3"' in _read("pyproject.toml")


def test_workflow_pins_official_binaries_and_blob():
    wf = _read(".github/workflows/tools-verify.yml")
    assert "ollama + llama.cpp whole-official POC (batch 22)" in wf
    assert "ollama/releases/download/v0.40.26/" in wf
    assert ("af4d3fd9162092b20626fcf1c28903d45fffe4b32a58a103431"
            "21467122a802d") in wf
    assert "llama.cpp/releases/download/b13895/" in wf
    assert ("81ceae9d635a396eb11a4e4d57249a70f5a59861aa32b8f43"
            "ff191abae753ae3") in wf
    assert "scripts/local_inference_poc.py" in wf
    poc = _read("scripts/local_inference_poc.py")
    assert 'MODEL = "smollm:135m"' in poc
    assert ("eb2c714d40d4b35ba4b8ee98475a06d51d8080a17d2d2a75"
            "a23665985c739b94") in poc
    assert "LOCAL_INFERENCE_POC" in poc


def test_batch22_companion_records_and_batch23_seed():
    assert "batch 22" in _read("NOTICE.md")
    registry = _read("oss-registry.yaml")
    assert "SBOM winner batch 22 division" in registry
    assert "本地推理面分工" in _read(
        "docs/OSS-FACE-REPLACEMENT-20261231.md")
    assert "ollama/llama.cpp 留1类分工" in _read(
        "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md")
    sbom_gen = _read("scripts/generate_sbom.py")
    assert '("ollama", "0.40.26", "MIT"' in sbom_gen
    assert '("llama.cpp", "b13895", "MIT"' in sbom_gen
    seed = _read("scripts/autonomous_scheduler.py")
    assert "batch 23: 3d frontend faces" in seed
    assert "threejs + r3f whole official set" in seed
