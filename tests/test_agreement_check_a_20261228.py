"""agreement-check-a: shadow space/data keys, alpha overflow,
huge codes, giant/bool ratings fail closed or judge true."""
from __future__ import annotations

import os
import shutil

import pytest


def _transport():
    from src.dual_engine.agreement_metrics import (
        default_ts_core_path, node_oneshot_transport)

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return node_oneshot_transport(default_ts_core_path())


def _ts(method, params, space="global_legacy"):
    return _transport()(
        {"method": method, "space_id": space, "params": params})


def test_shadow_space_claim_refused():
    for key in ("【space_id】", "space_id#", "@space_id",
                "tenant_id", "org_id", "workspace_id",
                "【agreement_space_id】", "agreement_space_id#"):
        out = _ts("cohens_kappa", {
            "annotations_a": [0], "annotations_b": [0],
            key: "other-space"})
        assert out["ok"] is False, key
    # Exact matching claim and unrelated keys still pass.
    out = _ts("cohens_kappa", {
        "annotations_a": [0], "annotations_b": [0],
        "space_id": "global_legacy", "note": "x"})
    assert out == {"ok": True, "result": {"value": 1}}


def test_shadow_data_key_refused():
    out = _ts("cohens_kappa", {
        "annotations_a": [0, 0], "annotations_b": [0, 0],
        "【annotations_a】": [1, 1]})
    assert out["ok"] is False
    out = _ts("majority_vote", {
        "annotations": [0, 0, 1], "annotations#": [1, 1, 1]})
    assert out["ok"] is False


def test_alpha_overflow_judges_true():
    out = _ts("krippendorffs_alpha", {
        "data": [[1e308, -1e308], [1e308, -1e308]]})
    assert out["ok"] is True
    assert out["result"]["value"] == pytest.approx(-3.0)
    out = _ts("krippendorffs_alpha", {
        "data": [[1e308, 1e308], [-1e308, -1e308]]})
    assert out["result"]["value"] == pytest.approx(1.0)


def test_huge_codes_refused_not_conflated():
    out = _ts("majority_vote", {
        "annotations": [9007199254740993, 9007199254740992]})
    assert out["ok"] is False
    out = _ts("majority_vote", {"annotations": [2, 2, 1]})
    assert out["result"] == {"code": 2, "confidence": pytest.approx(2 / 3)}


def test_adapter_giant_and_bool_ratings_fail_closed(monkeypatch):
    import src.dual_engine.agreement_metrics as contract
    from src.evaluation.human_eval import krippendorffs_alpha

    monkeypatch.setattr(
        contract, "default_client", lambda: contract.oneshot_client())
    with pytest.raises((TypeError, ValueError)):
        krippendorffs_alpha([[10 ** 400, 1], [2, 2]])
    with pytest.raises((TypeError, ValueError)):
        krippendorffs_alpha([[True, True], [False, False]])
    assert krippendorffs_alpha(
        [[5.0, 5.0], [3.0, 3.0], [1.0, 1.0]]) == pytest.approx(1.0)
