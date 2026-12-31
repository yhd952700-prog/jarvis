"""a41 guard: stale-shape guards follow shipped surfaces (CI 52942131630).

workbox deps live in dependencies (not devDependencies); redis password
feeds via stdin config (no --requirepass argv); secondary chunk carries
the five-islands true-wired /v1/ paths, registered verbatim in every
guard that reads it; map mock honours the bounded read(size) shape.
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_workbox_deps_in_dependencies_not_dev():
    pkg = json.loads((ROOT / "frontend" / "package.json").read_text(
        encoding="utf-8"))
    for name in ("workbox-core", "workbox-expiration", "workbox-precaching",
                 "workbox-routing", "workbox-strategies"):
        assert name in pkg.get("dependencies", {}), name


def test_redis_password_via_stdin_not_argv():
    text = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "--requirepass" not in text
    assert "requirepass" in text and "redis-server -" in text


def test_secondary_v1_registration_consistent_across_guards():
    registered = []
    for name in ("test_draft_ui.py", "test_ui2_plugin_surface.py",
                 "test_ui2_push_subscription.py",
                 "test_pages35_migration.py"):
        src = (ROOT / "tests" / name).read_text(encoding="utf-8")
        assert '"/v1/" not in SECONDARY' not in src, name
        assert '"/v1/" not in secondary' not in src, name
        pairs = frozenset(re.findall(r'"(/v1/[^"]*)":\s*(\d+)', src))
        assert len(pairs) == 10, (name, pairs)
        registered.append(pairs)
    assert len(set(registered)) == 1, registered


def test_map_mock_bounded_read_shape():
    src = (ROOT / "tests" / "test_tools_connect_b_guards.py").read_text(
        encoding="utf-8")
    assert "def read(self, n=-1):" in src
