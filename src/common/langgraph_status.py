"""LangGraph status single exit (SBOM winner batch 19).

langgraph 1.3.6 (MIT, wheel licenses/LICENSE verbatim,
Copyright (c) 2024 LangChain, Inc.) whole official set is
proven in Actions POC scripts/agent_graph_tracing_poc.py
(StateGraph conditional edges, InMemorySaver checkpoint,
interrupt/resume, state history). Division ruling, no
second authority: the B-15 shadow loop stays deleted and
src/ keeps zero langgraph imports; Jarvis agent loop stays
the runtime authority, langgraph is a pinned preset only,
not a direct runtime dependency and never enabled by
default. Switching the agent loop to langgraph needs a
QG/Hughes ruling (NOT_VERIFIED). Status only here: import
probe for presence, no graph run, no model call, no data
read. Zero self-built deleted honestly.
"""
from __future__ import annotations

import importlib.util
from typing import Any

__all__ = ["PINNED_VERSION", "langgraph_status"]

PINNED_VERSION = "1.3.6"


def langgraph_status() -> dict[str, Any]:
    installed = importlib.util.find_spec("langgraph") is not None
    return {
        "provider": "langgraph",
        "licence": "MIT",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "bundled": False,
        "runs_graph": False,
        "approval_required": True,
        "note": (
            "status only; MIT whole official package 1.3.6 "
            "pinned preset proven in Actions POC, B-15 shadow "
            "stays deleted, Jarvis agent loop stays runtime "
            "authority, switch NOT_VERIFIED pending QG/Hughes "
            "ruling, zero self-built deleted"),
    }
