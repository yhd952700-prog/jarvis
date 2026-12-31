"""Orphan guard: vendor host lists stay in sync (2026-12-30).

The old sync tests (tests/test_vendor_presets.py and
tests/ai/test_net_guard_smart.py) were deleted while src comments
still pointed at them, so nothing guarded the three lists:
net_guard.TRUSTED_VENDOR_HOSTS, model_config._VENDOR_BY_HOST and
vendor_presets._PROVIDER_PRESETS base_url hosts.  AST-only, no
imports, so it runs without the sidecar or provider deps.
"""
import ast
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def _assign(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            value = node.value
            if isinstance(value, ast.Call) and len(value.args) == 1:
                value = value.args[0]
            return ast.literal_eval(value)
    raise AssertionError(f"{name} not found in {path}")


def _vendor_by_host():
    return _assign("src/ai/model_config.py", "_VENDOR_BY_HOST")


def test_trusted_vendor_hosts_have_display_mapping():
    trusted = _assign("src/ai/net_guard.py", "TRUSTED_VENDOR_HOSTS")
    # frozenset({...}) literal_eval gives the inner set via call unwrap
    if not isinstance(trusted, (set, frozenset)):
        raise AssertionError("TRUSTED_VENDOR_HOSTS shape changed")
    missing = sorted(set(trusted) - set(_vendor_by_host()))
    assert missing == [], missing


def test_preset_https_hosts_have_display_mapping():
    presets = _assign("src/ai/vendor_presets.py", "_PROVIDER_PRESETS")
    hosts = set()
    for preset in presets.values():
        url = preset.get("base_url")
        if url and url.startswith("https://"):
            hosts.add(urlparse(url).hostname)
    missing = sorted(hosts - set(_vendor_by_host()))
    assert missing == [], missing


def test_no_orphan_sync_test_references():
    for path in ("src/ai/model_config.py", "src/ai/vendor_presets.py"):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert "test_vendor_presets.py" not in text, path
        assert "test_net_guard_smart.py" not in text, path
