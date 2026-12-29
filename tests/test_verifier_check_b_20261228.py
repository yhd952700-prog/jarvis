"""Verifier-check-b guards (2026-12-28).

Registration: docs/VERIFIER-CHECK-B-20261228.md
Scope: Verifier residual shapes -- shadow/encoded claimed-artifact
keys and garbage claimed types ignored beside a matching status,
encoded content criteria self-proving by output echo, filler/
entity/injection criteria keys echoing to SUCCESS, evil hooks
crashing verify()/artifact_currently_exists. Verifier-check
(content-only, empty/symlink, tampered success, shadow merge)
not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_verifier_check_b_")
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


def test_shadow_encoded_claimed_artifact_never_ignored():
    v = E.Verifier()
    for key in ("Written", "WRITTEN", "writt&#101;n", "writt%65n",
                "writtenㅤ", "ㅤwritten", "Path", "FILE",
                "fi&#108;e", "written=20", "ｗritten"):
        res = v.verify(_task({"status": "ok"}),
                       _result({key: MISSING, "status": "ok"}))
        assert res.result is E.VerifyResult.FAILED, key
        assert E.artifact_path_from_output({key: MISSING}) == MISSING, key
    # A shadow claim on a real file still proves.
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "out.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("data")
        res = v.verify(_task({"status": "ok"}),
                       _result({"Written": path, "status": "ok"}))
        assert res.result is E.VerifyResult.SUCCESS
        # Exact + shadow duplicates of one claim must agree.
        res = v.verify(_task({"status": "ok"}),
                       _result({"written": path, "Written": MISSING,
                                "status": "ok"}))
        assert res.result is E.VerifyResult.FAILED


def test_garbage_claimed_artifact_type_never_ignored():
    v = E.Verifier()
    for value in ([MISSING], {"p": MISSING}, 123, True):
        res = v.verify(_task({"status": "ok"}),
                       _result({"written": value, "status": "ok"}))
        assert res.result is E.VerifyResult.FAILED, value
        res = v.verify(_task({"written": value, "status": "ok"}),
                       _result({"status": "ok"}))
        assert res.result is E.VerifyResult.FAILED, value
    # Honest no-artifact markers keep verifying on other criteria.
    for value in (None, ""):
        res = v.verify(_task({"status": "ok"}),
                       _result({"written": value, "status": "ok"}))
        assert res.result is E.VerifyResult.SUCCESS, value


def test_encoded_content_criteria_never_self_proves():
    v = E.Verifier()
    for key in ("cont&#101;nt", "cont%65nt", "cont=65nt"):
        res = v.verify(_task(), _result({key: "hello"}), {key: "hello"})
        assert res.result is E.VerifyResult.FAILED, key
    # Encoded written criterion against a missing file fails too.
    res = v.verify(_task({"writt&#101;n": MISSING, "status": "ok"}),
                   _result({"status": "ok", "writt&#101;n": MISSING}))
    assert res.result is E.VerifyResult.FAILED
    # Encoded ordinary criterion reads the true field.
    res = v.verify(_task({"stat&#117;s": "ok"}), _result({"status": "ok"}))
    assert res.result is E.VerifyResult.SUCCESS


def test_invalid_criteria_keys_never_echo_success():
    v = E.Verifier()
    for key in ("staㅤtus", "alice&ampbob", "alice;bob", "alice|bob",
                "caf&eacute;"):
        res = v.verify(_task({key: "ok"}), _result({key: "ok"}))
        assert res.result is not E.VerifyResult.SUCCESS, key
        res = v.verify(_task({"status": "ok", key: "ok"}),
                       _result({"status": "ok", key: "ok"}))
        assert res.result is not E.VerifyResult.SUCCESS, key
    # Legitimate field spellings keep matching.
    for key in ("system.status", "llama3:8b", "AT&T", "café", "a=b"):
        res = v.verify(_task({key: "ok"}), _result({key: "ok"}))
        assert res.result is E.VerifyResult.SUCCESS, key


def test_evil_hooks_never_crash_verifier():
    v = E.Verifier()

    class Evil:
        def __bool__(self):
            raise RuntimeError("boom")

    class EvilStr(str):
        def __bool__(self):
            raise RuntimeError("boom")

    assert E.artifact_currently_exists(Evil()) is False
    assert E.artifact_currently_exists(EvilStr("x")) is False
    assert E.artifact_currently_exists(None) is None
    assert E.artifact_currently_exists("") is None

    class EvilResult:
        @property
        def success(self):
            raise RuntimeError("hook")

    res = v.verify(_task({"status": "ok"}), EvilResult())
    assert res.result is E.VerifyResult.FAILED
    res = v.verify(None, _result({"status": "ok"}))
    assert res.result is E.VerifyResult.FAILED
    res = v.verify(_task({"status": "ok"}), None)
    assert res.result is E.VerifyResult.FAILED
