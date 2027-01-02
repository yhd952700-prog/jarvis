"""ag-ui status single exit (SBOM batch 29).

ag-ui-protocol 1.0.1 (ag-ui-protocol/ag-ui, MIT verbatim
wheel LICENSE Copyright (c) 2025 Tawkit Inc. / Markus
Ecker; hash-pinned closure in
packaging/ci-agent-ui-poc-requirements.txt) is proven
whole in the batch 29 Actions POC (typed run/text/tool/
state events, official EventEncoder SSE, ValidationError
fail-closed). Division: event_value judgement stays sole
shipped event judgement authority and locked workbench
stays sole shipped UI authority -- ag-ui is a queue
class-2 pinned preset only, src zero ag_ui import. This
probe never imports ag_ui; presence via find_spec.
"""
from __future__ import annotations

import importlib.util


def ag_ui_status() -> dict:
    try:
        installed = importlib.util.find_spec(
            "ag_ui") is not None
    except (ImportError, ValueError):
        installed = False
    return {
        "provider": "ag-ui",
        "licence": "MIT",
        "pinned_version": "1.0.1",
        "installed": installed,
        "authority": "agent-ui preset only",
        "note": "status only; event_value stays sole "
                "event judgement authority, not "
                "imported here",
    }


__all__ = ["ag_ui_status"]
