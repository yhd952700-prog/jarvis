"""RAGFlow status single exit (Hughes 2026-12-30 batch 15).

RAGFlow v1.1.0 (Apache-2.0, infiniflow/ragflow, LICENSE read
via GitHub API; about 97k stars) is the document-understanding
RAG engine. The PyPI package named ragflow is only a 0.0.1
placeholder wheel (1,490 bytes), not the engine: the real
distribution is the docker stack pinned upstream as
infiniflow/ragflow:v1.1.0 (docker/.env RAGFLOW_IMAGE at the
v1.1.0 tag), a heavy multi-service deployment, so it is a
pinned dev preset, not bundled or redistributed, and not a
second RAG authority: src/knowledge stays the sole shipped
RAG authority, RAGFlow is only the documented fallback for
deep document parsing. It only runs when Hughes approves
retrieval over his own or authorised documents. This exit
only reports status via find_spec and package metadata:
never imports ragflow, never pulls or starts docker, never
reads documents, and never echoes credentials.
"""
from __future__ import annotations

import importlib.util
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "PINNED_IMAGE", "PRESET_ARGS",
           "ragflow_status"]

PINNED_VERSION = "v1.1.0"
PINNED_IMAGE = f"infiniflow/ragflow:{PINNED_VERSION}"

PRESET_ARGS = (
    "docker",
    "pull",
    PINNED_IMAGE,
)


def _installed_version() -> Optional[str]:
    if importlib.util.find_spec("ragflow") is None:
        return None
    try:
        return metadata.version("ragflow")
    except metadata.PackageNotFoundError:
        return None


def ragflow_status() -> Dict[str, Any]:
    version = _installed_version()
    return {
        "provider": "ragflow",
        "pinned_version": PINNED_VERSION,
        "pinned_image": PINNED_IMAGE,
        "licence": "Apache-2.0",
        "installed": version is not None,
        "installed_version": version,
        "preset_args": list(PRESET_ARGS),
        "bundled": False,
        "runs_retrieval": False,
        "note": "status only; dev-time RAG engine preset "
                "pinned, not bundled, PyPI ragflow is a "
                "0.0.1 placeholder not the engine, "
                "src/knowledge stays sole shipped RAG "
                "authority, running retrieval needs Hughes "
                "approval and own/authorised documents only",
    }
