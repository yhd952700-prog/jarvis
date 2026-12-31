"""Offline shape judgement sole authority (offline-check 20261226).

Connectivity/local-model config shapes were judged by fallback-check;
the remaining offline surfaces read shapes raw: a probe
``online="false"`` bool-read as ONLINE (false-online), garbage probe
shapes crashed the status face, container detail/checked_at rode
into JSON, the generate request accepted blank prompts, unknown or
giant backends, bool max_tokens and unknown fields, and llama_cpp
container output repr-rode as the answer text.  This module only
judges shapes, fail-closed: only true True is online/available.
"""
from __future__ import annotations
import math
from typing import Any, Dict, List, Optional
from .validator_value import required_text_or_none

BACKENDS = ("llama_cpp", "ollama", "stub")
MAX_DETAIL = 512
MAX_STAMP = 128


def _text(value: Any, cap: int = MAX_DETAIL) -> Optional[str]:
    return required_text_or_none(value, cap)


def clean_probe(probe: Any) -> Dict[str, Any]:
    if not isinstance(probe, dict):
        return {
            "online": False,
            "method": "unknown",
            "detail": "probe result unavailable",
            "latency_ms": None,
            "checked_at": None,
        }
    latency = probe.get("latency_ms")
    if isinstance(latency, bool) or not isinstance(latency, (int, float)) \
            or not math.isfinite(latency) or latency < 0:
        latency = None
    return {
        "online": probe.get("online") is True,
        "method": _text(probe.get("method"), 64) or "unknown",
        "detail": _text(probe.get("detail")) or "unreachable",
        "latency_ms": latency,
        "checked_at": _text(probe.get("checked_at"), MAX_STAMP),
    }


def clean_backends(rows: Any) -> List[Dict[str, Any]]:
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _text(row.get("backend"), 64)
        if name is None:
            continue
        out.append(
            {
                "backend": name,
                "tier": _text(row.get("tier"), 64),
                "available": row.get("available") is True,
                "model": _text(row.get("model"), MAX_DETAIL),
                "detail": _text(row.get("detail")) or "",
            }
        )
    return out


def prompt_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if text and len(text) <= 4000 else None


def backend_or_none(value: Any) -> Optional[str]:
    return value if type(value) is str and value in BACKENDS else None


def model_text(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def error_code(value: Any) -> str:
    return _text(value, 64) or "no_local_model"


def error_message(value: Any) -> str:
    return _text(value, MAX_DETAIL) or "local model unavailable"
