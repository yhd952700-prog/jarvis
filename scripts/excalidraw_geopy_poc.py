"""Batch 33 whole-official POC: excalidraw + geopy.

excalidraw @excalidraw/excalidraw 0.18.1 (excalidraw,
MIT verbatim upstream LICENSE at v0.18.1 Copyright (c)
2020 Excalidraw; npm tarball package.json license MIT,
no LICENSE file in tarball as read; sha512 integrity
pinned below; Excalidraw+ hosted collaboration never
taken): official package run whole in jsdom
(convertToExcalidrawElements rectangle/ellipse/text,
serializeAsJSON + restore round-trip, scene version,
common bounds, exportToSvg, Excalidraw component
export present). Division: locked workbench stays sole
shipped UI authority and
render_value.judged_design_system_component stays sole
shipped design-component judgement -- queue class-2
pinned preset only, no frontend dependency, no second
whiteboard/canvas authority, src zero excalidraw
import.

geopy 2.5.0 (geopy/geopy, MIT verbatim wheel LICENSE
Copyright (c) 2006-2018 geopy authors; hash-pinned
closure in packaging/ci-whiteboard-geo-poc-
requirements.txt): official Python package run whole
offline (Point parse/format, geodesic + great_circle
distance cross-checked against shipped geo_distance,
units conversion, Location, Nominatim geocoder
constructed without network, RateLimiter wrap, bad
coordinate fail-closed). Division: shipped
geo_distance (GeographicLib) stays sole geodesic
authority -- queue class-2 pinned preset only, no
second distance authority, no live geocoding calls,
real geocoder service NOT_VERIFIED, src zero geopy
import.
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

PINS = ["@excalidraw/excalidraw@0.18.1", "react@18.3.1",
        "react-dom@18.3.1", "jsdom@31.3.0",
        "esbuild@0.28.2"]
INTEGRITY = {
    "node_modules/@excalidraw/excalidraw":
        "sha512-6i5Gt7IDTOH//qa0Z315Ly5iVRhjWpu2whrlQFqkuwrkKUWgRsMk0P5qdE7bpyDpai7jeLeWYkyj1eVAfni1lw==",
    "node_modules/react":
        "sha512-wS+hAgJShR0KhEvPJArfuPVN1+Hz1t0Y6n5jLrGQbkb4urgPE/0Rve+1kMB1v/oWgHgm4WIcV+i7F2pTVj+2iQ==",
    "node_modules/react-dom":
        "sha512-5m4nQKp+rZRb09LNH59GM4BxTh9251/ylbKIbpe7TpGxfJ+9kv6BLkLBXIjjspbgbnIBNqlI23tRnTWT0snUIw==",
    "node_modules/jsdom":
        "sha512-hyf2HAV7ephSEDFJmJDEgNqPb303dTULcAgSJWnbNMzSd1Rcaj/CNZ6NUKnA3b59WvlMnq4jufTJ1x9TNY1fmQ==",
    "node_modules/esbuild":
        "sha512-HKVLS8dvII+xoKW9kmqxbRKrnWEXfJJr/FZhhJmiqIB0e053QNYFqOBouTMO/k5sID4MvCiUCvv8b9M4h32wIA==",
}

FIXTURE = r"""
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<!doctype html><html><body>' +
  '<div id="root"></div></body></html>',
  { url: 'http://localhost/' });
for (const [key, value] of Object.entries({
  window: dom.window, document: dom.window.document,
  navigator: dom.window.navigator,
  HTMLElement: dom.window.HTMLElement,
  Element: dom.window.Element, Node: dom.window.Node,
  SVGElement: dom.window.SVGElement,
  getComputedStyle: dom.window.getComputedStyle,
  MutationObserver: dom.window.MutationObserver,
  ResizeObserver: class { observe() {} unobserve() {}
    disconnect() {} },
  IntersectionObserver: class { observe() {}
    unobserve() {} disconnect() {} },
})) {
  Object.defineProperty(globalThis, key,
    { value, configurable: true, writable: true });
}
globalThis.requestAnimationFrame = (cb) => setTimeout(cb, 0);
globalThis.cancelAnimationFrame = (id) => clearTimeout(id);
globalThis.IS_REACT_ACT_ENVIRONMENT = true;
if (!dom.window.matchMedia) {
  dom.window.matchMedia = (q) => ({ matches: false,
    media: q, addEventListener() {}, removeEventListener() {},
    addListener() {}, removeListener() {} });
}
globalThis.matchMedia = dom.window.matchMedia;
for (const [key, value] of Object.entries({
  devicePixelRatio: 1, innerWidth: 1280, innerHeight: 800,
  location: dom.window.location, history: dom.window.history,
  screen: dom.window.screen,
  localStorage: dom.window.localStorage,
  sessionStorage: dom.window.sessionStorage,
  URL: dom.window.URL, Blob: dom.window.Blob,
  File: dom.window.File, FileReader: dom.window.FileReader,
  Image: dom.window.Image,
  HTMLCanvasElement: dom.window.HTMLCanvasElement,
  CanvasRenderingContext2D:
    dom.window.CanvasRenderingContext2D,
  DOMParser: dom.window.DOMParser,
  XMLSerializer: dom.window.XMLSerializer,
  getSelection: dom.window.getSelection.bind(dom.window),
  scrollTo: () => {},
})) {
  Object.defineProperty(globalThis, key,
    { value, configurable: true, writable: true });
}
// jsdom has no canvas 2d without @napi-rs/canvas; the
// official bundle probes canvas filter support at import
// (run 53297372893). Provide a deterministic 2d stub --
// element/serialize/svg logic under test is excalidraw's
// own, only rasterisation is stubbed.
const ctxStub = new Proxy({
  canvas: null, filter: 'none', font: '', fillStyle: '',
  strokeStyle: '', lineWidth: 1, globalAlpha: 1,
  measureText: (s) => ({ width: String(s).length * 8,
    actualBoundingBoxAscent: 8,
    actualBoundingBoxDescent: 2 }),
  createLinearGradient: () => ({ addColorStop() {} }),
  createPattern: () => null,
  getImageData: (x, y, w, h) => ({ data:
    new Uint8ClampedArray(w * h * 4), width: w,
    height: h }),
  getLineDash: () => [],
}, { get: (o, k) => (k in o ? o[k] : () => {}),
     set: (o, k, v) => { o[k] = v; return true; } });
dom.window.HTMLCanvasElement.prototype.getContext =
  function () { ctxStub.canvas = this; return ctxStub; };
dom.window.HTMLCanvasElement.prototype.toDataURL =
  () => 'data:image/png;base64,';
globalThis.Path2D = class { addPath() {} };
globalThis.FontFace = class {
  constructor(family, source, descriptors) {
    this.family = family; this.source = source;
    Object.assign(this, descriptors || {});
    this.status = 'loaded';
    this.loaded = Promise.resolve(this);
  }
  load() { return Promise.resolve(this); }
};
const fontSet = { add() {}, delete() { return false; },
  clear() {}, has() { return false; },
  check() { return true; },
  load: () => Promise.resolve([]),
  ready: Promise.resolve(), status: 'loaded',
  forEach() {}, [Symbol.iterator]: function* () {} };
try {
  Object.defineProperty(dom.window.document, 'fonts',
    { value: fontSet, configurable: true });
} catch (e) { /* jsdom may already provide fonts */ }
const assert = (cond, msg) => {
  if (!cond) throw new Error('ASSERT ' + msg);
};
const ex = await import('@excalidraw/excalidraw');
assert(ex.Excalidraw, 'Excalidraw component export');
assert(typeof ex.convertToExcalidrawElements === 'function',
  'convert export');
const elements = ex.convertToExcalidrawElements([
  { type: 'rectangle', x: 10, y: 20, width: 200,
    height: 100 },
  { type: 'ellipse', x: 300, y: 20, width: 80,
    height: 80 },
  { type: 'text', x: 20, y: 140, text: 'Jarvis board' },
]);
assert(elements.length === 3, 'elements ' + elements.length);
assert(elements[0].type === 'rectangle', 'rect type');
assert(elements[1].type === 'ellipse', 'ellipse type');
const live = ex.getNonDeletedElements(elements);
assert(live.length === 3, 'non-deleted');
const version = ex.getSceneVersion(elements);
assert(Number.isFinite(version), 'scene version');
const bounds = ex.getCommonBounds(elements);
assert(bounds[2] > bounds[0] && bounds[3] > bounds[1],
  'bounds ' + bounds);
const json = ex.serializeAsJSON(elements, {}, {}, 'local');
const doc = JSON.parse(json);
assert(doc.type === 'excalidraw', 'doc type ' + doc.type);
assert(doc.elements.length === 3, 'doc elements');
const restored = ex.restore(doc, null, null);
assert(restored.elements.length === 3, 'restored elements');
assert(restored.elements[0].type === 'rectangle',
  'restored rect');
const svg = await ex.exportToSvg({
  elements, appState: { exportWithDarkMode: false },
  files: null, skipInliningFonts: true });
const svgText = svg.outerHTML || String(svg);
assert(svgText.includes('<svg'), 'svg export');
console.log(JSON.stringify({
  elements: elements.length, version,
  bounds: bounds.map((n) => Math.round(n)),
  svgBytes: svgText.length }));
"""


def _run(cmd, cwd=None, env=None, timeout=600):
    return subprocess.run(cmd, cwd=cwd, env=env,
                          capture_output=True, text=True,
                          timeout=timeout)


def excalidraw_part() -> dict:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        env = dict(os.environ, HOME=str(base))
        inst = _run(["npm", "install", "--prefix", str(base),
                     "--no-audit", "--no-fund",
                     "--ignore-scripts"] + PINS, env=env)
        assert inst.returncode == 0, inst.stderr[-2000:]
        lock = json.loads(
            (base / "package-lock.json").read_text())
        for path, integrity in INTEGRITY.items():
            entry = lock["packages"][path]
            assert entry["integrity"] == integrity, (
                path, entry.get("integrity"))
        pkg = json.loads((base / "node_modules/@excalidraw"
                          "/excalidraw/package.json")
                         .read_text())
        assert pkg["version"] == "0.18.1", pkg["version"]
        assert pkg["license"] == "MIT", pkg["license"]
        (base / "fixture.mjs").write_text(FIXTURE)
        # Official consumption is via a bundler: the ESM
        # bundle imports open-color.json without an import
        # attribute, which bare Node 24 refuses
        # (ERR_IMPORT_ATTRIBUTE_MISSING, run 53295154809).
        # Bundle with pinned esbuild (batch 16 minifier
        # authority), jsdom external, then run whole.
        bundle = _run(
            ["node", "-e",
             "require('esbuild').buildSync({"
             "entryPoints:['fixture.mjs'],bundle:true,"
             "platform:'node',format:'esm',"
             "external:['jsdom'],"
             "outfile:'fixture.bundle.mjs',"
             "define:{'process.env.NODE_ENV':"
             "'\"production\"'}})"],
            cwd=base, env=env)
        assert bundle.returncode == 0, bundle.stderr[-2000:]
        run = _run(["node", "fixture.bundle.mjs"],
                   cwd=base, env=env)
        assert run.returncode == 0, (
            run.stdout[-2000:] + run.stderr[-2000:])
        out = json.loads(run.stdout.strip().splitlines()[-1])
        assert out["elements"] == 3, out
        assert out["svgBytes"] > 100, out
        return out


def geopy_part() -> dict:
    import geopy
    from geopy import Point, distance, units
    from geopy.extra.rate_limiter import RateLimiter
    from geopy.geocoders import Nominatim
    from geopy.location import Location

    assert geopy.__version__ == "2.5.0", geopy.__version__
    newport = Point(41.49008, -71.312796)
    cleveland = Point("41.499498, -81.695391")
    assert abs(cleveland.latitude - 41.499498) < 1e-9
    assert "41" in newport.format_decimal()
    geodesic_mi = distance.geodesic(newport, cleveland).miles
    great_mi = distance.great_circle(newport, cleveland).miles
    assert 530 < geodesic_mi < 545, geodesic_mi
    assert abs(geodesic_mi - great_mi) < 5, (
        geodesic_mi, great_mi)
    # Cross-check shipped sole geodesic authority.
    from src.common.geo_distance import geodesic_distance_m
    shipped_m = geodesic_distance_m(
        41.49008, -71.312796, 41.499498, -81.695391)
    assert shipped_m is not None
    assert abs(distance.geodesic(
        newport, cleveland).meters - shipped_m) < 1.0, (
        shipped_m,)
    assert abs(units.miles(kilometers=1.609344) - 1.0) < 1e-6
    loc = Location("probe", (41.49008, -71.312796), {})
    assert loc.latitude == 41.49008
    geocoder = Nominatim(user_agent="jarvis-poc-probe")
    assert "nominatim" in geocoder.domain
    limited = RateLimiter(lambda q: q.upper(),
                          min_delay_seconds=0)
    assert limited("probe") == "PROBE"
    try:
        Point(91.0, 0.0)
    except ValueError:
        pass
    else:
        raise AssertionError("bad latitude not refused")
    return {"geodesic_mi": round(geodesic_mi, 2),
            "great_circle_mi": round(great_mi, 2),
            "shipped_m": round(shipped_m, 1)}


def main() -> int:
    print(json.dumps({"excalidraw": excalidraw_part(),
                      "geopy": geopy_part()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
