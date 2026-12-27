"""gate-check 20261226 guards: takeover dispatch gate + selfupgrade gates."""

import pytest

import src.ai.ops_console as oc
import src.ai.takeover_gate as tg
from src.selfupgrade.gates import (
    GOLDEN_GATE_NAME, GateSpec, _tail, build_gate_specs,
    check_golden_regression_gate, run_gates)


class _Store:
    def takeover_of(self, k):
        return {"x": 1} if k == "bot1" else None

    def is_paused(self, k):
        return "false" if k == "bot2" else (True if k == "bot3" else False)


def test_takeover_identity_and_paused_flag(monkeypatch):
    monkeypatch.setattr(oc, "get_ops_store", lambda: _Store())
    # container/bool/int identity never repr-queried or logged as identity
    assert tg.dispatch_block({"token": "SECRET"}, ["x"], True, 123) is None
    # "false" paused does not block; real True does; takeover blocks
    assert tg.dispatch_block("bot2") is None
    assert tg.dispatch_block("bot3")["paused"] is True
    block = tg.dispatch_block(" bot1 ")
    assert block["bot_id"] == "bot1" and block["taken_over"] is True


def test_dispatch_blocked_error_garbage():
    err = tg.DispatchBlockedError("nope")
    assert "派工已阻断" in str(err) and err.block["dispatch_blocked"] is True
    err2 = tg.DispatchBlockedError({"message": {"token": "S"},
                                   "bot_id": {"x": 1}, "paused": "false"})
    assert "SECRET" not in str(err2) and "token" not in str(err2)
    assert err2.block["paused"] is False and err2.block["bot_id"] == ""


def test_selfupgrade_frontend_flag_and_only(tmp_path):
    names = [s.name for s in build_gate_specs(tmp_path, include_frontend="false")]
    assert "前端类型检查" not in names
    names = [s.name for s in build_gate_specs(tmp_path, include_frontend=True)]
    assert "前端类型检查" in names
    # bare-string only is one gate name, not substring matching
    results = run_gates(tmp_path, include_frontend=False, only=GOLDEN_GATE_NAME,
                        golden_status_provider=lambda: None)
    assert [r.name for r in results] == [GOLDEN_GATE_NAME]
    with pytest.raises(ValueError):
        run_gates(tmp_path, include_frontend=False, only=123)
    with pytest.raises(ValueError):
        build_gate_specs({"repo": "x"})


def test_gate_spec_and_tail_garbage(tmp_path):
    with pytest.raises(ValueError):
        GateSpec({"n": 1}, ["x"], tmp_path, 1)
    with pytest.raises(ValueError):
        GateSpec("n", "pytest -q", tmp_path, 1)
    with pytest.raises(ValueError):
        GateSpec("n", ["x"], tmp_path, float("nan"))
    assert _tail(123) == ""
    assert _tail("a\n\nb", lines="x") == "a\nb"


def test_golden_decision_garbage_fail_closed(monkeypatch):
    import src.evaluation.golden_gate as gg

    class D:
        state = "blocked"
        allowed = "false"
        reason = {"token": "S"}

    monkeypatch.setattr(gg, "check_golden_gate", lambda *a, **k: D())
    result = check_golden_regression_gate()
    assert result.status == "fail" and "token" not in result.output_tail

    def boom(*a, **k):
        raise RuntimeError("boom SECRET")

    monkeypatch.setattr(gg, "check_golden_gate", boom)
    result = check_golden_regression_gate()
    assert result.status == "fail" and "SECRET" not in result.output_tail
