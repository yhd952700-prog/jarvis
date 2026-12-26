"""OpenClaw payload subset A negative tests (2026-12-26).

Subset mechanically adapted into sidecar, agent.step switch OFF.
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packaging"))
import dual_engine_payload as payload  # noqa: E402


def _rewrite(path, text):
    path.unlink()
    path.write_text(text)


def _copy_sidecar(tmp_path):
    dst = tmp_path / "sidecar"
    shutil.copytree(ROOT / "sidecar", dst)
    return dst


def test_subset_gate_clean_and_switch_off():
    assert payload.sidecar_import_problems(ROOT / "sidecar") == []
    assert payload.sidecar_static_problems(ROOT / "sidecar") == []
    assert "RUNTIME_WIRED = False" in (
        ROOT / "src/dual_engine/runtime.py").read_text()
    assert "export const RUNTIME_WIRED = false" in (
        ROOT / "sidecar/src/runtime/runtime-contract.ts").read_text()
    subset = list((ROOT / "sidecar/src/runtime/openclaw").rglob("*.ts"))
    assert len(subset) == 60
    for path in subset:
        text = path.read_text()
        assert 'from "@openclaw/' not in text
        assert 'from "' not in text or ".mjs\"" not in text


def test_bare_specifier_refused(tmp_path):
    sidecar = _copy_sidecar(tmp_path)
    target = sidecar / "src/runtime/openclaw/agent-core/agent-loop.ts"
    _rewrite(target, target.read_text() + '\nimport "evil-pkg";\n')
    assert any("evil-pkg" in p
               for p in payload.sidecar_import_problems(sidecar))


def test_async_hooks_only_named_file(tmp_path):
    sidecar = _copy_sidecar(tmp_path)
    target = sidecar / "src/runtime/openclaw/agent-core/agent-loop.ts"
    _rewrite(target,
        target.read_text()
        + '\nimport { AsyncLocalStorage } from "node:async_hooks";\n')
    assert any("async_hooks" in p
               for p in payload.sidecar_import_problems(sidecar))


def test_async_hooks_instrumentation_api_refused(tmp_path):
    sidecar = _copy_sidecar(tmp_path)
    target = (sidecar / "src/runtime/openclaw/agent-core"
              / "tool-execution-context.ts")
    _rewrite(target, target.read_text() + "\nconst x = createHook;\n")
    assert any("createHook" in p
               for p in payload.sidecar_import_problems(sidecar))


def test_unregistered_orphan_refused(tmp_path):
    sidecar = _copy_sidecar(tmp_path)
    orphan = sidecar / "src/runtime/openclaw/agent-core/orphan.ts"
    orphan.write_text("export const x = 1;\n")
    assert any("orphan.ts" in p
               for p in payload.sidecar_import_problems(sidecar))


def test_missing_relative_target_refused(tmp_path):
    sidecar = _copy_sidecar(tmp_path)
    target = sidecar / "src/runtime/openclaw/agent-core/agent-loop.ts"
    _rewrite(target, target.read_text() + '\nimport "./nope.ts";\n')
    assert any("nope" in p
               for p in payload.sidecar_import_problems(sidecar))
