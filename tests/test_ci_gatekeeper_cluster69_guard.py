"""Gatekeeper cluster69: companion gate covers every ecosystem.

The merge gate only knew pyproject/requirements, so an npm/go/
cargo/maven/composer/nuget/gradle/bundler/swift/Dockerfile/compose
manifest could change with no lock, license registry, NOTICE or
SBOM companion and merge clean. Deletes outside src/*.py needed
no test companion. Verdicts were not counted anywhere.

Now: any manifest change requires registry+NOTICE+SBOM (plus its
lock where one exists in tree); guarded deletes require a tests/
change; every verdict can append to a tally JSONL so blocked and
allowed batches are counted in public. Danger JS (MIT) mirrors
the rule on PRs via dangerfile.js; pre-commit (MIT) runs the same
gate locally via .pre-commit-config.yaml local hooks; CODEOWNERS
names the sensitive surfaces. Configuration only -- no new engine.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.merge_gate import _is_manifest, _tally, check_diff  # noqa: E402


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


BASE = {
    "sdk/js/package.json": "{}\n",
    "sdk/js/package-lock.json": "{}\n",
    "NOTICE.md": "n\n",
    "docs/compliance/sbom-cyclonedx.json": "{}\n",
    "compliance/LICENSE-INVENTORY.json": "{}\n",
    "scripts/lint_audit_claims.py": "import sys; sys.exit(0)\n",
    "tests/test_x.py": "def test_x():\n    assert True\n",
}


def test_manifest_basenames_all_ecosystems():
    for path in ["pyproject.toml", "frontend/package.json",
                 "go-engine/go.mod", "sdk/rust/Cargo.toml",
                 "sdk/java/pom.xml", "sdk/php/composer.json",
                 "sdk/cs/JarvisSdk.csproj", "sdk/kt/build.gradle.kts",
                 "sdk/rb/jarvis-sdk.gemspec", "sdk/sw/Package.swift",
                 "Dockerfile", "docker-compose.prod.yml",
                 "infra/redis/docker-compose.yml",
                 "packaging/ci-bandit-requirements.txt"]:
        assert _is_manifest(path), path
    assert not _is_manifest("src/app.py")
    assert not _is_manifest("docs/guide.md")


def test_npm_manifest_without_companions_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {"sdk/js/package.json": '{"a":1}\n'})
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("deps:") for f in fails), fails


def test_npm_manifest_with_companions_passes(tmp_path):
    repo = _repo(tmp_path, dict(BASE))
    _commit(repo, {
        "sdk/js/package.json": '{"a":1}\n',
        "sdk/js/package-lock.json": '{"a":1}\n',
        "NOTICE.md": "n2\n",
        "docs/compliance/sbom-cyclonedx.json": '{"a":1}\n',
        "compliance/LICENSE-INVENTORY.json": '{"a":1}\n',
    })
    assert check_diff(repo, "HEAD~1", "HEAD") == []


def test_delete_workflow_without_test_change_blocked(tmp_path):
    repo = _repo(tmp_path, dict(BASE, **{
        ".github/workflows/ci.yml": "name: CI\n"}))
    _commit(repo, {}, deletes=[".github/workflows/ci.yml"])
    fails = check_diff(repo, "HEAD~1", "HEAD")
    assert any(f.startswith("delete:") for f in fails), fails


def test_tally_counts_blocked_and_allowed(tmp_path):
    tally = tmp_path / "tally.jsonl"
    assert _tally(tally, False, ["deps: x"], "a", "b") == [0, 1]
    assert _tally(tally, True, [], "b", "c") == [1, 1]
    lines = tally.read_text().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["allowed"] is False


def test_mature_oss_config_present():
    danger = (ROOT / "dangerfile.js").read_text()
    assert "LICENSE-INVENTORY" in danger
    assert "sbom-cyclonedx" in danger
    precommit = (ROOT / ".pre-commit-config.yaml").read_text()
    assert "merge_gate.py --staged" in precommit
    owners = (ROOT / ".github" / "CODEOWNERS").read_text()
    assert "@yhd952700-prog" in owners
    assert "merge_gate.py" in owners


def test_prepush_checklist_eight_steps():
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepush_full_test.py"),
         "--list"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0
    assert r.stdout.split() == [
        "collection", "flake8", "wf-refs", "visual", "compose",
        "claim", "deps", "sbom"]


def test_prepush_compose_bans_legacy_pids_limit(tmp_path):
    # Deployed #106/#107 recurrence: legacy pids_limit beside (or
    # without) deploy limits must fail the pre-push compose step;
    # deploy.resources.limits.pids is the single authority.
    sys.path.insert(0, str(ROOT / "scripts"))
    import prepush_full_test as gate
    (tmp_path / "docker-compose.yml").write_text(
        "services:\n  app:\n    image: x\n    pids_limit: 1024\n")
    ok, detail = gate.step_compose(tmp_path)
    assert not ok and "pids_limit" in detail
    (tmp_path / "docker-compose.yml").write_text(
        "services:\n  app:\n    image: x\n    deploy:\n"
        "      resources:\n        limits:\n          pids: 1024\n")
    ok, detail = gate.step_compose(tmp_path)
    assert ok, detail
