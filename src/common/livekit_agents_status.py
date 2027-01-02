"""LiveKit Agents status single exit (SBOM winner batch 21).

livekit-agents 1.9.8 (Apache-2.0, wheel License-Expression
and source headers Copyright 2023 LiveKit, Inc.) whole
official set is proven in Actions POC
scripts/realtime_voice_poc.py (Agent, ChatContext,
function_tool, basic sentence tokenizer). Division ruling,
no second authority: livekit-api 2.1.0 stays the shipped
room/token server SDK (voice extra, entry livekit-check),
the shipped voice pipeline stays sole realtime authority
(src/voice/session.py), sherpa-onnx stays wake/VAD/
voiceprint engine, faster-whisper stays sole shipped STT
and FunASR stays documented fallback preset. The agents
framework is a pinned preset only, not a direct runtime
dependency (87-package POC closure; conflicts with the
lock, e.g. openai>=3.19 vs locked 2.54.0, json-repair
==0.63.5 vs locked 0.64.10), not bundled, and src/ keeps
zero livekit.agents imports. Running a room agent needs
Hughes LiveKit keys plus approval and real-room acceptance
(NOT_VERIFIED). Status only here: import probe for
presence, no agent run, no server contact, no secret read
or echoed. Zero self-built deleted honestly.
"""
from __future__ import annotations

import importlib.util
from typing import Any

__all__ = ["PINNED_VERSION", "livekit_agents_status"]

PINNED_VERSION = "1.9.8"


def livekit_agents_status() -> dict[str, Any]:
    try:
        installed = (
            importlib.util.find_spec("livekit.agents")
            is not None)
    except Exception:
        installed = False
    return {
        "provider": "livekit-agents",
        "package": "livekit-agents",
        "licence": "Apache-2.0",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "bundled": False,
        "runs_agent": False,
        "approval_required": True,
        "note": (
            "status only; Apache-2.0 whole official package "
            "1.9.8 pinned preset proven in Actions POC, "
            "livekit-api stays shipped room/token SDK, "
            "shipped src/voice session pipeline stays sole "
            "realtime authority, sherpa-onnx and FunASR "
            "division unchanged, room agent NOT_VERIFIED "
            "pending Hughes keys and approval, zero "
            "self-built deleted"),
    }
