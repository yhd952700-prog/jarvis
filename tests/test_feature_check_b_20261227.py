"""Feature-check-b residual: shadow/reserved identity, split
secret, padded legit names, huge percentage facts, verdict
consistency, evil stored fields, registry bound."""
from decimal import Decimal
from fractions import Fraction

import pytest

from src.common import feature_flags as ff
from src.common.feature_value import identity

TOK = "A" * 24


def test_identity_reserved_punct_split_secret_and_padding():
    # Reserved envelope/principal spellings never impersonate.
    for bad in ("global_legacy", "__unassigned__", "role:admin",
                "Role : admin", "principal:alice"):
        assert identity(bad) == "", bad
    # Pure punctuation is not a name; emoji/letter names keep.
    assert identity("!!!") == ""
    assert identity("...") == ""
    assert identity("alice") == "alice"
    assert identity("\U0001f600") == "\U0001f600"
    # Combining-mark-split secret rides no identity.
    assert identity(f"sk-\u0301{TOK}") == ""
    assert identity(f"sk- {TOK}") == ""
    # Padded legit name is not mis-killed by raw length;
    # unbounded padding still rejects.
    assert identity(" " * 600 + "alice") == "alice"
    assert identity(" " * 200000 + "alice") == ""


def test_huge_percentage_fact_bounded():
    for value in (Decimal("1e100000"), Fraction(10**100000, 3),
                  10**100000):
        fact = ff._percentage_fact(value)
        assert fact["cls"] == "inf" and fact["num"] is None
    for value in (Decimal("-1e100000"), Fraction(-10**100000, 3),
                  -(10**100000)):
        fact = ff._percentage_fact(value)
        assert fact["cls"] == "-inf" and fact["num"] is None
    # Tiny positive / near-integer fractions keep bucket truth:
    # 0 < pct, and 50 < pct < 51, in bounded rational form.
    tiny = ff._percentage_fact(Decimal("1e-100000"))
    assert 0 < int(tiny["num"]) < int(tiny["den"])
    near = ff._percentage_fact(
        Fraction(50 * 10**5000 + 1, 10**5000))
    assert 50 * int(near["den"]) < int(near["num"]) \
        < 51 * int(near["den"])
    assert ff._percentage_fact(50) == {
        "kind": "int", "num": "50", "den": "1"}


def _registry(monkeypatch, verdict):
    reg = ff.FlagRegistry()
    reg._flags["k"] = ff._Flag(set(), set(), 0, False)
    monkeypatch.setattr(ff, "_judge",
                        lambda env, params: verdict)
    return reg


def test_verdict_consistency(monkeypatch):
    reg = _registry(monkeypatch, {
        "action": "verdict", "enabled": True,
        "reason": "default_off", "approval_required": False})
    with pytest.raises(RuntimeError):
        reg.evaluate("k", space_id="s1", subject="alice")
    reg = _registry(monkeypatch, {
        "action": "verdict", "enabled": True,
        "reason": "allowlist", "approval_required": False,
        "extra": "x"})
    with pytest.raises(RuntimeError):
        reg.evaluate("missing", space_id="s1", subject="alice")
    reg = _registry(monkeypatch, {
        "action": "verdict", "enabled": False,
        "reason": "default_off", "approval_required": True})
    with pytest.raises(RuntimeError):
        reg.evaluate("k", space_id="s1", subject="alice")


def test_evil_stored_fields_and_registry_bound(monkeypatch):
    class EvilDict(dict):
        def get(self, key, default=None):
            raise AssertionError("evil get ran")

    reg = ff.FlagRegistry()
    flag = ff._Flag(set(), {"alice"}, 100, False)
    flag.__dict__ = EvilDict(flag.__dict__)
    reg._flags["k"] = flag
    seen = {}

    def judge(env, params):
        seen.update(params)
        return {"action": "verdict", "enabled": False,
                "reason": "default_off",
                "approval_required": False}

    monkeypatch.setattr(ff, "_judge", judge)
    out = reg.evaluate("k", space_id="s1", subject="alice")
    assert out["approval_required"] is False
    assert seen["subject_in_allowlist"] is False

    reg2 = ff.FlagRegistry()
    reg2._flags = {f"k{i}": ff._Flag()
                   for i in range(ff.MAX_FLAGS)}
    monkeypatch.setattr(
        ff, "_judge", lambda env, params: {"action": "define_ok"})
    with pytest.raises(ValueError):
        reg2.define("one-more")
    reg2.define("k0")  # redefine existing stays allowed
