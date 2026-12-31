"""Dual-engine workflow definition core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _valid():
    return {
        "name": "流程",
        "nodes": [
            {"id": "start", "type": "start"},
            {"id": "work", "type": "agent", "config": {"instruction": "do"}},
            {"id": "end", "type": "end"},
        ],
        "edges": [
            {"from": "start", "to": "work"},
            {"from": "work", "to": "end"},
        ],
    }


def _oneshot():
    from src.dual_engine.workflow_definition import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_normalise_via_ts_core():
    from src.workflow.definition import normalise_definition

    out = normalise_definition(
        _valid(), owner_account_id="owner", created_by="creator",
        client=_oneshot(),
    )
    assert out["name"] == "流程"
    assert out["owner_account_id"] == "owner"
    assert out["nodes"][1]["config"]["timeout_seconds"] == 600
    assert out["triggers"] == [{"type": "manual"}]


def test_refusal_keeps_code_and_message():
    from src.workflow.definition import DefinitionError, normalise_definition

    bad = _valid()
    bad["nodes"].append({"id": "work", "type": "notify"})
    with pytest.raises(DefinitionError) as caught:
        normalise_definition(bad, client=_oneshot())
    assert caught.value.code == "duplicate_node_id"
    assert caught.value.status_code == 400


def test_cross_space_claim_refused():
    from src.workflow.definition import DefinitionError, normalise_definition

    claimed = _valid()
    claimed["variables"] = {"space_id": "other-space"}
    with pytest.raises(DefinitionError) as caught:
        normalise_definition(claimed, client=_oneshot())
    assert caught.value.code == "space_mismatch"


def test_core_unavailable_fails_closed_503():
    from src.dual_engine.workflow_definition import (
        WorkflowDefinitionClient,
    )
    from src.dual_engine.computer import SidecarUnavailableError
    from src.workflow.definition import DefinitionError, normalise_definition

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    with pytest.raises(DefinitionError) as caught:
        normalise_definition(
            _valid(), client=WorkflowDefinitionClient(dead))
    assert caught.value.code == "workflow_definition_unavailable"
    assert caught.value.status_code == 503


def test_python_judgement_deleted():
    text = (ROOT / "src/workflow/definition.py").read_text(encoding="utf-8")
    for gone in ("_validate_graph", "_normalise_config", "_normalise_trigger",
                 "Kahn", "indegree"):
        assert gone not in text
    assert "workflow-definition.ts" in text
