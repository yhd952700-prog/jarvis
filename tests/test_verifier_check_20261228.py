"""Verifier-check guards (2026-12-28).

Registration: docs/VERIFIER-CHECK-20261228.md
Scope: Verifier residual shapes -- content-only criteria with no
artifact, empty/symlink claimed files, tampered success/error
fields, shadow-duplicate criteria merge. Execution-check-b
(values_match/criteria/output/artifact directory) not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_verifier_check_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import src.kernels.execution as E  # noqa: E402

SECRET = "sk-" + "A" * 40


def _task(expected=None):
    return E.Task(id="t1", goal_id="g1", name="n", description="d",
                  capability_id="file.read",
                  expected_outputs=expected or {})


def _result(output=None, success=True):
    return E.ActionResult(action_id="a1", success=success, output=output)


def test_content_only_criteria_without_artifact_never_success():
    v = E.Verifier()
    # Zero criteria actually checked must not read SUCCESS/1.0.
    res = v.verify(_task(), _result({"x": 1}), {"content": "hello"})
    assert res.result is E.VerifyResult.FAILED
    assert res.score == 0.0
    assert res.replan_required is True
    # Shadow spelling of the reserved key is the same criterion.
    res = v.verify(_task(), _result({"x": 1}), {"Content": "hello"})
    assert res.result is E.VerifyResult.FAILED
    # Content proven against a claimed real file still succeeds.
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "out.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("hello")
        res = v.verify(_task(), _result({"written": path}),
                       {"content": "hello"})
        assert res.result is E.VerifyResult.SUCCESS
        assert res.score == 1.0


def test_empty_or_symlink_claimed_file_never_proves_write():
    v = E.Verifier()
    with tempfile.TemporaryDirectory() as directory:
        empty = os.path.join(directory, "empty.txt")
        open(empty, "w").close()
        res = v.verify(_task({"written": empty}), _result({"written": empty}))
        assert res.result is E.VerifyResult.FAILED
        assert E.artifact_currently_exists(empty) is False
        real = os.path.join(directory, "real.txt")
        with open(real, "w", encoding="utf-8") as fh:
            fh.write("data")
        link = os.path.join(directory, "link.txt")
        os.symlink(real, link)
        res = v.verify(_task({"written": link}), _result({"written": link}))
        assert res.result is E.VerifyResult.FAILED
        assert E.artifact_currently_exists(link) is False
        # A real non-empty file still verifies both ways.
        res = v.verify(_task({"written": real}), _result({"written": real}))
        assert res.result is E.VerifyResult.SUCCESS
        assert E.artifact_currently_exists(real) is True


def test_tampered_success_and_error_never_forge_or_crash():
    v = E.Verifier()
    for forged in ("false", "true", 1, [True], {"ok": True}):
        result = _result({"status": "ok"})
        result.success = forged  # tampered after construction
        res = v.verify(_task({"status": "ok"}), result)
        assert res.result is E.VerifyResult.FAILED, forged
        assert res.score == 0.0

    class Evil:
        def __str__(self):
            raise RuntimeError("boom")

    for error in (Evil(), {"x": SECRET}, SECRET, "x" * 100000):
        result = _result({}, success=False)
        result.error = error
        res = v.verify(_task(), result)  # never crashes
        assert res.result is E.VerifyResult.FAILED
        assert SECRET not in res.feedback
        assert len(res.feedback) <= 2100
    # Honest failure text still shows.
    result = _result({}, success=False)
    result.error = "disk full"
    assert "disk full" in v.verify(_task(), result).feedback


def test_shadow_criteria_merge_task_overrides_goal_once():
    v = E.Verifier()
    # Task spelling overrides the goal shadow key: one criterion,
    # not two contradictory rows diluting the score.
    res = v.verify(_task({"status": "ok"}), _result({"status": "ok"}),
                   {"Status": "bad"})
    assert res.result is E.VerifyResult.SUCCESS
    assert res.score == 1.0
    res = v.verify(_task({"Status": "ok"}),
                   _result({"status": "ok", "Status": "ok"}),
                   {"status": "bad"})
    assert res.result is E.VerifyResult.SUCCESS
    # Reserved write keys canonicalise the same way.
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "out.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("hello")
        res = v.verify(_task({"Written": path, "Content": "hello"}),
                       _result({"written": path}))
        assert res.result is E.VerifyResult.SUCCESS
