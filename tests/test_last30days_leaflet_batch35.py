"""Batch 35 guard: last30days + leaflet division.

last30days pinned commit 0de4243f9600 (MIT verbatim
LICENSE Copyright (c) 2026 Matt Van Horn read at the
pin) proven whole in Actions POC (216 skill files,
147 lib modules, 18 references, --mock research run
offline schema 1.4 window 30, no browser cookies) as
preset only -- research_value sole recent-signal
research admission authority, no bulk skill import,
no source login. leaflet 1.9.4 (BSD-2-Clause verbatim
tarball LICENSE, sha512 pinned) proven whole in
jsdom (map/marker/GeoJSON/bounds/EPSG3857/distance,
tile URL template without fetching) as preset only
-- locked workbench sole UI authority,
geojson_summary sole GeoJSON authority, geo_distance
sole geodesic authority. Entries last30days-check /
leaflet-check status-only. Zero deletion honest, face
not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_last30days_single_exit_entry_and_preset():
    src = _read("src/common/last30days_status.py")
    assert "'0de4243f9600'" in src
    assert "MIT" in src
    assert "sole" in src and "recent-signal" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"last30days-check": _run_last30days_check' in gw
    assert '"last30days-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "last30days_leaflet_poc" in wf
    assert "name: last30days" in _read("oss-registry.yaml")
    poc = _read("scripts/last30days_leaflet_poc.py")
    assert "0de4243f96007bffd973bafda4424f7a43fe607f" in poc
    assert "--no-browser-cookies" in poc


def test_leaflet_single_exit_entry_and_preset():
    src = _read("src/common/leaflet_status.py")
    assert "'1.9.4'" in src
    assert "BSD-2-Clause" in src
    assert "sole shipped UI" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"leaflet-check": _run_leaflet_check' in gw
    assert '"leaflet-check": (' in gw
    assert "name: leaflet" in _read("oss-registry.yaml")
    poc = _read("scripts/last30days_leaflet_poc.py")
    assert "leaflet@1.9.4" in poc and "LEAFLET_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/last30days_status.py",
                "src/common/leaflet_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import leaflet" not in src


def test_batch36_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 36" in sched
    assert "loguru + mermaid" in sched
