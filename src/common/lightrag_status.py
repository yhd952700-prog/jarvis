"""LightRAG status single exit (Hughes 2026-12-30 batch 13).

lightrag-hku 1.5.8 (MIT, Copyright (c) 2025 LightRAG Team,
LICENSE read from the official PyPI wheel; wheel 5,743,825
bytes, 105 declared dependencies) is the graph-RAG toolkit. It
is a pinned dev preset, not bundled or redistributed, and not a
second RAG authority: src/knowledge/authority.py stays the sole
shipped knowledge/RAG authority register, LightRAG is only the
documented fallback. Its 105-dependency tree conflicts with the
locked set, so it is never installed into the shipped
environment; it only runs when Hughes approves retrieval over
his own/authorised documents. No posthog/analytics sending
code was found in the shipped wheel's Python sources (only
OpenTelemetry context comments and a deprecated chroma impl
with anonymized_telemetry=False). This exit only reports
status via find_spec and package metadata: it never imports
lightrag (importing it would load the graph/vector stack),
never runs retrieval, never reads documents, and never echoes
credentials.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "lightrag_status"]

PINNED_VERSION = "1.5.8"

PRESET_ARGS = (
    "pip",
    "install",
    f"lightrag-hku=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    return installed_version_or_none("lightrag-hku", "lightrag")


def lightrag_status() -> Dict[str, Any]:
    return preset_status('lightrag', PINNED_VERSION, 'MIT',
                         _installed_version(), PRESET_ARGS,
                         'runs_rag', 'status only; dev-time graph-RAG preset pinned, not bundled, src/knowledge stays sole shipped RAG authority, running retrieval needs Hughes approval and own/authorised documents only')
