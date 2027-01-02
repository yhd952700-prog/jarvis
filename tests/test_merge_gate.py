"""Guard: merge gate five checks (Hughes 2026-12-30 backlog;
cluster40 claim-lint hard gate, doc-audit #200-#210)."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.merge_gate import check_diff  # noqa: E402


def _repo(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=a",
                    "commit", "-qm", "base"], cwd=tmp_path, check=True)
    return tmp_path


def _commit(repo, files, deletes=()):
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    for rel in deletes:
        (repo / rel).unlink()
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=a",
                    "commit", "-qm", "head"], cwd=repo, check=True)


BASE = {"src/mod.py": "X=1\n", "tests/test_mod.py": "def test_x():\n    assert True\n",
        "pyproject.toml": "[project]\ndependencies=[]\n", "uv.lock": "v1\n",
        "requirements.txt": "", "NOTICE.md": "n\n",
        "docs/compliance/sbom-cyclonedx.json": "{}\n",
        "compliance/LICENSE-INVENTORY.json": "{}\n",
        "scripts/check_docs_commands.py": "import sys; sys.exit(0)\n",
        "scripts/lint_audit_claims.py": "import sys; sys.exit(0)\n",
        "README.md": "hi\n"}


def test_clean_diff_passes(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"src/mod.py": "X=2\n"})
    assert check_diff(repo, "HEAD~1", "HEAD") == []


def test_collect_error_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"tests/test_mod.py": "import no_such_module_xyz\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("collect:") for f in fails), fails


def test_dep_without_companions_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"pyproject.toml": "[project]\ndependencies=['foo']\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("deps:") for f in fails), fails


def test_dep_with_companions_passes(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"pyproject.toml": "[project]\ndependencies=['foo']\n",
                   "uv.lock": "v2\n", "requirements.txt": "foo==1\n",
                   "NOTICE.md": "n foo MIT\n",
                   "docs/compliance/sbom-cyclonedx.json": '{"foo":1}\n',
                   "compliance/LICENSE-INVENTORY.json": '{"foo":1}\n'})
    assert check_diff(repo, "HEAD~1", "HEAD") == []


def test_delete_without_test_change_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {}, deletes=["src/mod.py"])
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("delete:") for f in fails), fails


def test_delete_with_stale_ref_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE, **{
        ".github/workflows/ci.yml": "run: pytest tests/test_mod.py\n"}))
    _commit(repo, {"tests/test_mod.py": "def test_y():\n    assert True\n"},
            deletes=["src/mod.py"])
    # workflow still references deleted-module test file path kept;
    # stale ref is to src.mod import added below in another test
    _commit(repo, {"tests/test_other.py": "from src.mod import X\n"})
    fails = check_diff(repo, "HEAD~2", "HEAD")
    assert any(f.startswith("delete:") for f in fails), fails


def test_docs_command_failure_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE, **{
        "scripts/check_docs_commands.py":
        "import sys; print('bad --flag'); sys.exit(1)\n"}))
    _commit(repo, {"README.md": "run --nope\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("docs:") for f in fails), fails


def test_claim_lint_failure_blocked(tmp_path):
    """Blocked-error record: a new un-caveated claim must be refused
    by the merge gate before push, not discovered by doc-audit CI."""
    repo = _repo(tmp_path, dict(BASE, **{
        "scripts/lint_audit_claims.py":
        "import sys; print('FAIL: 1 NEW un-caveated claim'); sys.exit(1)\n"}))
    _commit(repo, {"docs/guide.md": "HC-01 is tamper-proof.\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("claim:") for f in fails), fails


def test_claim_lint_pass_allows_markdown(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"docs/guide.md": "honest docs\n"})
    assert check_diff(repo, "HEAD~1", "HEAD") == []

def test_pyproject_non_dep_change_passes(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"pyproject.toml":
                   "[project]\ndependencies=[]\n"
                   "[tool.pytest.ini_options]\nmarkers=['x']\n"})
    assert check_diff(repo, "HEAD~1", "HEAD") == []

def test_poc_requirements_companions(tmp_path):
    files = dict(BASE)
    files["oss-registry.yaml"] = "x\n"
    repo = _repo(tmp_path, files)
    _commit(repo, {"packaging/ci-x-poc-requirements.txt": "a==1\n",
                   "NOTICE.md": "n x MIT\n",
                   "oss-registry.yaml": "y\n"})
    assert check_diff(repo, "HEAD~1", "HEAD") == []


def test_helper_only_diff_passes_collect(tmp_path):
    """CI 53246877687: helper-only diff (subprocess worker under
    tests/, python_files=test_*.py) collects zero tests, pytest
    rc5 -- merge gate must not refuse a clean helper."""
    repo = _repo(tmp_path, dict(BASE, **{
        "tests/_worker.py": "def main():\n    return 0\n"}))
    _commit(repo, {"tests/_worker.py": "def main():\n    return 1\n"})
    assert check_diff(repo, "HEAD~1", "HEAD") == []


def test_helper_import_error_still_blocked(tmp_path):
    """Helper rc5 pass is not a blanket pass: a helper that fails
    to import (pytest rc2) still refuses the merge."""
    repo = _repo(tmp_path, dict(BASE, **{
        "tests/_worker.py": "X = 1\n"}))
    _commit(repo, {"tests/_worker.py": "import no_such_module_xyz\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("collect:") for f in fails), fails


def test_test_module_collecting_zero_still_blocked(tmp_path):
    """rc5 is accepted only for helpers: a test_*.py collecting
    zero tests still refuses the merge."""
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"tests/test_mod.py": "X = 1\n"})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("collect:") for f in fails), fails
