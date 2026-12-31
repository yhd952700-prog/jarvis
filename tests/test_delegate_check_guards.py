"""delegate-check guards (20261226)."""
import math

import pytest

from src.ai.delegation_registry import DelegationRecord, DelegationRegistry
from src.common.delegate_value import (
    judged_approval_required, judged_step_total, judged_timeout,
    judged_title,
)


def test_record_direct_garbage_rejected():
    with pytest.raises(ValueError):
        DelegationRecord(delegation_id=["x"], parent_agent_id="p",
                         child_agent_id="c", space_id="s")
    with pytest.raises(ValueError):
        DelegationRecord("d", "p", "c", "s", status="banana")
    with pytest.raises(ValueError):
        DelegationRecord("d", "p", "c", "s", created_at=float("nan"))
    r = DelegationRecord(" d ", " p ", " c ", " s ", chain="root")
    assert r.delegation_id == "d" and r.chain == ("root",)
    assert r.depth == 0


def test_finish_recent_key_judged():
    reg = DelegationRegistry()
    reg._active["dlg_1"] = DelegationRecord("dlg_1", "p", "c", "s")
    assert reg.finish(" dlg_1 ", status="completed") is not None
    assert list(reg._recent) == ["dlg_1"]
    assert reg.attribution(" dlg_1 ")["status"] == "completed"
    assert reg.list_recent(space_id=["s"]) == []
    assert len(reg.list_recent(space_id=" s ")) == 1


def test_title_and_flags():
    assert judged_title(["x"]) is None
    assert judged_title("​‌") is None
    assert judged_title(" 活 ") == "活"
    assert len(judged_title("x" * 100000)) == 500
    assert judged_approval_required("false") is False
    assert judged_approval_required(True) is True
    assert judged_step_total(True) is None
    assert judged_step_total(-1) is None
    assert judged_step_total(10**9) is None
    assert judged_timeout(float("nan")) is None
    assert judged_timeout(math.inf) is None
    assert judged_timeout(120) == 120.0


def test_delegate_subtask_garbage_no_repr():
    from src.gateway.a2b import delegate_subtask

    with pytest.raises(ValueError):
        delegate_subtask(from_bot=["a"], to_bot="b", title="活",
                         submitted_by="a", owner="o")
    with pytest.raises(ValueError):
        delegate_subtask(from_bot="a", to_bot="b", title=["活"],
                         submitted_by="a", owner="o")
    with pytest.raises(ValueError):
        delegate_subtask(from_bot="a", to_bot="a", title="活",
                         submitted_by="a", owner="o")


def test_team_dispatch_garbage_rejected():
    from src.ai.team_service import get_team_service

    svc = get_team_service()
    with pytest.raises(ValueError):
        svc.dispatch("root", ["researcher"], "活")
    with pytest.raises(ValueError):
        svc.dispatch("root", "researcher", ["活"])
    with pytest.raises(ValueError):
        svc.dispatch("root", "researcher", "活", step_total=-5)
    with pytest.raises(ValueError):
        svc.dispatch("root", "researcher", "活", timeout=float("nan"))
    with pytest.raises(ValueError):
        svc.dispatch("root", "researcher", "活", danger_kind=["x"])
