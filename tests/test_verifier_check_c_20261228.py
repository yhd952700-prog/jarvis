"""Verifier-check-c guards (2026-12-28).

Registration: docs/VERIFIER-CHECK-C-20261228.md
Scope: Verifier residual shapes -- namespace/leet/wrapped
claimed-artifact and content keys ignored beside a matching
status, only the first of several claimed artifacts checked,
shadow-duplicate output keys contradicting the exact key
ignored, evil str output keys matching by hash/eq. Verifier
first batch/b (exact/shadow/encoded claimed, content-only,
empty/symlink, tampered success, invalid criteria keys)
not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_verifier_check_c_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import src.kernels.execution as E  # noqa: E402

MISSING = os.path.join(_TMP, "nope.txt")


def _task(expected=None):
    return E.Task(id="t1", goal_id="g1", name="n", description="d",
                  capability_id="file.read",
                  expected_outputs=expected or {})


def _result(output=None, success=True):
    return E.ActionResult(action_id="a1", success=success, output=output)


def _real(name="out.txt", text="data"):
    path = os.path.join(_TMP, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def test_namespace_leet_claimed_artifact_never_ignored():
    v = E.Verifier()
    for key in ("account:written", "human密written", "【written】",
                "writt3n", "wr1tten", "w.ritten", "written。",
                "written#", "@written", "written:",
                "account:path", "tenant:file", "【path】",
                "p4th", "f1le", "teacher account:written"):
        res = v.verify(_task({"status": "ok"}),
                       _result({key: MISSING, "status": "ok"}))
        assert res.result is E.VerifyResult.FAILED, key
        assert E.artifact_path_from_output({key: MISSING}) == MISSING, key
    # A namespace/leet claim on a real file still proves.
    real = _real()
    for key in ("account:written", "writt3n", "【written】"):
        res = v.verify(_task({"status": "ok"}),
                       _result({key: real, "status": "ok"}))
        assert res.result is E.VerifyResult.SUCCESS, key
    # Ordinary namespace/dotted fields keep matching.
    for key in ("read:docs", "llama3:8b", "system.status",
                "token_count", "author"):
        res = v.verify(_task({key: "ok"}), _result({key: "ok"}))
        assert res.result is E.VerifyResult.SUCCESS, key


def test_leet_namespace_content_criteria_never_self_proves():
    v = E.Verifier()
    for key in ("c0ntent", "c.ontent", "content。",
                "account:content", "human密content", "【content】"):
        res = v.verify(_task(), _result({key: "hello"}), {key: "hello"})
        assert res.result is E.VerifyResult.FAILED, key
    # Leet content against a real claimed file reads back true.
    real = _real()
    res = v.verify(_task({"c0ntent": "data", "writt3n": real}),
                   _result({"writt3n": real}))
    assert res.result is E.VerifyResult.SUCCESS
    res = v.verify(_task({"c0ntent": "other", "writt3n": real}),
                   _result({"writt3n": real}))
    assert res.result is E.VerifyResult.FAILED


def test_every_claimed_artifact_must_prove():
    v = E.Verifier()
    real = _real()
    other = _real("other.txt", "other")
    # A second claimed artifact missing beside a real first
    # claim (either order, any alias) never verifies.
    for output in ({"written": real, "path": MISSING, "status": "ok"},
                   {"path": MISSING, "written": real, "status": "ok"},
                   {"written": real, "file": MISSING, "status": "ok"},
                   {"written": real, "account:path": MISSING,
                    "status": "ok"}):
        res = v.verify(_task({"status": "ok"}), _result(output))
        assert res.result is E.VerifyResult.FAILED, output
    # Expected aliases echoed back are claims too.
    res = v.verify(
        _task({"written": real, "path": MISSING, "status": "ok"}),
        _result({"written": real, "path": MISSING, "status": "ok"}))
    assert res.result is E.VerifyResult.FAILED
    # Content must match every claimed alias file.
    res = v.verify(_task({"content": "data"}),
                   _result({"written": real, "path": other}))
    assert res.result is E.VerifyResult.FAILED
    res = v.verify(_task({"content": "data"}),
                   _result({"written": real, "path": real}))
    assert res.result is E.VerifyResult.SUCCESS


def test_shadow_duplicate_output_never_contradicts_exact():
    v = E.Verifier()
    for key in ("Status", "STATUS", "stat&#117;s", "st4tus",
                "【status】", "account:status", "status。"):
        res = v.verify(_task({"status": "ok"}),
                       _result({"status": "ok", key: "bad"}))
        assert res.result is not E.VerifyResult.SUCCESS, key
    # Agreeing shadow duplicates and ordinary fields keep.
    res = v.verify(_task({"status": "ok", "token_count": 5}),
                   _result({"status": "ok", "Status": "ok",
                            "token_count": 5, "author": "alice"}))
    assert res.result is E.VerifyResult.SUCCESS

    class EvilStr(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("status")

    res = v.verify(_task({"status": "ok"}),
                   _result({EvilStr("status"): "ok"}))
    assert res.result is not E.VerifyResult.SUCCESS
