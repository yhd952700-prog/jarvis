"""Feature-check residual: flag shape judgement (feature_value).

Probe-proven before fix: bare-string allowlist/spaces widened to
characters (subject "a" allowlisted by "alice", space "s" in scope
of "s1"), tampered bare-string sets substring-matched, evil str
__eq__/__hash__ impersonated subject/Space/key, secret/bidi/huge
keys and secret allowlist entries stored and matched,
approval_required="false" read True and tampered approval values
rode out raw, container key/subject crashed, garbage Space read as
present context, surrogate subject crashed hashing, unbounded
allowlist stored, evil int percentage accepted.
"""
from __future__ import annotations

import pytest

from src.common.feature_flags import FlagRegistry, _Flag

SECRET = "sk-proj-" + "A" * 40


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import os
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.feature_flags_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


class EvilStr(str):
    def __hash__(self):
        return hash("u1")

    def __eq__(self, other):
        return True


def test_define_shapes_rejected():
    registry = FlagRegistry()
    with pytest.raises(ValueError):
        registry.define("bare", allowlist="alice")
    with pytest.raises(ValueError):
        registry.define("bare", spaces="s1")
    with pytest.raises(ValueError):
        registry.define(SECRET, percentage=100)
    with pytest.raises(ValueError):
        registry.define("k\u202eevil", percentage=100)
    with pytest.raises(ValueError):
        registry.define("k" * 100000, percentage=100)
    with pytest.raises(ValueError):
        registry.define("sec", allowlist={SECRET})
    with pytest.raises(ValueError):
        registry.define("appr", percentage=100,
                        approval_required="false")
    with pytest.raises(ValueError):
        registry.define("big", allowlist={f"u{i}" for i in range(200000)})
    with pytest.raises(ValueError):
        registry.define("gen", allowlist=(x for x in ["u1"]))
    with pytest.raises(ValueError):
        registry.define("dict", allowlist={"u1": SECRET})
    with pytest.raises(ValueError, match="percentage"):
        registry.define("evilpct", percentage=type("E", (int,), {})(100))
    # Nothing garbage was stored under any of those keys.
    for key in ("bare", "sec", "appr", "big", "gen", "dict", "evilpct"):
        assert registry.evaluate(
            key, space_id="s1", subject="u1")["reason"] == "undefined_flag"


def test_evaluate_garbage_fails_closed():
    registry = FlagRegistry()
    registry.define("allow", allowlist={"u1"}, approval_required=True)
    registry.define("scoped", spaces={"s1"})
    registry.define("half", percentage=50)
    # Evil eq/hash never impersonates subject, Space, or key.
    assert registry.evaluate(
        "allow", space_id="s1",
        subject=EvilStr("mallory"))["enabled"] is False
    assert registry.evaluate(
        "scoped", space_id=EvilStr("s2"), subject="u")["reason"] == \
        "missing_context"
    assert registry.evaluate(
        EvilStr("allow"), space_id="s1", subject="u1")["reason"] == \
        "undefined_flag"
    # Containers read missing/undefined, never crash or present.
    assert registry.evaluate(
        ["allow"], space_id="s1", subject="u1")["reason"] == \
        "undefined_flag"
    assert registry.evaluate(
        "allow", space_id="s1", subject=["u1"])["reason"] == \
        "missing_context"
    assert registry.evaluate(
        "allow", space_id=["s1"], subject="u1")["reason"] == \
        "missing_context"
    # Blank/secret/surrogate/huge context is missing, not present.
    for bad in ("   ", SECRET, "\ud800x", "u" * 200000):
        assert registry.evaluate(
            "half", space_id="s1", subject=bad)["reason"] == \
            "missing_context"
    # Legit path unchanged, padded identity canonicalised.
    assert registry.evaluate(
        " allow ", space_id=" s1 ", subject=" u1 ") == {
            "enabled": True, "reason": "allowlist",
            "approval_required": True}


def test_tampered_flag_reads_judged():
    registry = FlagRegistry()
    registry._flags["tamp"] = _Flag(
        spaces="s1-secret-space", allowlist="alice", percentage=0,
        approval_required=SECRET)
    verdict = registry.evaluate("tamp", space_id="s1", subject="lic")
    assert verdict["enabled"] is False
    assert verdict["approval_required"] is False
    registry._flags["tamp2"] = _Flag(
        spaces="s1", allowlist=set(), percentage=100,
        approval_required={"k": SECRET})
    verdict = registry.evaluate("tamp2", space_id="s1", subject="u")
    assert verdict["enabled"] is False  # garbage scope never widens
    assert verdict["approval_required"] is False
    registry._flags["junk"] = {"spaces": SECRET}
    assert registry.evaluate(
        "junk", space_id="s1", subject="u")["reason"] == "undefined_flag"

    class EvilFlag:
        @property
        def approval_required(self):
            raise RuntimeError(SECRET)

    registry._flags["evilflag"] = EvilFlag()
    assert registry.evaluate(
        "evilflag", space_id="s1", subject="u")["reason"] == \
        "undefined_flag"
    # Tampered evil entries inside a stored set never match.
    registry._flags["evilentry"] = _Flag(
        spaces=set(), allowlist={EvilStr("mallory")}, percentage=0,
        approval_required=False)
    assert registry.evaluate(
        "evilentry", space_id="s1", subject="u1")["enabled"] is False


def test_legit_define_evaluate_unchanged():
    registry = FlagRegistry()
    registry.define("scoped", spaces={"s1"}, allowlist=["u9"],
                    approval_required=True)
    assert registry.evaluate(
        "scoped", space_id="s2", subject="u9")["reason"] == "allowlist"
    assert registry.evaluate(
        "scoped", space_id="s1", subject="u1") == {
            "enabled": True, "reason": "space_scope",
            "approval_required": True}
    assert registry.evaluate(
        "scoped", space_id="s2", subject="u1")["reason"] == \
        "space_out_of_scope"
