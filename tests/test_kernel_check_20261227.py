"""Kernel residual check 20261227: risk/enforcement/decorator shapes."""
import pytest

from src.kernels import _enforcement as enf
from src.kernels._crosscutting import kernel_action
from src.kernels._risk_classification import (
    KERNEL_ACTION_RISK, ActionRisk, RiskTier, get_action_risk,
    get_kernel_action_risk, is_enforced_tier,
)

S = "sk-SECRETTOKEN123456789"


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(S)


def test_risk_lookup_garbage_never_crashes():
    assert get_kernel_action_risk(["x"]) == "LOW"
    assert get_kernel_action_risk({"api_key": S}) == "LOW"
    assert get_kernel_action_risk(EvilStr("capability.retire")) == "LOW"
    assert get_action_risk(["x"]) is None
    assert is_enforced_tier(["HIGH"]) is False
    assert is_enforced_tier("HIGH") is True
    assert is_enforced_tier(RiskTier.CRITICAL) is True
    assert is_enforced_tier("LOW") is False


def test_tampered_risk_row_fail_closed(monkeypatch):
    monkeypatch.setitem(KERNEL_ACTION_RISK, "capability.retire",
                        ActionRisk(tier="CRITICAL", authority_changing=True,
                                   destructive=False, rationale="x"))
    assert get_kernel_action_risk("capability.retire") == "CRITICAL"
    assert "capability.retire" in enf.parse_spec("CRITICAL")
    monkeypatch.setitem(KERNEL_ACTION_RISK, "capability.retire",
                        {"tier": RiskTier.CRITICAL})
    assert get_kernel_action_risk("capability.retire") == "CRITICAL"
    assert "capability.retire" in enf.parse_spec("CRITICAL")
    monkeypatch.setitem(KERNEL_ACTION_RISK, "capability.retire",
                        ActionRisk(tier="banana", authority_changing="false",
                                   destructive=False, rationale="x"))
    assert get_kernel_action_risk("capability.retire") == "CRITICAL"
    assert "capability.retire" in enf.parse_spec("CRITICAL")


def test_parse_spec_garbage_and_secret_echo():
    with pytest.raises(ValueError) as ei:
        enf.parse_spec(S)
    assert S not in str(ei.value)
    with pytest.raises(ValueError):
        enf.parse_spec(EvilStr("HIGH"))
    with pytest.raises(ValueError):
        enf.parse_spec(",".join(["HIGH"] * 5000))
    with pytest.raises(ValueError):
        enf.parse_spec("HIGH" * 5000)
    assert enf.parse_spec("CRITICAL")
    assert enf.is_enforced("capability.retire", tier=["HIGH"]) is False


def test_decorator_shape_judged_at_decoration():
    with pytest.raises(ValueError):
        kernel_action(["x"])
    with pytest.raises(ValueError):
        kernel_action(EvilStr("capability.retire"))
    with pytest.raises(ValueError):
        kernel_action("capability.retire", enforce="false")
    with pytest.raises(ValueError):
        kernel_action("capability.retire", audit="false")
    with pytest.raises(ValueError):
        kernel_action("capability.retire", policy=1)
    with pytest.raises(ValueError):
        kernel_action("capability.retire", risk_level={"api_key": S})
    with pytest.raises(ValueError):
        kernel_action("capability.retire", risk_level="banana")

    @kernel_action("thing.increment", risk_level="LOW",
                   audit=False, policy=False, observable=False)
    def f():
        return 42
    assert f() == 42
