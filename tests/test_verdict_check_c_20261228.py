from src.common.verdict_value import (
    judged_verdict_envelope, judged_verdict_method,
    judged_verdict_refusal, judged_verdict_space)


def test_method_container_hooks_never_run():
    ran = []
    class Evil:
        def __iter__(self):
            ran.append(1)
            return iter(["verify"])
    class EvilList(list):
        def __iter__(self):
            ran.append(1)
            return iter(["verify"])
    assert judged_verdict_method("verify", Evil()) is None
    assert judged_verdict_method("verify", EvilList()) is None
    assert judged_verdict_method("verify", (m for m in ["verify"])) is None
    assert judged_verdict_method("verify", ["verify"]) == "verify"
    assert judged_verdict_method("verify", ("verify",)) == "verify"
    assert ran == []


def test_envelope_ok_must_be_exact_bool():
    assert judged_verdict_envelope({"ok": 1, "result": 2}) is None
    assert judged_verdict_envelope({"ok": "true", "result": 2}) is None
    assert judged_verdict_envelope({"ok": True, "result": 2}) == {
        "ok": True, "result": 2}
    assert judged_verdict_envelope({"ok": False, "error": {}}) is not None


def test_refusal_invisible_bidi_never_ride():
    assert judged_verdict_refusal(
        "VerificationVerdictCoreError: bad\u202eevil") is None
    assert judged_verdict_refusal(
        "VerificationVerdictCoreError[bad\u200b]: x") is None
    assert judged_verdict_refusal(
        "VerificationVerdictCoreError[why]: café ★") == ("why", "café ★")


def test_space_reserved_placeholders_refuse():
    for bad in ("null", "none", "undefined", "n/a", "ＮＯＮＥ", "Null"):
        assert judged_verdict_space(bad) is None, bad
    assert judged_verdict_space("global_legacy") == "global_legacy"
    assert judged_verdict_space("café-space") is not None
