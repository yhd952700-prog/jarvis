"""Execution-check-b guards (2026-12-28).

Registration: docs/EXECUTION-CHECK-B-20261228.md
Scope: execution residual shapes -- Verifier verdict, PlanBuilder
mode/dependencies, make_action_id idempotency key, capability-list
shadow spellings. Execution-check first batch (ledger gate,
attribution, result text, Goal/Task/Plan shapes) not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_execution_check_b_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import src.kernels.execution as E  # noqa: E402

SECRET = "sk-" + "A" * 40


def _task(tid="t1", expected=None):
    return E.Task(id=tid, goal_id="g1", name="n", description="d",
                  capability_id="file.read",
                  expected_outputs=expected or {})


def _result(output=None, success=True):
    return E.ActionResult(action_id="a1", success=success, output=output)


def test_values_match_never_forged_by_evil_bool_or_huge():
    v = E.Verifier()

    class Evil:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    assert v._values_match(Evil(), "anything") is False
    assert v._values_match("x", Evil()) is False
    assert v._values_match(True, 1) is False
    assert v._values_match(False, 0) is False
    assert v._values_match(1, True) is False
    assert v._values_match(True, True) is True
    assert v._values_match(10 ** 400, 1.0) is False
    assert v._values_match(1.0, 10 ** 400) is False
    assert v._values_match(float("nan"), float("nan")) is False
    assert v._values_match(float("inf"), float("inf")) is False
    assert v._values_match("abc", "ＡＢＣ") is True
    assert v._values_match("AbC", "aBc") is True
    assert v._values_match(1.0, 1.0005) is True
    assert v._values_match([1, "a"], [1, "A"]) is True
    assert v._values_match({"k": True}, {"k": 1}) is False


def test_verify_garbage_criteria_and_evil_output_never_success():
    v = E.Verifier()
    task = _task(expected={"k": "expected-val"})
    for criteria in ("garbage", 123, [("k", "expected-val")], {"x": 1}):
        res = v.verify(task, _result({"k": "expected-val"}), criteria)
        assert res.result is not None  # never crashes

    class EvilDict(dict):
        def __contains__(self, key):
            return True

        def __getitem__(self, key):
            return "expected-val"

    res = v.verify(task, _result(EvilDict()))
    assert res.result is not E.VerifyResult.SUCCESS
    assert res.score == 0.0
    # Secret actual value never rides mismatch details verbatim.
    task2 = _task(expected={"token_out": "expected-val"})
    res = v.verify(task2, _result({"token_out": SECRET}))
    assert SECRET not in str(res.details)
    assert SECRET not in res.feedback


def test_verify_directory_is_not_a_written_artifact(tmp_path=None):
    v = E.Verifier()
    with tempfile.TemporaryDirectory() as directory:
        task = _task(expected={"written": directory})
        res = v.verify(task, _result({"written": directory}))
        assert res.result is E.VerifyResult.FAILED
        # Real file still verifies.
        path = os.path.join(directory, "out.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("hello")
        task2 = _task(expected={"written": path, "content": "hello"})
        res = v.verify(task2, _result({"written": path}))
        assert res.result is E.VerifyResult.SUCCESS
        # Content mismatch still fails, secret path never verbatim.
        res = v.verify(task2, _result({"written": "/tmp/" + SECRET + "/x"}))
        assert res.result is E.VerifyResult.FAILED
        assert SECRET not in res.feedback


def test_plan_mode_shadow_and_garbage_never_silently_parallel(monkeypatch=None):
    published = []
    original = E.publish_event
    E.publish_event = lambda **kw: published.append(kw)
    try:
        goal = E.Goal(id="g", natural_language="do")
        for mode in ("sequential", "SEQUENTIAL", "ｓｅｑｕｅｎｔｉａｌ",
                     " sequential ", "bogus", 123, None, {"x": 1}):
            tasks = [_task(f"t{i}") for i in range(3)]
            E.PlanBuilder().build(goal, tasks, mode=mode)
            assert tasks[1].dependencies == ["t0"], mode
            assert tasks[2].dependencies == ["t1"], mode
        tasks = [_task(f"t{i}") for i in range(3)]
        E.PlanBuilder().build(goal, tasks, mode="parallel")
        assert all(not t.dependencies for t in tasks)
        # Rebuild never duplicates dependencies.
        tasks = [_task(f"t{i}") for i in range(3)]
        E.PlanBuilder().build(goal, tasks, mode="sequential")
        E.PlanBuilder().build(goal, tasks, mode="sequential")
        assert tasks[1].dependencies == ["t0"]
        assert tasks[2].dependencies == ["t1"]
    finally:
        E.publish_event = original


def test_make_action_id_no_separator_or_garbage_collision():
    assert E.make_action_id("a:b", "c") != E.make_action_id("a", "b:c")
    assert E.make_action_id({"x": 1}, "n") != E.make_action_id("", "n")
    assert E.make_action_id([1], "n") != E.make_action_id({"x": 1}, "n")
    assert E.make_action_id(None, "n") != E.make_action_id("", "n")
    assert E.make_action_id("goal1", "Send") == E.make_action_id(
        "goal1", "Send")
    assert E.make_action_id("g", "t", attempt=2).endswith("-2")


def test_capability_lists_judge_case_shadow_spellings():
    for cap in ("network_bus", "NETWORK_BUS", "Network_Bus",
                "ｎｅｔｗｏｒｋ＿ｂｕｓ", " network_bus "):
        assert E.capability_has_hard_side_effects(cap) is True, cap
    for cap in ("file.read", "FILE.READ", "ｆｉｌｅ．ｒｅａｄ"):
        assert E.capability_is_reentrant(cap) is True, cap
    assert E.capability_has_hard_side_effects("file.read") is False
    assert E.capability_is_reentrant("network_bus") is False
    assert E.capability_has_hard_side_effects({"x": 1}) is False


def test_dotted_capability_names_execute_not_principal_refused():
    # Baseline executor-d refused system.status/jarvis.* as
    # principal namespaces; they are registry capability ids.
    for cap in ("system.status", "jarvis.file.read", "admin.full",
                "personal.write"):
        assert E.capability_is_reentrant(cap) is (cap == "system.status")
        action = E.Action(
            id="a1", task_id="t1", capability_id=cap,
            capability_namespace="kernel", inputs={},
            correlation_id="c1", scope="L1", timeout_seconds=10)
        from src.common.executor_value import action_shape_or_none
        assert action_shape_or_none(action) is not None, cap
    action = E.Action(
        id="a1", task_id="t1", capability_id="agent:file_write",
        capability_namespace="kernel", inputs={},
        correlation_id="c1", scope="L1", timeout_seconds=10)
    from src.common.executor_value import action_shape_or_none
    assert action_shape_or_none(action) is None
