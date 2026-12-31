from src.common.workflow_value import judged_dag_schedule, dag_may_schedule

def test_catchup_bounded_and_latest_only():
    assert judged_dag_schedule(False, 180, 1, 0, False, "none") == "schedule:1"
    assert judged_dag_schedule(True, 5, 2, 0, False, "success") == "schedule:5"
    assert judged_dag_schedule(True, 180, 16, 0, False, "success") == "refuse_catchup_unbounded"
    assert judged_dag_schedule(True, 0, 1, 0, False, "success") == "none_due"

def test_max_active_and_depends_on_past_hold():
    assert judged_dag_schedule(True, 5, 1, 1, False, "success") == "hold_max_active"
    assert judged_dag_schedule(False, 1, 1, 0, True, "failed") == "hold_depends_on_past"
    assert judged_dag_schedule(False, 1, 1, 0, True, "running") == "hold_depends_on_past"
    assert judged_dag_schedule(False, 1, 1, 0, True, "none") == "schedule:1"

def test_garbage_never_schedules():
    for args in [("yes",1,1,0,False,"none"),(True,True,1,0,False,"none"),
                 (True,1,0,0,False,"none"),(True,1,1,-1,False,"none"),
                 (True,1,1,0,"yes","none"),(True,1,1,0,False,"ok"),
                 (True,-1,1,0,False,"none"),(True,1,999,0,False,"none")]:
        assert judged_dag_schedule(*args) is None
        assert dag_may_schedule(*args) is False

def test_may_schedule_only_exact():
    assert dag_may_schedule(False, 3, 1, 0, False, "none") is True
    assert dag_may_schedule(True, 180, 16, 0, False, "success") is False
