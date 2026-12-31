"""Dual-engine radar assessment core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.radar_assessment import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route radar adapter calls to the one-shot TS core."""
    import src.dual_engine.radar_assessment as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_series_opportunity_and_risk(ts_core):
    from src.ai import opportunity_radar as radar

    found = radar.assess_series({
        "id": "s1", "space_id": "space-a", "kind": "price",
        "label": "铜价", "favorable": "down",
        "values": [100, 98, 95, 90, 84, 76, 66],
    })
    assert found["verdict"] == "opportunity"
    assert found["requires_approval"] is True
    assert found["space_id"] == "space-a"

    found = radar.assess_series({
        "id": "s2", "space_id": "space-a", "kind": "inventory",
        "label": "库存", "favorable": "up",
        "values": [100, 98, 95, 90, 84, 76, 66],
    })
    assert found["verdict"] == "risk"
    assert "库存走低" in found["plan"]


def test_series_short_is_none(ts_core):
    from src.ai import opportunity_radar as radar

    assert radar.assess_series({
        "id": "s", "space_id": "space-a", "kind": "price",
        "label": "x", "favorable": "down", "values": [1, 2],
    }) is None


def test_schedule_overlap_pairs(ts_core):
    from src.ai import opportunity_radar as radar

    findings = radar.assess_schedule({
        "id": "s", "space_id": "space-a", "kind": "schedule",
        "label": "日程",
        "intervals": [
            {"label": "甲", "_start_ts": 0, "_end_ts": 5},
            {"label": "乙", "_start_ts": 5, "_end_ts": 9},
            {"label": "丙", "_start_ts": 4, "_end_ts": 6},
        ],
    })
    assert [(f["detail"]["left"], f["detail"]["right"])
            for f in findings] == [("甲", "丙"), ("丙", "乙")]
    assert all(f["verdict"] == "risk" for f in findings)


def test_file_and_goal_verdicts(ts_core, tmp_path):
    from src.ai import opportunity_radar as radar

    target = tmp_path / "note.txt"
    target.write_text("v1", encoding="utf-8")
    signal = {
        "id": "f", "space_id": "space-a", "kind": "file",
        "label": "报价单", "file_path": str(target),
        "fingerprint": "old-hash",
    }
    found = radar.assess_file(signal, hasher=lambda p, space_id=None: "new")
    assert found["verdict"] == "watch"
    assert found["requires_approval"] is True
    gone = radar.assess_file(
        {**signal, "file_path": str(tmp_path / "gone.txt")})
    assert gone["verdict"] == "risk"

    findings = radar.goal_findings([
        {"goal_id": "g1", "space_id": "space-a", "verdict": "overdue"},
        {"goal_id": "g2", "space_id": "space-a", "verdict": "on_track"},
        {"goal_id": "g3", "verdict": "stalled"},
    ])
    assert [f["signal_id"] for f in findings] == ["goal:g1", "goal:g3"]
    assert findings[1]["space_id"] == "global_legacy"


def test_identities_never_cross_ipc(monkeypatch):
    import src.dual_engine.radar_assessment as contract
    from src.ai import opportunity_radar as radar

    seen = []

    class _Client:
        def call(self, method, space_id, params=None):
            seen.append((method, space_id, dict(params or {})))
            if method == "schedule":
                return {"pairs": [[0, 1]]}
            return {"converted": [{"index": 0, "verdict_code": 0}]}

    monkeypatch.setattr(contract, "default_client", lambda: _Client())
    radar.assess_schedule({
        "id": "sig-secret", "space_id": "space-a", "kind": "schedule",
        "label": "机密日程",
        "intervals": [
            {"label": "机密甲", "_start_ts": 0, "_end_ts": 5},
            {"label": "机密乙", "_start_ts": 1, "_end_ts": 2},
        ],
    })
    radar.goal_findings([
        {"goal_id": "goal-secret", "space_id": "space-a",
         "verdict": "overdue"}])
    blob = repr(seen)
    for secret in ("sig-secret", "机密", "goal-secret"):
        assert secret not in blob


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.radar_assessment as contract
    from src.ai import opportunity_radar as radar

    class _Down:
        def call(self, method, space_id, params=None):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        radar.assess_schedule({
            "id": "s", "space_id": "space-a", "kind": "schedule",
            "label": "日程", "intervals": []})
    with pytest.raises(RuntimeError):
        radar.goal_findings([{"goal_id": "g", "verdict": "overdue"}])


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.radar_assessment import (
        RadarAssessmentRefusalError,
    )

    with pytest.raises(RadarAssessmentRefusalError) as excinfo:
        ts_core.call("series", "space-a", {
            "sample_count": 5, "kind_code": 0, "favourable_code": 0,
            "trend_code": 0, "confidence": 0.9, "latest_outlier": False,
            "space_id": "space-b",
        })
    assert "space_mismatch" in str(
        getattr(excinfo.value, "reason", "")) or "does not match" in str(
        excinfo.value)
