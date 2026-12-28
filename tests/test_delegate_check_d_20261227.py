"""delegate-check-d guards: shadow/invisible/consistency residuals."""
import time

import pytest

from src.ai.delegation_registry import DelegationRecord, DelegationRegistry
from src.common.delegate_value import (
    judged_action, judged_capabilities, judged_danger_kind,
    judged_params, judged_principal, judged_role, judged_space_id,
    judged_status, judged_step_total, judged_timeout, judged_timestamp,
    judged_title, judged_trust,
)

DANGER = ("delete_file", "code_merge", "send_message")


def test_principal_shadow_identity():
    assert judged_principal("ａlice") == "alice"
    assert judged_principal("alice") == "alice"
    assert judged_space_id("ｓ1") == judged_space_id("s1") == "s1"
    for bad in ("аdmin", "!!!", "role:admin", "ｒole:admin",
                "principal:alice", "human:alice", "global_legacy",
                "ｇlobal_legacy", "__unassigned__", "alice smith",
                "alice\u2800", "*"):
        assert judged_principal(bad) == "", bad
    assert judged_principal("café") == "café"
    assert judged_principal("★") == "★"
    assert judged_action("*") == "*"
    assert judged_capabilities(["read", "ｒead", "write"]) == (
        "read", "write")
    assert judged_capabilities("*") == ("*",)
    assert judged_capabilities(["c%d" % i for i in range(20000)]) == \
        tuple("c%d" % i for i in range(1000))


def test_shadow_vocabulary_reads_true_value():
    assert judged_status("ａctive") == "active"
    assert judged_status("completed\u200b") == "completed"
    assert judged_status("banana") is None
    assert judged_role("ｃoder") == "coder"
    assert judged_role("CODER") == "coder"
    assert judged_danger_kind("ｄelete_file", DANGER) == "delete_file"
    assert judged_danger_kind("delete\u200b_file", DANGER) == "delete_file"
    assert judged_danger_kind("", DANGER) == ""
    assert judged_danger_kind("banana", DANGER) is None
    assert judged_title("!!!") is None
    assert judged_title("---") is None
    assert judged_title("活") == "活"
    assert judged_title("★ task") == "★ task"


def test_numeric_exact_bounded_consistent():
    class EvilInt(int):
        def __float__(self):
            raise RuntimeError("hook")
        def __lt__(self, other):
            raise RuntimeError("hook")
        __le__ = __lt__
        __gt__ = __lt__
        __ge__ = __lt__

    for fn in (judged_step_total, judged_timeout, judged_timestamp,
               judged_trust):
        assert fn(EvilInt(5)) is None
    assert judged_timeout(10 ** 400) is None
    assert judged_timestamp(10 ** 400) is None
    assert judged_timestamp(time.time() + 100000) is None
    assert judged_timestamp(-0.0) == 0.0
    assert str(judged_timestamp(-0.0)) == "0.0"
    assert judged_trust(999.0) is None
    assert judged_trust(-5.0) is None
    assert judged_trust(-0.0) == 0.0
    assert str(judged_trust(-0.0)) == "0.0"
    assert judged_trust(0.5) == 0.5
    assert judged_timeout(120) == 120.0


def test_params_bounded_deep_copy_secret_dropped():
    params = {"api_key": "SECRET", "nested": {"x": 1}, "n": -0.0}
    out = judged_params(params)
    assert out == {"nested": {"x": 1}, "n": 0.0}
    assert out["nested"] is not params["nested"]
    assert judged_params(None) == {}
    assert judged_params("abc") is None
    dag = {}
    cur = dag
    for _ in range(30):
        cur["next"] = {}
        cur = cur["next"]
    assert judged_params(dag) is None


def test_record_time_and_finish_consistency():
    now = time.time()
    with pytest.raises(ValueError):
        DelegationRecord("d", "p", "c", "s", status="completed",
                         created_at=now, finished_at=now - 10)
    rec = DelegationRecord("d", "p", "c", "s", status="ａctive",
                           created_at=now)
    assert rec.status == "active"
    reg = DelegationRegistry()
    reg._active["dlg_1"] = DelegationRecord(
        "dlg_1", "p", "c", "s", created_at=now)
    done = reg.finish("dlg_1", status="ｃompleted")
    assert done.status == "completed"
    assert done.finished_at >= done.created_at
