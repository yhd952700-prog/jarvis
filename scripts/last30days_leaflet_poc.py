"""Batch 35 whole-official POC: last30days + leaflet.

last30days at pinned commit
0de4243f96007bffd973bafda4424f7a43fe607f
(mvanhorn/last30days-skill, MIT verbatim LICENSE
"Copyright (c) 2026 Matt Van Horn" read at the pin;
SKILL.md version 5.1.2 license MIT): official set
fetched whole at the pin and run offline through its
own entry (skills/last30days 216 files, 147 lib
modules, 18 references, frontmatter name/version/
license, --mock --emit json --no-browser-cookies
research run completing with mock sources, no
credentials, no browser cookies read). Division:
shipped research_value
judged_recent_signal_research/
recent_signal_research_may_run stays sole
recent-signal research admission authority
(engagement labelled signal never truth, browser
cookies refused, credentialed sources owner-approved
API only) -- queue class-2 pinned preset only, no
bulk skill import, no source login, src zero
last30days import.

leaflet 1.9.4 (Leaflet/Leaflet, BSD-2-Clause verbatim
tarball LICENSE "BSD 2-Clause License, Copyright (c)
2010-2023 Volodymyr Agafonkin, Copyright (c)
2010-2011 CloudMade"; npm sha512 integrity pinned
below; OpenStreetMap tile service never taken):
official package run whole in jsdom (map setView/
center/zoom, marker+popup, GeoJSON layers+bounds,
latLngBounds contains/center, EPSG3857 project,
latLng distanceTo, tileLayer URL template built
without fetching tiles, map remove). Division:
locked workbench stays sole shipped UI authority,
shipped geojson_summary stays sole GeoJSON summary
authority and geo_distance (GeographicLib) stays
sole geodesic authority -- queue class-2 pinned
preset only, no frontend dependency, no second map
authority, no live tile fetching, real map wiring
NOT_VERIFIED, src zero leaflet import.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LAST30DAYS_PIN = "0de4243f96007bffd973bafda4424f7a43fe607f"
PINS = ["leaflet@1.9.4", "jsdom@31.3.0"]
INTEGRITY = {
    "node_modules/leaflet":
        "sha512-nxS1ynzJOmOlHp+iL3FyWqK89GtNL8U8rvlMOsQdTT"
        "ssxZwCXh8N2NB3GDQOL+YR3XnWyZAxwQixURb+FA74PA==",
    "node_modules/jsdom":
        "sha512-hyf2HAV7ephSEDFJmJDEgNqPb303dTULcAgSJWnb"
        "NMzSd1Rcaj/CNZ6NUKnA3b59WvlMnq4jufTJ1x9TNY1fmQ==",
}

FIXTURE = r"""
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<!doctype html><html><body>' +
  '<div id="map" style="width:600px;height:400px"></div>' +
  '</body></html>', { url: 'http://localhost/' });
for (const [key, value] of Object.entries({
  window: dom.window, document: dom.window.document,
  navigator: dom.window.navigator,
  HTMLElement: dom.window.HTMLElement,
  Element: dom.window.Element, Node: dom.window.Node,
  SVGElement: dom.window.SVGElement,
  getComputedStyle: dom.window.getComputedStyle,
})) {
  Object.defineProperty(globalThis, key,
    { value, configurable: true, writable: true });
}
const L = (await import('leaflet')).default;
if (L.version !== '1.9.4') throw new Error(L.version);
const map = L.map('map').setView([51.505, -0.09], 13);
const center = map.getCenter();
if (Math.abs(center.lat - 51.505) > 1e-9 ||
    Math.abs(center.lng + 0.09) > 1e-9 ||
    map.getZoom() !== 13) throw new Error('view');
const marker = L.marker([51.5, -0.09]).addTo(map)
  .bindPopup('hi');
if (!marker.getPopup()) throw new Error('popup');
const gj = L.geoJSON({ type: 'FeatureCollection',
  features: [
    { type: 'Feature', properties: { name: 'a' },
      geometry: { type: 'Point',
        coordinates: [-0.09, 51.5] } },
    { type: 'Feature', properties: {},
      geometry: { type: 'LineString',
        coordinates: [[-0.1, 51.5], [0, 51.6]] } },
  ] }).addTo(map);
if (gj.getLayers().length !== 2) throw new Error('gj');
if (gj.getBounds().toBBoxString() !==
    '-0.1,51.5,0,51.6') throw new Error('gj bounds');
const bounds = L.latLngBounds([[51.4, -0.2], [51.6, 0.1]]);
if (!bounds.contains([51.5, -0.09])) throw new Error('b');
const projected = L.CRS.EPSG3857.project(
  L.latLng(51.5, -0.09));
if (!(projected.y > 6000000)) throw new Error('crs');
const dist = L.latLng(51.5, -0.09)
  .distanceTo(L.latLng(51.51, -0.09));
if (!(dist > 1000 && dist < 1200)) throw new Error(dist);
const tile = L.tileLayer(
  'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
  { attribution: 'osm' });
const url = tile.getTileUrl({ x: 1, y: 2, z: 3 });
if (!url.endsWith('/1/2.png')) throw new Error(url);
map.remove();
console.log('LEAFLET_POC version=' + L.version +
  ' center=' + center.lat + ',' + center.lng +
  ' zoom=13 geojson=2 dist=' + Math.round(dist));
"""


def _run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=True, timeout=900, **kwargs)


def last30days_half(tmp: Path) -> None:
    repo = tmp / "last30days-skill"
    repo.mkdir()
    _run(["git", "init", "-q", str(repo)])
    _run(["git", "-C", str(repo), "remote", "add", "origin",
          "https://github.com/mvanhorn/last30days-skill.git"])
    _run(["git", "-C", str(repo), "fetch", "-q", "--depth", "1",
          "origin", LAST30DAYS_PIN])
    _run(["git", "-C", str(repo), "checkout", "-q", "FETCH_HEAD"])
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60).stdout.strip()
    assert head == LAST30DAYS_PIN, head
    licence = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in licence
    assert "Copyright (c) 2026 Matt Van Horn" in licence
    skill = repo / "skills" / "last30days"
    files = [p for p in skill.rglob("*") if p.is_file()]
    lib = sorted((skill / "scripts" / "lib").glob("*.py"))
    refs = sorted((skill / "references").iterdir())
    assert len(files) == 216, len(files)
    assert len(lib) == 147, len(lib)
    assert len(refs) == 18, len(refs)
    front = (skill / "SKILL.md").read_text(
        encoding="utf-8").split("---", 2)[1]
    assert "name: last30days" in front
    assert 'version: "5.1.2"' in front
    assert "license: MIT" in front
    home = tmp / "home"
    home.mkdir()
    env = dict(os.environ, HOME=str(home))
    out = subprocess.run(
        [sys.executable, "scripts/last30days.py", "--mock",
         "--emit", "json", "--no-browser-cookies",
         "test topic"],
        cwd=skill, env=env, check=True, capture_output=True,
        text=True, timeout=120).stdout
    report = json.loads(out[out.index("{"):])
    assert report["schema_version"] == "1.4", report.keys()
    assert report["window_days"] == 30, report["window_days"]
    assert report["source_status"]["reddit"] == "ok"
    assert report["source_status"]["digg"] == "ok"
    print(f"LAST30DAYS_POC pin={LAST30DAYS_PIN[:12]} "
          f"files={len(files)} lib={len(lib)} refs={len(refs)} "
          "mock=complete", flush=True)


def leaflet_half(tmp: Path) -> None:
    work = tmp / "leaflet"
    work.mkdir()
    (work / "package.json").write_text(
        json.dumps({"name": "leaflet-poc", "private": True,
                    "type": "module"}), encoding="utf-8")
    _run(["npm", "install", "--ignore-scripts", "--no-audit",
          "--no-fund", "--prefix", str(work)] + PINS)
    lock = json.loads((work / "package-lock.json").read_text(
        encoding="utf-8"))["packages"]
    for key, integrity in INTEGRITY.items():
        assert lock[key]["integrity"] == integrity, key
    licence = (work / "node_modules" / "leaflet" /
               "LICENSE").read_text(encoding="utf-8")
    assert "BSD 2-Clause License" in licence
    assert "Volodymyr Agafonkin" in licence
    (work / "fixture.mjs").write_text(FIXTURE, encoding="utf-8")
    out = subprocess.run(
        ["node", "fixture.mjs"], cwd=work, check=True,
        capture_output=True, text=True, timeout=120).stdout
    assert "LEAFLET_POC version=1.9.4" in out, out
    print(out.strip(), flush=True)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        last30days_half(Path(tmp))
        leaflet_half(Path(tmp))
    print("BATCH35_POC_OK last30days+leaflet", flush=True)


if __name__ == "__main__":
    main()
