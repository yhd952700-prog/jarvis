"""Guard: merge gate children are bounded and fail closed with a verdict.

cluster40 added the claim-lint check with a bare subprocess.run (no
timeout), turning the A23/A24 subprocess-timeout guards red on head.
Worse, every merge_gate child that did carry a timeout raised
TimeoutExpired uncaught: a hung git/pytest/lint crashed the gate with
a traceback instead of refusing the merge, and a failed/timed-out
git diff or grep read as an empty diff / no stale references
(fail-open). Children now read rc124/127 with a reason, and git
diff/grep failures refuse.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import merge_gate  # noqa: E402


def _timeout(argv, **kw):
    raise subprocess.TimeoutExpired(argv, kw.get("timeout", 1),
                                    output=b"partial\n")


def test_claim_lint_timeout_refuses_not_crashes(tmp_path, monkeypatch):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "lint_audit_claims.py").write_text("x=1\n")
    real_git = merge_gate._git
    monkeypatch.setattr(merge_gate, "_git", lambda repo, *a: subprocess.CompletedProcess(a, 0, stdout="M\tREADME.md\n", stderr=""))
    monkeypatch.setattr(merge_gate.subprocess, "run", _timeout)
    fails = merge_gate.check_diff(tmp_path, "HEAD~1", "HEAD")
    assert any(f.startswith("claim:") and "timed out" in f for f in fails), fails
    monkeypatch.setattr(merge_gate, "_git", real_git)


def test_git_diff_timeout_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(merge_gate.subprocess, "run", _timeout)
    fails = merge_gate.check_diff(tmp_path, "HEAD~1", "HEAD")
    assert fails and fails[0].startswith("git: diff"), fails
    fails = merge_gate.check_staged(tmp_path)
    assert fails and fails[0].startswith("git: diff --cached"), fails


def test_git_grep_error_is_not_no_stale_refs(tmp_path, monkeypatch):
    def fake_git(repo, *args):
        if args[:1] == ("diff",):
            return subprocess.CompletedProcess(
                args, 0, stdout="D\tsrc/mod.py\nM\ttests/test_mod.py\n",
                stderr="")
        return subprocess.CompletedProcess(args, 124, stdout="",
                                           stderr="timed out after 120s: git")
    monkeypatch.setattr(merge_gate, "_git", fake_git)
    fails = merge_gate.check_diff(tmp_path, "HEAD~1", "HEAD")
    assert any("git grep" in f and "rc=124" in f for f in fails), fails


def test_spawn_failure_reads_127():
    r = merge_gate._run(["/no/such/binary-xyz"], None, 5)
    assert r.returncode == 127 and "spawn failed" in r.stderr
