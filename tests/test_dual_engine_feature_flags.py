"""Dual-engine 232A: feature flag judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.feature_flags import FlagRegistry
from src.dual_engine.feature_flags_judgement import build_request


def test_contract_shape():
    request = build_request("feature_flags", "global_legacy",
                            {"phase": "evaluate"})
    assert request["method"] == "feature_flags"
    assert request["space_id"] == "global_legacy"


def test_define_gates_fail_closed():
    registry = FlagRegistry()
    with pytest.raises(ValueError, match="flag key required"):
        registry.define("")
    with pytest.raises(ValueError, match="flag key required"):
        registry.define(None)
    with pytest.raises(ValueError, match="percentage must be int"):
        registry.define("k", percentage=True)
    with pytest.raises(ValueError, match="percentage must be int"):
        registry.define("k", percentage=101)
    with pytest.raises(ValueError, match="percentage must be int"):
        registry.define("k", percentage=-1)
    with pytest.raises(ValueError, match="percentage must be int"):
        registry.define("k", percentage=50.0)


def test_evaluate_reasons():
    registry = FlagRegistry()
    assert registry.evaluate(
        "nope", space_id="s1", subject="u1") == {
            "enabled": False, "reason": "undefined_flag",
            "approval_required": False}
    registry.define("allow", allowlist={"u1"}, approval_required=True)
    assert registry.evaluate(
        "allow", space_id="s1", subject="u1") == {
            "enabled": True, "reason": "allowlist",
            "approval_required": True}
    assert registry.evaluate(
        "allow", space_id="", subject="u1")["reason"] == "missing_context"
    assert registry.evaluate(
        "allow", space_id="s1", subject="")["reason"] == "missing_context"
    registry.define("scoped", spaces={"s1"})
    assert registry.evaluate(
        "scoped", space_id="s2", subject="u1")["reason"] == \
        "space_out_of_scope"
    assert registry.evaluate(
        "scoped", space_id="s1", subject="u1") == {
            "enabled": True, "reason": "space_scope",
            "approval_required": False}
    registry.define("off")
    assert registry.evaluate(
        "off", space_id="s1", subject="u1")["reason"] == "default_off"
    registry.define("full", percentage=100)
    assert registry.evaluate(
        "full", space_id="s1", subject="u1")["reason"] == "full_rollout"
    registry.define("half", percentage=50)
    verdict = registry.evaluate("half", space_id="s1", subject="u1")
    assert verdict["reason"] in ("percentage_bucket", "outside_bucket")
    assert verdict["enabled"] is (verdict["reason"] == "percentage_bucket")
    # Deterministic bucket: same triple, same verdict.
    assert registry.evaluate("half", space_id="s1", subject="u1") == verdict


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.feature_flags_judgement as contract

    registry = FlagRegistry()
    registry.define("k", percentage=100)

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        registry.evaluate("k", space_id="s1", subject="u1")
    with pytest.raises(RuntimeError):
        registry.define("k2")
