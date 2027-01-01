"""Face 11 guard: sherpa-onnx whole official voice engine + FunASR preset.

Sherpa is the shipped runtime engine (wake KWS / Silero VAD /
voiceprint extractor / offline diarization, official classes only);
FunASR stays a pinned dev preset, status only, never a second STT
authority. Pins must agree across pyproject, requirements, registry,
NOTICE and SBOM; the CI POC must stay hash-pinned in tools-verify.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="ignore")


def test_sherpa_official_classes_are_the_voice_engine():
    assert "sherpa_onnx.KeywordSpotter(" in _read("src/voice/wake.py")
    assert "sherpa_onnx.VoiceActivityDetector(" in _read("src/voice/vad.py")
    assert "sherpa_onnx.SpeakerEmbeddingExtractor(" in _read(
        "src/voice/voiceprint.py")
    assert "sherpa_onnx.OfflineSpeakerDiarization(" in _read(
        "src/voice/diarization.py")


def test_sherpa_pin_consistent_across_surfaces():
    assert '"sherpa-onnx>=2.0.4"' in _read("pyproject.toml")
    req = _read("requirements.txt")
    assert "sherpa-onnx==2.0.4" in req
    assert "sherpa-onnx-core==2.0.4" in req
    assert "sherpa-onnx 2.0.4" in _read("NOTICE.md")
    assert "sherpa-onnx-core 2.0.4" in _read("NOTICE.md")
    assert "sherpa-onnx" in _read("docs/compliance/sbom-cyclonedx.json")
    registry = _read("oss-registry.yaml")
    assert "锁 2.0.4" in registry
    poc_req = _read("packaging/ci-sherpa-poc-requirements.txt")
    assert "sherpa-onnx==2.0.4" in poc_req
    assert "--hash=sha256:" in poc_req
    workflow = _read(".github/workflows/tools-verify.yml")
    assert "scripts/sherpa_voice_poc.py" in workflow
    assert "ci-sherpa-poc-requirements.txt" in workflow


def test_sherpa_poc_uses_official_manager():
    poc = _read("scripts/sherpa_voice_poc.py")
    assert "SpeakerEmbeddingManager" in poc
    assert "manager.search(" in poc
    assert "manager.verify(" in poc


def test_funasr_preset_status_only_never_imported():
    from src.common.funasr_status import PINNED_VERSION, funasr_status

    out = funasr_status()
    assert PINNED_VERSION == "1.5.0"
    assert out["provider"] == "funasr"
    assert "funasr" not in sys.modules
    assert "funasr 1.5.0" in _read("NOTICE.md")
    assert "name: funasr" in _read("oss-registry.yaml")
