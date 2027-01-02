"""a2ui status single exit (SBOM batch 29).

a2ui-core 0.10.0 (a2ui-project/a2ui, Apache-2.0 verbatim
in wheel source headers Copyright 2024 Google LLC;
hash-pinned closure in
packaging/ci-agent-ui-poc-requirements.txt) is proven
whole in the batch 29 Actions POC (BasicCatalog v1.0,
MessageProcessor surface lifecycle, INTEGRITY_ERROR
fail-closed). Division: locked workbench stays sole
shipped UI authority and render_value judgement stays
sole shipped agent-UI judgement authority -- a2ui is a
queue class-2 pinned preset only, src zero a2ui import.
This probe never imports a2ui; presence via find_spec.
"""
from __future__ import annotations

import importlib.util


def a2ui_status() -> dict:
    try:
        installed = importlib.util.find_spec(
            "a2ui") is not None
    except (ImportError, ValueError):
        installed = False
    return {
        "provider": "a2ui",
        "licence": "Apache-2.0",
        "pinned_version": "0.10.0",
        "installed": installed,
        "authority": "agent-ui preset only",
        "note": "status only; locked workbench stays "
                "sole UI authority, not imported here",
    }


__all__ = ["a2ui_status"]
