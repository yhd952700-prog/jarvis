"""Batch 33 guard: excalidraw + geopy division.

@excalidraw/excalidraw 0.18.1 (MIT verbatim upstream
v0.18.1 LICENSE Copyright (c) 2020 Excalidraw;
Excalidraw+ hosted collaboration never taken) proven
whole in Actions POC (convert elements,
serialize/restore round-trip, scene version, bounds,
exportToSvg) as preset only -- locked workbench sole
UI authority, render_value sole design-component
judgement. geopy 2.5.0 (MIT verbatim wheel LICENSE
Copyright (c) 2006-2018 geopy authors) proven whole
offline (Point, geodesic + great_circle cross-checked
vs shipped geo_distance, units, Location, Nominatim
no network, RateLimiter, bad coordinate fail-closed)
as preset only, geo_distance sole geodesic authority.
Entries excalidraw-check / geopy-check status-only.
Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_excalidraw_single_exit_entry_and_preset():
    src = _read("src/common/excalidraw_status.py")
    assert "'0.18.1'" in src
    assert "2020" in src and "Excalidraw" in src
    assert "sole UI authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"excalidraw-check": _run_excalidraw_check' in gw
    assert '"excalidraw-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "excalidraw_geopy_poc" in wf
    assert "name: excalidraw" in _read("oss-registry.yaml")
    poc = _read("scripts/excalidraw_geopy_poc.py")
    assert "@excalidraw/excalidraw@0.18.1" in poc
    assert "6i5Gt7IDTOH" in poc


def test_geopy_single_exit_entry_and_preset():
    src = _read("src/common/geopy_status.py")
    assert "'2.5.0'" in src
    assert "geopy authors" in src
    assert "sole geodesic authority" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"geopy-check": _run_geopy_check' in gw
    assert '"geopy-check": (' in gw
    assert "name: geopy" in _read("oss-registry.yaml")
    req = _read(
        "packaging/ci-whiteboard-geo-poc-requirements.txt")
    assert "geopy==2.5.0" in req
    assert "8ad8cc226b505ca4d272ae9a2eeba08b" in req


def test_status_probes_never_run_packages():
    for rel in ("src/common/excalidraw_status.py",
                "src/common/geopy_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import excalidraw" not in src
        assert "import geopy" not in src


def test_batch34_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 34" in sched
    assert "google/skills + home-assistant" in sched
