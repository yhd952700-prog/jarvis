"""Batch 43 guard: utm + webcolors division.

utm 0.9.0 (MIT verbatim wheel LICENSE Copyright (c)
2012-2017 Tobias Bieniek) proven whole in Actions POC
(51R/56H, round-trip, helpers, out-of-range rejected)
as shipped library behind utm_convert, sole shipped
UTM authority and only src importer of utm;
geo_distance sole geodesic authority. webcolors
26.12.1 (BSD-3-Clause verbatim wheel LICENSE
Copyright (c) James Bennett, and contributors.)
proven whole (name/hex/RGB/percent, CSS4 names 148,
unknown rejected) behind css_color, sole shipped CSS
color authority and only src importer of webcolors;
css_parse sole stylesheet parsing authority,
render_value sole render judgement authority. Entries
utm-check / webcolors-check status-only, status exits
import neither package. Both already declared in
registry/SBOM/NOTICE as shipped -- no duplicate
excluded component. Zero deletion honest, not repaid.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_utm_single_exit_entry_and_shipped():
    src = _read("src/common/utm_status.py")
    assert '"0.9.0"' in src
    assert "MIT" in src
    assert "sole shipped UTM" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"utm-check": _run_utm_check' in gw
    assert '"utm-check": (' in gw
    assert '"utm-convert": _run_utm_convert' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "utm_webcolors_poc" in wf
    assert "- name: utm" in _read("oss-registry.yaml")
    poc = _read("scripts/utm_webcolors_poc.py")
    assert "wheel.read_bytes" not in poc  # streamed hash, never whole-wheel
    assert "767592281e457dfa" in poc
    assert "UTM_POC" in poc


def test_webcolors_single_exit_entry_and_shipped():
    src = _read("src/common/webcolors_status.py")
    assert '"26.12.1"' in src
    assert "BSD-3-Clause" in src
    assert "sole shipped CSS color" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"webcolors-check": _run_webcolors_check' in gw
    assert '"webcolors-check": (' in gw
    assert '"css-color": _run_css_color' in gw
    assert "- name: webcolors" in _read("oss-registry.yaml")
    poc = _read("scripts/utm_webcolors_poc.py")
    assert "ebe6cfbd9bf586f2" in poc
    assert "WEBCOLORS_POC" in poc


def test_status_probes_never_import_packages():
    for rel, pkg in (("src/common/utm_status.py", "utm"),
                     ("src/common/webcolors_status.py",
                      "webcolors")):
        src = _read(rel)
        assert "find_spec" in src
        assert "subprocess" not in src
        assert not re.search(
            rf"^\s*(import|from)\s+{pkg}\b", src, re.M)
    # Only the shipped single exits import the packages.
    importers = {"utm": [], "webcolors": []}
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8",
                               errors="ignore")
        for pkg in importers:
            if re.search(rf"^\s*(import|from)\s+{pkg}\b",
                         text, re.M):
                importers[pkg].append(
                    str(path.relative_to(ROOT)))
    assert importers["utm"] == ["src/common/utm_convert.py"]
    assert importers["webcolors"] == [
        "src/common/css_color.py"]


def test_sbom_shipped_components_no_duplicate():
    sbom = json.loads(_read(
        "docs/compliance/sbom-cyclonedx.json"))
    for name, version in (("utm", "0.9.0"),
                          ("webcolors", "26.12.1")):
        hits = [c for c in sbom["components"]
                if c["name"] == name]
        assert len(hits) == 1, (name, len(hits))
        assert hits[0]["version"] == version
        assert hits[0].get("scope") != "excluded"
    gen = _read("scripts/generate_sbom.py")
    assert '"utm"' not in gen
    assert '"webcolors"' not in gen


def test_batch44_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 44" in sched
    assert "xxhash + zstandard" in sched
