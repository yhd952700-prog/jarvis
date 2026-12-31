"""other a38 guard: registry/test companion drift (FAILED303 batch).

- langfuse/tomlkit were truly wired 2026-12-30 (registry used: yes,
  src/common/langfuse_status.py / toml_edit.py) but the oss-registry
  meta-guards still asserted the pre-wiring state.
- drive_console polls Browser.dom_text; the ci_h fake lacked it.
- json_schema_check.py / policy_value.py mention dual_engine, so the
  contract-parity caller enumeration requires both in the contract
  workflow push+PR trigger paths.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_oss_meta_guards_match_registry_used_yes():
    registry = _read("oss-registry.yaml")
    for name in ("langfuse", "tomlkit"):
        block = re.search(
            rf"^  - name: {name}\n(?:.*\n)*?    used: \"(\w+)\"",
            registry, re.M)
        assert block and block.group(1) == "yes", name
    test = _read("tests/test_oss_registry_used_field.py")
    assert 'assert "langfuse" in roots' in test
    assert 'assert "tomlkit" not in names' in test
    assert '{"tomlkit", "qtpy", "objc"}' not in test


def test_ci_h_fake_browser_has_dom_text():
    tree = ast.parse(_read("tests/test_ci_h_fix2_20261221.py"))
    fake = next(node for node in tree.body
                if isinstance(node, ast.ClassDef)
                and node.name == "_FakeBrowser")
    methods = {node.name for node in fake.body
               if isinstance(node, ast.FunctionDef)}
    assert "dom_text" in methods
    script = _read("scripts/verify_deployed_product_closure.py")
    assert "browser.dom_text(" in script


def test_contract_workflow_triggers_on_new_callers():
    workflow = _read(".github/workflows/dual-engine-contract.yml")
    for surface in ("src/common/json_schema_check.py",
                    "src/common/policy_value.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
        assert "dual_engine" in _read(surface)
