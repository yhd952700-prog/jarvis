"""Dual-engine 190A: required-name clean judgement TS sole authority.

The verdicts (empty after strip, length limit, control-character
gate, error-text selection and precedence) live only in
sidecar/src/name-clean-judgement.ts; src/common/name_clean.py is
a thin adapter extracting typed facts. Name text and label never
cross IPC. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest


def test_contract_envelope_and_space_guard():
    from src.dual_engine import name_clean_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "name_clean_judgement", contract.GLOBAL_SPACE, {"phase": "gate"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.NameCleanContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_clean_through_ts_core():
    from src.common.name_clean import clean_required_name

    assert clean_required_name(
        "  Ada  ", label="员工名", limit=128, error=ValueError) == "Ada"
    assert clean_required_name(
        123, label="员工名", limit=128, error=ValueError) == "123"
    with pytest.raises(ValueError, match="员工名不能为空"):
        clean_required_name(
            "   ", label="员工名", limit=128, error=ValueError)
    with pytest.raises(ValueError, match="员工名不能为空"):
        clean_required_name(
            None, label="员工名", limit=128, error=ValueError)
    with pytest.raises(ValueError, match="员工名最多 3 个字符"):
        clean_required_name(
            "abcd", label="员工名", limit=3, error=ValueError)
    # Control gate only when the caller binds it.
    assert clean_required_name(
        "a\tb", label="员工名", limit=128, error=ValueError) == "a\tb"
    with pytest.raises(ValueError, match="员工名不能包含控制字符"):
        clean_required_name(
            "a\tb", label="员工名", limit=128, error=ValueError,
            reject_control=True)
    # Empty beats too-long; too-long beats control (old order).
    with pytest.raises(ValueError, match="不能为空"):
        clean_required_name(
            "", label="员工名", limit=0, error=ValueError,
            reject_control=True)
    with pytest.raises(ValueError, match="最多"):
        clean_required_name(
            "a\tbc", label="员工名", limit=2, error=ValueError,
            reject_control=True)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.name_clean_judgement as contract
    from src.common.name_clean import clean_required_name

    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        clean_required_name(
            "Ada", label="员工名", limit=128, error=ValueError)
