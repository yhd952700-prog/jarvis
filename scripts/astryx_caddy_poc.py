"""Batch 31 whole-official POC: astryx + caddy.

astryx @astryxdesign/core 0.7.37 (meta/astryx, MIT
verbatim npm tarball LICENSE in @astryxdesign/cli
Copyright (c) 2026 Meta Platforms, Inc.; core /
theme-neutral / cli sha512 integrity pinned below; lab
unpublished and charts/vega canary-only never taken):
official Theme (neutral, dark) + Button / Badge / Card
rendered whole in jsdom with a click run, plus the
official CLI component list. Division: locked workbench
stays sole shipped UI authority and
render_value.judged_design_system_component stays sole
shipped design-component judgement -- queue class-2
pinned preset only, no frontend dependency, React 19
peer not adopted by the shipped frontend, src zero
astryx import.

caddy v2.11.9 (caddyserver/caddy, Apache-2.0 verbatim
LICENSE in the official linux amd64 tarball; sha256
pinned below; xcaddy floating plugin builds never
taken): official binary run whole (version,
list-modules, Caddyfile adapt to JSON, validate,
loopback run respond + reverse_proxy to a local
backend, bad config fail-closed; admin off and
auto_https off in the fixture only). Division:
proxy_value.judged_https_site_exposure stays sole
shipped HTTPS-exposure judgement and the shipped
gateway stays sole server authority -- queue class-2
pinned preset only, no second server authority, real
TLS / ACME / public exposure NOT_VERIFIED.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PINS = ["@astryxdesign/core@0.7.37",
        "@astryxdesign/theme-neutral@0.7.37",
        "@astryxdesign/cli@0.7.37",
        "@stylexjs/stylex@0.19.2", "react@19.3.1",
        "react-dom@19.3.1", "jsdom@31.3.0"]
INTEGRITY = {
    "node_modules/@astryxdesign/core":
        "sha512-YWUhldZ9qNn7lkgM7kl7EEtrnt6An1W2XWz08eFVZ3fq5b5hmUvAljF1PXQVNKHTA50rwki+sZ88wm1rvYKaaQ==",
    "node_modules/@astryxdesign/theme-neutral":
        "sha512-zZiIO7zVLBha7Bw1Cj/NP2MJozeriY1WMMFAjVjWMZ2R4t1boNopE5FCvwPRQc8z8lLhsgXqWd8w5qPKySI7bw==",
    "node_modules/@astryxdesign/cli":
        "sha512-1Jwku1y7Ot2O7ikdGQS3b4QN4M9muPM48DHAQ0uzaFT8YBKNZYPLhJYngVP235E0vqjq9F+i28WNZfcnF9qnsw==",
    "node_modules/@stylexjs/stylex":
        "sha512-l0fRhOBZ4rFiZ0GntYSlp4lYO5dPT11F3mLb7O4ShK6eE1WOjHtv9GHGQZuzHJbQkjcEaRjPSpBn6itI7yXc3Q==",
    "node_modules/react":
        "sha512-QNhWdt7nrgVWWQG58QuGsAR3jv3Hbe4mb4vz7w2csnHavciZJgda1CPNaldF6eVxv90ud3jUXpKlHL69gO38yw==",
    "node_modules/react-dom":
        "sha512-Y0bARz53lhEC1NMCASs0/j+faB/zqt3R8hpvg1e8+61ZVJ4UL0UdC4cBbXfZMcIuhrfgeILTLe+ZeBCavQPtKQ==",
    "node_modules/jsdom":
        "sha512-hyf2HAV7ephSEDFJmJDEgNqPb303dTULcAgSJWnbNMzSd1Rcaj/CNZ6NUKnA3b59WvlMnq4jufTJ1x9TNY1fmQ==",
}
CADDY_VERSION = "2.11.9"
CADDY_URL = (
    "https://github.com/caddyserver/caddy/releases/download/"
    "v2.11.9/caddy_2.11.9_linux_amd64.tar.gz")
CADDY_SHA256 = (
    "5b8cb7faf8726a2028ad96a66e54e6e81e8f361bc6175e5d22bbd997cc5177fb")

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
const assert = (cond, msg) => {
  if (!cond) throw new Error('ASSERT ' + msg);
};
const React = (await import('react')).default;
const { act } = React;
const { createRoot } = await import('react-dom/client');
const { Button } = await import('@astryxdesign/core/Button');
const { Badge } = await import('@astryxdesign/core/Badge');
const { Card } = await import('@astryxdesign/core/Card');
const { Theme } = await import('@astryxdesign/core/theme');
const themePkg = await import('@astryxdesign/theme-neutral');
assert(Button && Badge && Card && Theme, 'exports');
assert(themePkg.neutralTheme, 'neutralTheme');
let clicks = 0;
function App() {
  return React.createElement(Theme,
    { theme: themePkg.neutralTheme, mode: 'dark' },
    React.createElement(Card, null,
      React.createElement(Button,
        { label: 'Approve probe', variant: 'primary',
          onClick: () => { clicks += 1; } }),
      React.createElement(Badge, { label: 'ready' })));
}
const root = createRoot(document.getElementById('root'));
await act(async () => { root.render(React.createElement(App)); });
const text = document.body.textContent;
assert(text.includes('Approve probe'), 'button label: ' + text);
assert(text.includes('ready'), 'badge label');
assert(document.body.innerHTML.includes('data-theme="dark"'),
  'dark theme applied');
assert(document.body.innerHTML.includes('data-astryx-theme="neutral"'),
  'neutral theme applied');
const btn = document.querySelector('button');
assert(btn, 'button element');
await act(async () => { btn.click(); });
assert(clicks === 1, 'clicks ' + clicks);
await act(async () => { root.unmount(); });
console.log('astryx theme=neutral mode=dark button=ok ' +
  'badge=ok card=ok clicks=1');
console.log('PASS astryx whole official theme + components');
"""


def run(args, **kw):
    kw.setdefault("timeout", 900)
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=kw.pop("timeout"), **kw)


def astryx_part(tmp: Path) -> int:
    inst = run(["npm", "install", "--prefix", str(tmp),
                "--no-audit", "--no-fund", "--ignore-scripts",
                *PINS])
    print(inst.stdout[-1000:])
    assert inst.returncode == 0, inst.stderr[-2000:]
    lock = json.loads(
        (tmp / "package-lock.json").read_text(encoding="utf-8"))
    for key, integrity in INTEGRITY.items():
        got = lock["packages"][key].get("integrity")
        assert got == integrity, (key, got)
    lic = (tmp / "node_modules/@astryxdesign/cli/LICENSE"
           ).read_text(encoding="utf-8")
    assert "MIT License" in lic
    assert "Copyright (c) 2026 Meta Platforms, Inc." in lic
    for pkg in ("core", "theme-neutral", "cli"):
        meta = json.loads((tmp / "node_modules/@astryxdesign"
                           / pkg / "package.json"
                           ).read_text(encoding="utf-8"))
        assert meta["version"] == "0.7.37", meta
        assert meta["license"] == "MIT", meta
    print("integrity pins ok:", len(INTEGRITY), "packages")
    fixture = tmp / "design.mjs"
    fixture.write_text(FIXTURE, encoding="utf-8")
    ran = run(["node", str(fixture)], cwd=tmp)
    print(ran.stdout)
    assert ran.returncode == 0, ran.stderr[-3000:]
    assert "astryx theme=neutral mode=dark" in ran.stdout
    cli = run(["npx", "--no-install", "@astryxdesign/cli",
               "component", "--list"], cwd=tmp, timeout=180)
    assert cli.returncode == 0, cli.stderr[-2000:]
    match = re.search(r"Components \((\d+)\)", cli.stdout)
    assert match, cli.stdout[:1000]
    count = int(match.group(1))
    assert count >= 150, count
    assert "name:   Button" in cli.stdout
    assert "@astryxdesign/core/Button" in cli.stdout
    print(f"astryx cli components={count}")
    return count


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def caddy_part(tmp: Path) -> int:
    tmp.mkdir(parents=True, exist_ok=True)
    tarball = tmp / "caddy.tar.gz"
    print("downloading", CADDY_URL)
    with urllib.request.urlopen(CADDY_URL, timeout=600) as resp, \
            open(tarball, "wb") as fh:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
    h = hashlib.sha256()
    with open(tarball, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == CADDY_SHA256, digest
    print("caddy tarball sha256 ok", tarball.stat().st_size)
    dest = tmp / "caddy-dist"
    dest.mkdir()
    with tarfile.open(tarball) as tar:
        tar.extractall(dest, filter="data")
    lic = (dest / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in lic
    assert "Version 2.0, January 2004" in lic
    binary = dest / "caddy"
    binary.chmod(0o755)
    env = dict(os.environ, HOME=str(tmp / "home"),
               XDG_DATA_HOME=str(tmp / "data"),
               XDG_CONFIG_HOME=str(tmp / "config"))
    (tmp / "home").mkdir(exist_ok=True)

    def caddy_run(*args, **kw):
        return run([str(binary), *args], env=env, **kw)

    ver = caddy_run("version", timeout=60)
    assert ver.returncode == 0, ver.stderr
    assert f"v{CADDY_VERSION}" in ver.stdout, ver.stdout
    mods = caddy_run("list-modules", timeout=60)
    assert mods.returncode == 0, mods.stderr
    module_names = [ln.strip() for ln in mods.stdout.splitlines()
                    if ln.strip()]
    assert "http.handlers.reverse_proxy" in module_names, \
        module_names[:20]
    assert "caddy.adapters.caddyfile" in module_names
    assert len(module_names) >= 100, len(module_names)
    print(f"caddy version={CADDY_VERSION} "
          f"modules={len(module_names)}")

    backend_port = _free_port()
    front_port = _free_port()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"backend-ok:" + self.path.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    backend = HTTPServer(("127.0.0.1", backend_port), Handler)
    thread = threading.Thread(target=backend.serve_forever,
                              daemon=True)
    thread.start()
    caddyfile = tmp / "Caddyfile"
    caddyfile.write_text(
        "{\n\tadmin off\n\tauto_https off\n}\n"
        f":{front_port} {{\n"
        '\trespond /health "jarvis-caddy-poc" 200\n'
        f"\treverse_proxy /api/* 127.0.0.1:{backend_port}\n"
        "}\n", encoding="utf-8")
    adapt = caddy_run("adapt", "--config", str(caddyfile),
                      "--adapter", "caddyfile", "--pretty",
                      timeout=60)
    assert adapt.returncode == 0, adapt.stderr[-2000:]
    adapted = json.loads(adapt.stdout)
    assert adapted["admin"]["disabled"] is True
    servers = adapted["apps"]["http"]["servers"]
    assert servers, adapted
    flat = json.dumps(adapted)
    assert "static_response" in flat
    assert "reverse_proxy" in flat
    valid = caddy_run("validate", "--config", str(caddyfile),
                      "--adapter", "caddyfile", timeout=60)
    assert valid.returncode == 0, valid.stderr[-2000:]
    bad = tmp / "Badfile"
    bad.write_text(f":{front_port} {{\n"
                   "\tbogus_directive_xyz\n}\n",
                   encoding="utf-8")
    bad_run = caddy_run("validate", "--config", str(bad),
                        "--adapter", "caddyfile", timeout=60)
    assert bad_run.returncode != 0, "bad config must fail closed"
    print("caddy adapt=ok validate=ok bad=fail-closed")

    proc = subprocess.Popen(
        [str(binary), "run", "--config", str(caddyfile),
         "--adapter", "caddyfile"],
        env=env, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True)
    try:
        health = None
        deadline = time.time() + 60
        while time.time() < deadline:
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                raise AssertionError(
                    f"caddy exited early rc={proc.returncode} {out[-2000:]}")
            try:
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{front_port}/health",
                        timeout=5) as resp:
                    health = resp.read().decode()
                break
            except Exception:
                time.sleep(0.5)
        assert health == "jarvis-caddy-poc", health
        with urllib.request.urlopen(
                f"http://127.0.0.1:{front_port}/api/ping",
                timeout=10) as resp:
            proxied = resp.read().decode()
        assert proxied == "backend-ok:/api/ping", proxied
        print("caddy run health=ok reverse_proxy=ok")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=30)
        backend.shutdown()
    return len(module_names)


def main() -> int:
    from src.common.astryx_status import astryx_status
    from src.common.caddy_status import caddy_status
    from src.common.proxy_value import (
        judged_https_site_exposure)
    from src.common.render_value import (
        judged_design_system_component)

    ax = astryx_status()
    assert ax["provider"] == "astryx"
    assert ax["licence"] == "MIT"
    assert ax["pinned_version"] == "0.7.37"
    assert ax["bundled"] is False
    assert ax["runs_code"] is False
    assert ax["approval_required"] is True
    verdict = judged_design_system_component(
        space_id="space-1", component="button",
        version="0.7.37", theme_tokens_only=True,
        light_mode=True, dark_mode=True,
        accessible_label=True, typed_props_valid=True,
        swizzle=False, swizzle_approved=False,
        overrides_shape=False, agent_docs_same_source=True)
    assert verdict == "render", verdict
    refused = judged_design_system_component(
        space_id="space-1", component="button",
        version="latest", theme_tokens_only=True,
        light_mode=True, dark_mode=True,
        accessible_label=True, typed_props_valid=True,
        swizzle=False, swizzle_approved=False,
        overrides_shape=False, agent_docs_same_source=True)
    assert refused == "refuse_unpinned_version", refused

    cd = caddy_status()
    assert cd["provider"] == "caddy"
    assert cd["licence"] == "Apache-2.0"
    assert cd["pinned_version"] == "2.11.9"
    assert cd["bundled"] is False
    assert cd["runs_code"] is False
    assert cd["approval_required"] is True
    serve = judged_https_site_exposure(
        "space-1", "jarvis.example.com", "127.0.0.1",
        "local_ca", True, True, True, False, False, True)
    assert serve == "serve_https_site", serve
    exposed = judged_https_site_exposure(
        "space-1", "jarvis.example.com", "127.0.0.1",
        "local_ca", True, False, True, False, False, True)
    assert exposed == "refuse_admin_exposed", exposed

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        components = astryx_part(tmp / "astryx")
        modules = caddy_part(tmp / "caddy")
    print(f"ASTRYX_CADDY_POC astryx=0.7.37 "
          f"components={components} theme=neutral-dark "
          f"clicks=1 caddy=2.11.9 modules={modules} "
          f"adapt=ok validate=ok bad=fail-closed "
          f"health=ok reverse_proxy=ok integrity="
          f"{len(INTEGRITY)} tarball_sha256=5b8cb7faf872")
    print("PASS astryx + caddy whole official POC")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
