"""Pipecat status single exit (SBOM winner batch 21).

pipecat-ai 1.19.0 (BSD-2-Clause, wheel LICENSE verbatim,
Copyright (c) 2024-2026, Daily) whole official set is proven
in Actions POC scripts/realtime_voice_poc.py (Pipeline,
PipelineWorker, WorkerRunner, FrameProcessor, transcription
frames). Division ruling, no second authority: the shipped
voice pipeline stays sole realtime authority
(src/voice/session.py state machine with full-duplex
interruption, turns.py, vad.py sherpa Silero, stt.py
faster-whisper, providers.py TTS, wake.py sherpa KWS);
sherpa-onnx stays wake/VAD/voiceprint engine and FunASR
stays documented STT fallback preset. Pipecat is a pinned
preset only, not a direct runtime dependency (its closure
conflicts with the lock, e.g. openai>=3.19 vs locked
2.54.0), not bundled, and src/ keeps zero pipecat imports.
Switching the session pipeline to Pipecat needs a
WebRTC/telephony product demand plus QG/Hughes ruling and
real microphone/speaker acceptance (NOT_VERIFIED). Status
only here: import probe for presence, no pipeline run, no
transport, no audio read. Zero self-built deleted honestly.
"""
from __future__ import annotations

import importlib.util
from typing import Any

__all__ = ["PINNED_VERSION", "pipecat_status"]

PINNED_VERSION = "1.19.0"


def pipecat_status() -> dict[str, Any]:
    installed = importlib.util.find_spec("pipecat") is not None
    return {
        "provider": "pipecat",
        "package": "pipecat-ai",
        "licence": "BSD-2-Clause",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "bundled": False,
        "runs_pipeline": False,
        "approval_required": True,
        "note": (
            "status only; BSD-2-Clause whole official package "
            "1.19.0 pinned preset proven in Actions POC, "
            "shipped src/voice session pipeline stays sole "
            "realtime authority, sherpa-onnx wake/VAD and "
            "faster-whisper STT unchanged, FunASR fallback "
            "preset unchanged, switch NOT_VERIFIED pending "
            "QG/Hughes ruling, zero self-built deleted"),
    }
