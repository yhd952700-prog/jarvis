"""Guard: merge gate callers wired (Hughes 2026-12-30 backlog).

The gate body alone is decoration: CI (ci-watch public push path)
and the local pre-commit hook (CAS-adjacent commit path) must call
it, and staged mode must refuse a companion-less diff.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_ci_workflow_calls_merge_gate():
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "merge-gate:" in ci
    assert "scripts/merge_gate.py" in ci
    assert "pull_request.base.sha" in ci
    assert "github.event.before" in ci


def test_precommit_hook_calls_merge_gate_staged():
    hook = (ROOT / "scripts/pre-commit-lint.sh").read_text()
    assert "merge_gate.py" in hook
    assert "--staged" in hook


def test_staged_mode_refuses_dep_without_companions(tmp_path):
    from scripts.merge_gate import check_staged

    files = {"pyproject.toml": "[project]\ndependencies=[]\n",
             "uv.lock": "v1\n", "requirements.txt": "",
             "NOTICE.md": "n\n",
             "docs/compliance/sbom-cyclonedx.json": "{}\n"}
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=a",
                    "commit", "-qm", "base"], cwd=tmp_path, check=True)
    (tmp_path / "pyproject.toml").write_text(
        "[project]\ndependencies=['foo']\n")
    subprocess.run(["git", "add", "pyproject.toml"], cwd=tmp_path,
                   check=True)
    fails = check_staged(tmp_path)
    assert any(f.startswith("deps:") for f in fails), fails
