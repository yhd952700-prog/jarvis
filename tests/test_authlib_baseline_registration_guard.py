"""Authlib baseline registration guard (deps-fix, 2026-12-31).

CI shard 1 flagged requirements authlib==1.9.5 against the Phase-0
enterprise baseline: authlib had become a direct core dependency
(src/common/pkce.py delegates PKCE S256 to authlib.oauth2.rfc7636)
without a guard registering it across every dependency surface.
This guard pins that registration in one place -- pyproject core
declaration, requirements pin, uv.lock version + direct edge,
CycloneDX SBOM component, NOTICE line, LICENSE-INVENTORY entry and
oss-registry entry must all agree. Removing any surface goes red;
no assertion here may be relaxed to make a drift pass.
"""
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _requirements_pin():
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        m = re.match(r"^authlib==([^\s\\;]+)", line)
        if m:
            return m.group(1)
    return None


def test_authlib_in_core_dependencies():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    core = data["project"]["dependencies"]
    assert any(d.lower().startswith("authlib") for d in core), \
        "authlib missing from core [project] dependencies"


def test_authlib_pin_matches_uv_lock_and_direct_edge():
    pin = _requirements_pin()
    assert pin, "authlib pin missing from requirements.txt"
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    packages = {p["name"]: p for p in lock["package"]}
    assert packages["authlib"]["version"] == pin, \
        f"uv.lock authlib {packages['authlib']['version']} != pin {pin}"
    direct = {d["name"] for d in packages["jarvis-ai-os"].get("dependencies", [])}
    assert "authlib" in direct, "authlib not a direct edge in uv.lock"


def test_authlib_registered_in_sbom_notice_inventory_registry():
    pin = _requirements_pin()
    assert pin, "authlib pin missing from requirements.txt"
    sbom = {c["name"].lower(): c.get("version") for c in json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    ).get("components", [])}
    assert sbom.get("authlib") == pin, \
        f"SBOM authlib {sbom.get('authlib')} != pin {pin}"
    assert f"authlib {pin} (BSD-3-Clause)" in (ROOT / "NOTICE.md").read_text()
    inventory = json.loads(
        (ROOT / "compliance/LICENSE-INVENTORY.json").read_text())
    entry = [i for i in inventory["items"] if i["name"] == "authlib"]
    assert entry == [{
        "license": "BSD-3-Clause",
        "name": "authlib",
        "registered": True,
        "risk": "low",
        "version": pin,
    }], f"LICENSE-INVENTORY authlib entry drifted: {entry}"
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert re.search(r"(?m)^  - name: authlib$", registry), \
        "authlib missing from oss-registry.yaml"
