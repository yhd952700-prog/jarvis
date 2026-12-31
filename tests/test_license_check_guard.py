"""License-check 2026-12-26 guard: shipped lock has no UNREGISTERED licenses.

The 24 graphifyy transitive packages (networkx + 23 tree-sitter grammars)
were in requirements.txt / LICENSE-INVENTORY as UNREGISTERED/unknown while
graphifyy is bundled in the release lock. PyPI metadata for the pinned
versions was measured 2026-12-26; this guard pins the registrations so the
unknown-license surface cannot silently return.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED = {
    "networkx": "BSD-3-Clause",
    "tree-sitter-bash": "MIT",
    "tree-sitter-c": "MIT",
    "tree-sitter-c-sharp": "MIT",
    "tree-sitter-cpp": "MIT",
    "tree-sitter-elixir": "Apache-2.0",
    "tree-sitter-fortran": "MIT",
    "tree-sitter-go": "MIT",
    "tree-sitter-groovy": "MIT",
    "tree-sitter-java": "MIT",
    "tree-sitter-json": "MIT",
    "tree-sitter-julia": "MIT",
    "tree-sitter-kotlin": "MIT",
    "tree-sitter-lua": "MIT",
    "tree-sitter-objc": "MIT",
    "tree-sitter-php": "MIT",
    "tree-sitter-powershell": "MIT",
    "tree-sitter-python": "MIT",
    "tree-sitter-ruby": "MIT",
    "tree-sitter-rust": "MIT",
    "tree-sitter-scala": "MIT",
    "tree-sitter-swift": "MIT",
    "tree-sitter-verilog": "MIT",
    "tree-sitter-zig": "MIT",
}


def test_no_unregistered_licenses_in_inventory():
    inventory = json.loads(
        (REPO_ROOT / "compliance" / "LICENSE-INVENTORY.json").read_text(encoding="utf-8")
    )
    assert inventory["unregistered"] == [], inventory["unregistered"]
    assert all(item["registered"] for item in inventory["items"])


def test_graphifyy_transitives_registered_with_measured_licenses():
    registry = yaml.safe_load((REPO_ROOT / "oss-registry.yaml").read_text(encoding="utf-8"))
    by_name = {c["name"]: c for c in registry["components"]}
    for name, license_id in EXPECTED.items():
        assert name in by_name, f"{name} not registered in oss-registry.yaml"
        assert by_name[name]["license"] == license_id, name
        assert by_name[name]["risk"] == "low", name
