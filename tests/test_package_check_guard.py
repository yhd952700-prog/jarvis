"""package-check guard: run_package gate/inputs fail closed.

Probe-proven: dry_run=False + allow_real="false" (truthy string) passed
the real-package gate, skip_release_page="false" added the skip args,
version/commit rode unjudged into the ps1 args / git worktree add
(version also builds the staging path in __main__, so ../../ escapes
and cleanup_staging would rmtree the escaped dir), staging_root equal
to the repo or / reached prepare_staging (cleanup deletes it), and a
symlinked package-frozen.ps1 executed its outside target.
"""
from pathlib import Path

import pytest

import src.selfupgrade.package as pkg


@pytest.fixture()
def harness(tmp_path, monkeypatch):
    calls = {"prepare": [], "run": []}
    staging = tmp_path / "staging-tree"
    script = staging / "scripts" / "release" / "package-frozen.ps1"
    script.parent.mkdir(parents=True)
    script.write_text("x", encoding="utf-8")

    def fake_prepare(repo, commit, lock, staging_root):
        calls["prepare"].append((repo, commit, staging_root))
        return staging

    class Proc:
        returncode = 7

    def fake_run(args, **kw):
        calls["run"].append(args)
        return Proc()

    monkeypatch.setattr(pkg, "prepare_staging", fake_prepare)
    monkeypatch.setattr(pkg, "resolve_pwsh", lambda: "pwsh")
    monkeypatch.setattr(pkg, "resolve_python", lambda: "python")
    monkeypatch.setattr(pkg.subprocess, "run", fake_run)
    return tmp_path, calls


def _call(tmp_path, **over):
    kw = dict(
        repo=tmp_path / "repo",
        version="2.0.0",
        out_root=tmp_path / "out",
        staging_root=tmp_path / "staging",
    )
    kw.update(over)
    return pkg.run_package(**kw)


def test_falsey_string_flags_never_open_real_gate(harness):
    tmp_path, calls = harness
    for over in (
        dict(dry_run=False, allow_real="false"),
        dict(dry_run=0, allow_real="false"),
        dict(dry_run=False, allow_real=1),
        dict(dry_run="false", allow_real=False),
        dict(skip_release_page="false"),
        dict(skip_release_page=1),
    ):
        with pytest.raises(RuntimeError):
            _call(tmp_path, **over)
    assert calls["prepare"] == [] and calls["run"] == []


def test_version_and_commit_judged(harness):
    tmp_path, calls = harness
    for version in ("../../evil", "-DryRun", "2.0\nx", "my pin is 1234",
                    "", "a b", "a/b", None, ["2.0"]):
        with pytest.raises(RuntimeError):
            _call(tmp_path, version=version)
    for commit in ("--force", "-h", "../../HEAD", "a..b", "HEAD@{1}",
                   "a b", "", None, ["HEAD"]):
        with pytest.raises(RuntimeError):
            _call(tmp_path, commit=commit)
    assert calls["prepare"] == [] and calls["run"] == []


def test_dangerous_roots_refused(harness):
    tmp_path, calls = harness
    repo = tmp_path / "repo"
    for over in (
        dict(staging_root=repo),
        dict(staging_root=tmp_path),
        dict(staging_root=repo / "staging"),
        dict(staging_root=Path("/")),
        dict(out_root=tmp_path / "staging"),
        dict(out_root=tmp_path / "staging" / "out"),
        dict(out_root=repo),
    ):
        with pytest.raises(RuntimeError):
            _call(tmp_path, **over)
    assert calls["prepare"] == [] and calls["run"] == []


def test_symlink_or_missing_script_refused(harness, tmp_path, monkeypatch):
    _, calls = harness
    outside = tmp_path / "outside.ps1"
    outside.write_text("evil", encoding="utf-8")

    def link_prepare(repo, commit, lock, staging_root):
        staging = tmp_path / "link-tree"
        script = staging / "scripts" / "release" / "package-frozen.ps1"
        script.parent.mkdir(parents=True, exist_ok=True)
        if script.exists() or script.is_symlink():
            script.unlink()
        script.symlink_to(outside)
        return staging

    monkeypatch.setattr(pkg, "prepare_staging", link_prepare)
    with pytest.raises(RuntimeError):
        _call(tmp_path)
    assert calls["run"] == []

    def bare_prepare(repo, commit, lock, staging_root):
        staging = tmp_path / "bare-tree"
        staging.mkdir(exist_ok=True)
        return staging

    monkeypatch.setattr(pkg, "prepare_staging", bare_prepare)
    with pytest.raises(RuntimeError):
        _call(tmp_path)
    assert calls["run"] == []


def test_legit_dry_run_and_real_gate(harness):
    tmp_path, calls = harness
    assert _call(tmp_path, version="2.0.0-rc.1+build",
                 commit="feature/x", skip_release_page=False) == 7
    args = calls["run"][-1]
    assert "-DryRun" in args and "-SkipReleasePage" not in args
    assert _call(tmp_path, commit="a" * 40, dry_run=False,
                 allow_real=True) == 7
    assert "-DryRun" not in calls["run"][-1]
    with pytest.raises(RuntimeError):
        _call(tmp_path, dry_run=False, allow_real=False)
