"""PWA shell SW: Workbox is the sole caching authority (V3-advance D/A).

The hand-written ui2-workbench/sw.js never got registered (only the
/push/ worker was), so install/offline shell was a dead surface. Now:
frontend/src/sw.ts (Workbox 7.4.1, MIT) builds via vite.sw.config.ts
into ui2-workbench/sw.js, and the author source registers /ui2/sw.js
scope /ui2/ with silent degradation (sandbox SecurityError / 404 in
preview hosts). Policy guards: /v1 NetworkOnly every method, shell
precache with content-hash revisions, navigation fallback, outdated
cache cleanup, single-file build strips the registration.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SW_SRC = (ROOT / "frontend" / "src" / "sw.ts").read_text(encoding="utf-8")
SW_BUILT = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
INDEX_SRC = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
INDEX_COPY = (ROOT / "ui2-workbench" / "index.html").read_text(
    encoding="utf-8")
PKG = json.loads((ROOT / "frontend" / "package.json").read_text(
    encoding="utf-8"))


def test_workbox_deps_pinned_and_build_script():
    # workbox 已由 devDependencies 迁 dependencies（随包面），两处合并判
    deps = {**PKG.get("devDependencies", {}), **PKG.get("dependencies", {})}
    for name in ("workbox-core", "workbox-expiration",
                 "workbox-precaching", "workbox-routing",
                 "workbox-strategies"):
        assert deps[name].lstrip("^~") == "7.4.1", name
    assert PKG["scripts"]["build:sw"] == \
        "vite build --config vite.sw.config.ts"


def test_sw_source_policy():
    # Workbox strategies are the authority; no hand-rolled cache logic.
    for hook in ("precacheAndRoute", "cleanupOutdatedCaches",
                 "createHandlerBoundToURL", "NavigationRoute",
                 "NetworkOnly", "StaleWhileRevalidate",
                 "ExpirationPlugin", "clientsClaim"):
        assert hook in SW_SRC, hook
    assert "caches.open" not in SW_SRC
    assert "addEventListener(\"fetch\"" not in SW_SRC
    # API never cached, every method.
    assert 'url.pathname.startsWith("/v1/")' in SW_SRC
    for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        assert f'"{method}"' in SW_SRC
    assert 'createHandlerBoundToURL("/ui2/index.html")' in SW_SRC


def test_built_sw_is_workbox_artifact_with_shell_precache():
    assert SW_BUILT.startswith("/* JARVIS workbench SW")
    assert "Workbox 7.4.1" in SW_BUILT.splitlines()[0]
    assert "workbox:core:" in SW_BUILT
    for url in ("/ui2/", "/ui2/index.html", "/ui2/manifest.webmanifest",
                "/ui2/icons/icon-192.png", "/ui2/icons/icon-512.png"):
        assert url in SW_BUILT, url
    # Revision for the shell equals the current author-source hash:
    # a stale built sw.js (index edited, build:sw not re-run) fails.
    rev = hashlib.sha256(
        (ROOT / "ui2-clean" / "index.html").read_bytes()
    ).hexdigest()[:16]
    assert rev in SW_BUILT, "sw.js stale: run npm run build:sw"
    # Retired hand-written cache name is gone.
    assert "jarvis-ui2-shell-v3" not in SW_BUILT


def test_author_source_registers_shell_sw_silently():
    reg = ('navigator.serviceWorker.register("/ui2/sw.js",'
           '{scope:"/ui2/"}).catch(function(){})')
    assert INDEX_SRC.count(reg) == 1
    # Runtime copy is the synced twin, never hand-edited apart.
    assert INDEX_COPY == INDEX_SRC
    # Push registration stays on its own /push/ scope.
    assert 'register("/v1/push/sw.js",{scope:"/push/"})' in INDEX_SRC


def test_single_file_build_strips_registration():
    # build-single-file.py regex must keep matching the registration
    # shape so the standalone file never registers a missing SW.
    stripped = re.sub(
        r'<script>if\("serviceWorker" in navigator\)\{.*?\}</script>',
        "", INDEX_SRC, flags=re.S)
    assert "/ui2/sw.js" not in stripped
