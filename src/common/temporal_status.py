"""Temporal status single exit (SBOM winner batch 20).

temporalio 1.38.0 (MIT, upstream LICENSE verbatim,
Copyright (c) 2022 Temporal Technologies Inc. All rights
reserved.) whole official set is proven in Actions POC
scripts/durable_messaging_poc.py (time-skipping
WorkflowEnvironment, Worker, activity, signal, query).
Division ruling, no second authority: DBOS stays the sole
durable checkpoint face (src/workflow/durable.py, face 8
delivered) and engine/store stay workflow authority;
Temporal needs a resident server cluster, so it is a
pinned preset only, not a direct runtime dependency, not
bundled, and src/ keeps zero temporalio imports. Switching
durable execution to Temporal needs a QG/Hughes ruling
(NOT_VERIFIED). Status only here: import probe for
presence, no workflow run, no server contact, no data
read. Zero self-built deleted honestly.
"""
from __future__ import annotations

import importlib.util
from typing import Any

__all__ = ["PINNED_VERSION", "temporal_status"]

PINNED_VERSION = "1.38.0"


def temporal_status() -> dict[str, Any]:
    installed = importlib.util.find_spec("temporalio") is not None
    return {
        "provider": "temporal",
        "package": "temporalio",
        "licence": "MIT",
        "pinned_version": PINNED_VERSION,
        "installed": installed,
        "bundled": False,
        "runs_workflow": False,
        "approval_required": True,
        "note": (
            "status only; MIT whole official package 1.38.0 "
            "pinned preset proven in Actions POC, DBOS stays "
            "sole durable checkpoint face, engine/store stay "
            "workflow authority, Temporal server cluster not "
            "installed, switch NOT_VERIFIED pending "
            "QG/Hughes ruling, zero self-built deleted"),
    }
