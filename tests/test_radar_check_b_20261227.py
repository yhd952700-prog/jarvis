"""radar-check-b 2026-12-27 guards: dual contract + scan residual shapes."""
from __future__ import annotations

import asyncio
import json

import pytest

from src.ai import opportunity_radar as radar
from src.dual_engine import radar_assessment as ra
from src.dual_engine import radar_ingest as ri

SECRET = {"api_key": "SECRET123"}
MODULES = [(ri, "RadarIngest"), (ra, "RadarAssessment")]


def test_envelope_container_reads_global():
    for mod, _ in MODULES:
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 5000) == "global_legacy"
        assert mod.envelope_space_id(" sp1 ") == "sp1"


def test_build_request_judged():
    for mod, _ in MODULES:
        method = sorted(mod.METHODS)[0]
        with pytest.raises(Exception) as exc:
            mod.build_request(SECRET, "sp", {})
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(Exception):
            mod.build_request(method, "sp", "ab")
        req = mod.build_request(method, "sp", dict(SECRET, ok=1))
        assert "api_key" not in req["params"] and req["params"]["ok"] == 1


def test_unwrap_judged():
    for mod, _ in MODULES:
        with pytest.raises(Exception) as exc:
            mod.unwrap_response("garbage")
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(Exception) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET}})
        assert "SECRET123" not in str(exc.value)


def test_transport_and_sidecar_judged():
    for mod, _ in MODULES:
        method = sorted(mod.METHODS)[0]
        client_cls = (ri.RadarIngestClient if mod is ri
                      else ra.RadarAssessmentClient)

        def boom(req):
            raise RuntimeError("down SECRET123")

        with pytest.raises(Exception) as exc:
            client_cls(boom).call(method, "sp", {})
        assert "SECRET123" not in str(exc.value)
        with pytest.raises(Exception):
            client_cls(None).call(method, "sp", {})

        seen = {}

        class Fake:
            def call(self, *args, **kwargs):
                seen["args"], seen["kwargs"] = args, kwargs
                return "garbage"

        transport = mod.sidecar_transport(Fake())
        with pytest.raises(Exception):
            transport({"space_id": SECRET, "method": SECRET,
                       "params": dict(SECRET)})
        assert "SECRET123" not in repr(seen)


def test_save_signals_shape_rejected(tmp_path):
    store = tmp_path / "radar.json"
    with pytest.raises(radar.RadarError):
        radar._save({"signals": "abc", "findings": []}, store)
    assert not store.exists()


def test_scan_goal_failure_does_not_lose_scan(tmp_path, monkeypatch):
    store = tmp_path / "radar.json"
    store.write_text(json.dumps(
        {"signals": [], "findings": [], "last_scan_at": None}))

    def boom(report):
        raise RuntimeError("goal down SECRET123")

    monkeypatch.setattr(radar, "goal_findings", boom)
    result = asyncio.run(radar.scan_once(path=store))
    assert result["errors"] == 1
    assert "SECRET123" not in repr(result["findings"])
    assert json.loads(store.read_text())["last_scan_at"] is not None


def test_schedule_pairs_deduped_capped(monkeypatch):
    monkeypatch.setattr(
        radar, "_assess", lambda m, s, p: {"pairs": [[0, 1]] * 5000})
    signal = {"id": "a", "space_id": "sp", "kind": "schedule",
              "label": "x", "intervals": [
                  {"label": "a", "_start_ts": 1, "_end_ts": 2},
                  {"label": "b", "_start_ts": 1, "_end_ts": 2}]}
    assert len(radar.assess_schedule(signal)) == 1
