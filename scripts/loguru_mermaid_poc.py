"""Batch 36 whole-official POC: loguru + mermaid.

loguru 0.8.0 (Delgan/loguru, MIT verbatim wheel LICENSE
"MIT License, Copyright (c) 2017"; wheel sha256 pinned
below): official package installed hash-verified into a
temp target and run whole (serialize JSON sink with
bind extra, level filtering, file sink rotation +
retention, exception capture). Division: shipped
structlog stays sole structured-logging authority and
log_value stays sole residual log-shape judgement
authority -- loguru is a queue class-2 pinned preset
only, not bundled, no second logging facade, src zero
loguru import.

mermaid 13.0.0 (mermaid-js/mermaid, MIT verbatim npm
tarball LICENSE "The MIT License (MIT), Copyright (c)
2014 - 2026 Knut Sveidqvist"; npm sha512 integrity
pinned below; hosted Mermaid Chart never taken):
official package run whole in jsdom (initialize strict,
parse flowchart + sequence, detectType, render SVG
with node labels, invalid diagram parse rejects).
Division: locked workbench stays sole shipped UI
authority and render_value stays sole design-component
judgement -- mermaid is a queue class-2 pinned preset
only, not bundled, no frontend dependency, no second
diagram authority, real diagram wiring NOT_VERIFIED,
src zero mermaid import.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LOGURU_SHA256 = (
    "e0fba09d6f76ba2d2f4bd1757122942f5a670c702e988b5"
    "efaeab99dacba0069")
PINS = ["mermaid@13.0.0", "jsdom@31.3.0"]
INTEGRITY = {
    "node_modules/mermaid":
        "sha512-0Uk8PJOpT+swi1Pl+tuja0rpeBFNpC8KXNQwFqyBvggxR3ywmM6fA4JJDSJCTjFvPHSjlly7dsuedjHZR4GGIQ==",
    "node_modules/jsdom":
        "sha512-hyf2HAV7ephSEDFJmJDEgNqPb303dTULcAgSJWnb"
        "NMzSd1Rcaj/CNZ6NUKnA3b59WvlMnq4jufTJ1x9TNY1fmQ==",
}

LOGURU_FIXTURE = r"""
import io
import json
import sys
from pathlib import Path

from loguru import logger

assert logger is not None
logger.remove()
out = io.StringIO()
logger.add(out, serialize=True, level="INFO")
logger.bind(user="u1").info("hello {}", 42)
logger.debug("filtered-out")
logger.warning("warn")
lines = [json.loads(x) for x in out.getvalue().splitlines()]
assert len(lines) == 2, lines
assert lines[0]["record"]["message"] == "hello 42"
assert lines[0]["record"]["extra"]["user"] == "u1"
assert lines[0]["record"]["level"]["name"] == "INFO"
assert lines[1]["record"]["level"]["name"] == "WARNING"
logfile = Path(sys.argv[1]) / "app.log"
logger.remove()
logger.add(str(logfile), rotation="200 B", retention=2,
           level="INFO")
for i in range(30):
    logger.info("rotation line {:02d} padding-padding", i)
try:
    raise ValueError("boom")
except ValueError:
    logger.exception("caught")
logger.remove()
files = sorted(logfile.parent.glob("app*.log*"))
assert len(files) >= 2, files
assert any("caught" in f.read_text(encoding="utf-8",
           errors="ignore") for f in files)
print("LOGURU_POC version=0.8.0 serialize=2 "
      f"rotation_files={len(files)} exception=caught")
"""

MERMAID_FIXTURE = r"""
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<!doctype html><html><body>' +
  '<div id="d"></div></body></html>',
  { url: 'http://localhost/', pretendToBeVisual: true });
for (const [key, value] of Object.entries({
  window: dom.window, document: dom.window.document,
  navigator: dom.window.navigator,
  HTMLElement: dom.window.HTMLElement,
  Element: dom.window.Element, Node: dom.window.Node,
  SVGElement: dom.window.SVGElement,
  getComputedStyle: dom.window.getComputedStyle,
  MutationObserver: dom.window.MutationObserver,
})) {
  Object.defineProperty(globalThis, key,
    { value, configurable: true, writable: true });
}
const mermaid = (await import('mermaid')).default;
mermaid.initialize({ startOnLoad: false,
  securityLevel: 'strict' });
const flow = 'flowchart TD\n A[Start] --> B[End]';
const parsed = await mermaid.parse(flow);
if (parsed.diagramType !== 'flowchart-v2') {
  throw new Error(parsed.diagramType);
}
const seq = await mermaid.parse(
  'sequenceDiagram\n Alice->>Bob: hello');
if (!String(seq.diagramType).includes('sequence')) {
  throw new Error(seq.diagramType);
}
if (mermaid.detectType(flow) !== 'flowchart-v2') {
  throw new Error('detectType');
}
const { svg } = await mermaid.render('batch36', flow);
if (!svg.includes('<svg') || !svg.includes('Start') ||
    !svg.includes('End') ||
    !svg.includes('data-mermaid-version="13.0.0"')) {
  throw new Error('svg ' + svg.slice(0, 200));
}
let rejected = false;
try {
  await mermaid.parse('flowchart TD\n A -->');
} catch (e) { rejected = true; }
if (!rejected) throw new Error('invalid accepted');
console.log('MERMAID_POC version=13.0.0 ' +
  'flowchart=flowchart-v2 sequence=' + seq.diagramType +
  ' svg=' + svg.length + ' invalid=rejected');
"""


def _run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=True, timeout=900, **kwargs)


def loguru_half(tmp: Path) -> None:
    wheel = tmp / "loguru-0.8.0-py3-none-any.whl"
    # Resolve the real files.pythonhosted.org URL via PyPI
    # JSON so the pin is version+hash, not a guessed path.
    with urllib.request.urlopen(
            "https://pypi.org/pypi/loguru/0.8.0/json",
            timeout=60) as resp:
        meta = json.load(resp)
    urls = [u for u in meta["urls"]
            if u["filename"] == wheel.name]
    assert len(urls) == 1, urls
    assert urls[0]["digests"]["sha256"] == LOGURU_SHA256
    urllib.request.urlretrieve(urls[0]["url"], wheel)
    h = hashlib.sha256()
    with open(wheel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == LOGURU_SHA256, digest
    with zipfile.ZipFile(wheel) as zf:
        licence = zf.read(
            "loguru-0.8.0.dist-info/licenses/LICENSE"
        ).decode("utf-8")
    assert "MIT License" in licence
    assert "Copyright (c) 2017" in licence
    target = tmp / "pylib"
    _run([sys.executable, "-m", "pip", "install", "-q",
          "--no-deps", "--target", str(target), str(wheel)])
    fixture = tmp / "loguru_fixture.py"
    fixture.write_text(LOGURU_FIXTURE, encoding="utf-8")
    logdir = tmp / "logs"
    logdir.mkdir()
    env = dict(os.environ, PYTHONPATH=str(target))
    out = subprocess.run(
        [sys.executable, str(fixture), str(logdir)],
        env=env, check=True, capture_output=True,
        text=True, timeout=120).stdout
    assert "LOGURU_POC version=0.8.0" in out, out
    print(out.strip(), flush=True)


def mermaid_half(tmp: Path) -> None:
    work = tmp / "mermaid"
    work.mkdir()
    (work / "package.json").write_text(
        json.dumps({"name": "mermaid-poc", "private": True,
                    "type": "module"}), encoding="utf-8")
    _run(["npm", "install", "--ignore-scripts", "--no-audit",
          "--no-fund", "--prefix", str(work)] + PINS)
    lock = json.loads((work / "package-lock.json").read_text(
        encoding="utf-8"))["packages"]
    for key, integrity in INTEGRITY.items():
        assert lock[key]["integrity"] == integrity, key
    licence = (work / "node_modules" / "mermaid" /
               "LICENSE").read_text(encoding="utf-8")
    assert "The MIT License (MIT)" in licence
    assert "Knut Sveidqvist" in licence
    (work / "fixture.mjs").write_text(
        MERMAID_FIXTURE, encoding="utf-8")
    out = subprocess.run(
        ["node", "fixture.mjs"], cwd=work, check=True,
        capture_output=True, text=True, timeout=180).stdout
    assert "MERMAID_POC version=13.0.0" in out, out
    print(out.strip(), flush=True)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        loguru_half(Path(tmp))
        mermaid_half(Path(tmp))
    print("BATCH36_POC_OK loguru+mermaid", flush=True)


if __name__ == "__main__":
    main()
