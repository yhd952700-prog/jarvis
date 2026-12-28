"""Enforcement-check 20261228 guard: verdict fabrication / echo / folding."""

import pytest

from src.kernels import _enforcement as E
from src.security.c2_arming import C2ArmingState, evaluate_c2_arming


class EvilStr(str):
    def __str__(self):
        raise RuntimeError("boom")


class EvilIter:
    def __iter__(self):
        raise RuntimeError("boom")


class EvilMap(dict):
    def get(self, *a):
        raise RuntimeError("boom")


def test_garbage_actions_never_read_armed():
    for acts in ([""], ["x"], [123], [None], ["sk-" + "a" * 30],
                 ["\u202eevil"], ["a..b"], [".a.b"], ["a.b."], "kernel.x",
                 EvilIter(), {"a.b": 1}):
        v = evaluate_c2_arming({"enforced_actions": acts}, production=True)
        assert v.state is C2ArmingState.UNARMED_PRODUCTION, acts
        assert v.enforced_actions == ()
    v = evaluate_c2_arming(
        {"enforced_actions": ["capability.retire"] * 10000}, production=True)
    assert v.state is C2ArmingState.ARMED
    assert v.enforced_actions == ("capability.retire",)
    v = evaluate_c2_arming(
        {"enforced_actions": [f"a{i}.b" for i in range(10000)]}, production=True)
    assert v.enforced_action_count <= 256


def test_evil_snapshot_never_crashes_or_echoes():
    v = evaluate_c2_arming(EvilMap(), production=True)
    assert v.state is C2ArmingState.INVALID_SPEC
    v = evaluate_c2_arming(
        {"enforced_actions": [EvilStr("a.b")],
         "config_error": EvilStr("bad")}, production=False)
    assert v.state is C2ArmingState.INVALID_SPEC
    assert "boom" not in (v.error or "")
    v = evaluate_c2_arming(
        {"config_error": "s" * 100000, "env_var": "sk-" + "b" * 40},
        production=False)
    assert v.state is C2ArmingState.INVALID_SPEC
    assert len(v.error) < 1000 and "sk-" not in v.error
    v = evaluate_c2_arming(
        {"config_error": "bad\u202e" + "x" * 10}, production=False)
    assert "\u202e" not in (v.error or "")
    # garbage posture cannot read healthy-unarmed
    v = evaluate_c2_arming({"enforced_actions": [], "spec": ""}, production=0)
    assert v.alerting
    v = evaluate_c2_arming({"enforced_actions": [], "spec": ""},
                           production=False, authority_mode="ＦＵＬＬ")
    assert v.authority_mode == "full" and v.full_authority


def test_parse_spec_folds_fullwidth_and_action_case():
    assert E.parse_spec("ＣＲＩＴＩＣＡＬ") == E.parse_spec("CRITICAL")
    assert E.parse_spec("Capability.Retire") == frozenset({"capability.retire"})
    with pytest.raises(ValueError):
        E.parse_spec("CRITICAL\u200b")
    with pytest.raises(ValueError):
        E.parse_spec("capability.register")  # exempt stays fail-loud


def test_describe_and_is_enforced_judged(monkeypatch):
    monkeypatch.setenv(E.ENV_VAR, "sk-" + "c" * 40)
    E.reload()
    snap = E.describe()
    assert "sk-" not in snap["spec"] and snap["config_error"]
    monkeypatch.setenv(E.ENV_VAR, "ＣＲＩＴＩＣＡＬ")
    E.reload()
    snap = E.describe()
    assert snap["enabled"] and snap["spec"] == "CRITICAL"
    action = snap["enforced_actions"][0]
    for tier in ("CRITICAL", "critical", "ＣＲＩＴＩＣＡＬ", " CRITICAL "):
        assert E.is_enforced(action, tier), tier
    assert not E.is_enforced(action, "LOW")
    assert not E.is_enforced(action, EvilStr("CRITICAL"))
    E.reload()
