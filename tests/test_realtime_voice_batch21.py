"""Batch 21 guard: pipecat + livekit-agents realtime division.

pipecat-ai 1.19.0 (BSD-2-Clause, Copyright (c) 2024-2026,
Daily) and livekit-agents 1.9.8 (Apache-2.0, Copyright
2023 LiveKit, Inc.) whole official sets proven in Actions
POC, but shipped src/voice session pipeline stays sole
realtime authority, sherpa-onnx wake/VAD/voiceprint,
faster-whisper sole shipped STT, FunASR fallback preset,
livekit-api shipped room/token SDK (pinned presets,
switch/room NOT_VERIFIED pending QG/Hughes ruling).
Entries pipecat-check / livekit-agents-check status-only.
Zero deletion honest.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _src_import_hits(pattern):
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(pattern, text, re.M):
            hits.append(str(path.relative_to(ROOT)))
    return hits


def test_pipecat_single_exit_entry_and_no_src_import():
    src = (ROOT / "src/common/pipecat_status.py").read_text(
        encoding="utf-8")
    assert 'PINNED_VERSION = "1.19.0"' in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"pipecat-check": _run_pipecat_check' in gw
    assert '"pipecat-check": (' in gw
    assert _src_import_hits(
        r"^\s*(import pipecat\b|from pipecat\b)") == []
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"pipecat' not in pyproject


def test_livekit_agents_single_exit_entry_and_no_src_import():
    src = (ROOT / "src/common/livekit_agents_status.py"
           ).read_text(encoding="utf-8")
    assert 'PINNED_VERSION = "1.9.8"' in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert ('"livekit-agents-check": '
            '_run_livekit_agents_check') in gw
    assert '"livekit-agents-check": (' in gw
    assert _src_import_hits(
        r"^\s*(import livekit\.agents\b|"
        r"from livekit\.agents\b|"
        r"from livekit import agents\b)") == []
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"livekit-agents' not in pyproject
    assert '"livekit-api==2.1.0"' in pyproject


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/realtime_voice_poc.py").read_text(
        encoding="utf-8")
    assert "pipecat_status" in poc
    assert "livekit_agents_status" in poc
    assert "PipelineWorker" in poc
    assert "WorkerRunner" in poc
    assert "TranscriptionFrame" in poc
    assert "function_tool" in poc
    assert "ChatContext" in poc
    assert "Daily" in poc
    assert "LiveKit, Inc." in poc
    req = (ROOT / "packaging/ci-realtime-voice-"
           "poc-requirements.txt").read_text(encoding="utf-8")
    assert "pipecat-ai==1.19.0" in req
    assert "livekit-agents==1.9.8" in req
    assert "--hash=sha256:" in req
    wf = (ROOT / ".github/workflows/tools-verify.yml"
          ).read_text(encoding="utf-8")
    assert "realtime_voice_poc.py" in wf
    assert "test_realtime_voice_batch21.py" in wf
    assert "ci-realtime-voice-poc-requirements.txt" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "pipecat" in class1
    assert "livekit-agents" in class1
    assert "批次21" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "2024-2026, Daily" in notice
    assert "LiveKit, Inc." in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert registry.count("batch 21") >= 2
    scheduler = (ROOT / "scripts/autonomous_scheduler.py"
                 ).read_text(encoding="utf-8")
    assert "winner batch 22" in scheduler
    assert "nats-py + kafka-python" in scheduler
