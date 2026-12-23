"""Dual-engine 219A: edge readiness judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.edge_readiness import assess_edge_readiness
from src.dual_engine.edge_readiness_judgement import build_request


def test_contract_shape():
    request = build_request(
        "assess_edge_readiness", "global_legacy", {"phase": "target"})
    assert request["method"] == "assess_edge_readiness"
    assert request["space_id"] == "global_legacy"


def test_ready_local():
    assert assess_edge_readiness(
        model={"license": "MIT", "size_mb": 100},
        device={"ram_mb": 1000, "disk_free_mb": 500},
    ) == {"ready": True, "egress": False,
          "hughes_approval_required": False, "reasons": []}


def test_cloud_and_unknown_target():
    assert assess_edge_readiness(
        model={}, device={}, target="cloud_edge") == {
        "ready": False, "egress": False,
        "hughes_approval_required": True,
        "reasons": ["cloud edge involves spend and data egress"]}
    with pytest.raises(ValueError, match="unknown target"):
        assess_edge_readiness(model={}, device={}, target="mars")


def test_license_and_numeric_gates():
    result = assess_edge_readiness(
        model={"license": "GPL-3.0", "size_mb": -1},
        device={"ram_mb": True, "disk_free_mb": "lots"})
    assert result["ready"] is False
    assert result["reasons"] == [
        "weight license not allowed: GPL-3.0",
        "size_mb missing or invalid",
        "ram_mb missing or invalid",
        "disk_free_mb missing or invalid",
    ]


def test_disk_and_ram_headroom():
    result = assess_edge_readiness(
        model={"license": "Apache-2.0", "size_mb": 400},
        device={"ram_mb": 500, "disk_free_mb": 300})
    assert result["reasons"] == [
        "insufficient disk for model weights",
        "insufficient RAM headroom for local inference",
    ]
    # NaN size is legacy-valid and comparisons are False.
    nan_result = assess_edge_readiness(
        model={"license": "MIT", "size_mb": float("nan")},
        device={"ram_mb": 0, "disk_free_mb": 0})
    assert nan_result["ready"] is True
