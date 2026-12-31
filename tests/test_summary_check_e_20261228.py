"""summary-check-e guards: edge space identity, encoded split
secret, secret facts, verdict giant/shape crashes, aliasing."""
import copy

from src.common.summary_value import (
    connect_activepieces_verdict_or_none,
    connect_summary_verdict_or_none, owner_window_verdict_or_none,
    project_verdict_or_none, summary_counts_or_none, summary_point,
    summary_recorded_at, summary_source, summary_space,
    summary_stamp_fact, summary_status_fact)

SECRET = "sk-" + "x" * 20
SPLIT = "s,k-" + "x" * 20


def test_space_edge_second_identity_refused():
    for bad in (".alice", "(alice)", "alice;rm", "a..b", "alice,",
                "-alice", "alice-", "_alice"):
        assert summary_space(bad) is None, bad
    assert summary_space("alice") == "alice"
    assert summary_space("alice-bob") == "alice-bob"
    assert summary_space("café") == "café"


def test_source_encoded_split_secret_refused():
    for bad in ("&#115;k-" + "x" * 20, "%73k-" + "x" * 20, SPLIT):
        assert summary_source(bad) is None, bad
    assert summary_source("100% coverage") == "100% coverage"
    assert summary_source("fish & chips") == "fish & chips"


def test_secret_facts_never_ride():
    assert summary_status_fact(SECRET) == {
        "kind": "other", "value": None}
    assert summary_status_fact(SPLIT) == {
        "kind": "other", "value": None}
    assert summary_status_fact("connected") == {
        "kind": "str", "value": "connected"}
    assert summary_stamp_fact(SECRET)["kind"] == "other"
    assert summary_counts_or_none(
        [{"kind": "str", "value": SECRET, "count": 1}]) is None
    assert connect_activepieces_verdict_or_none({
        "status": SECRET, "status_kind": "str",
        "status_label": SECRET, "verified": False,
        "can_connect": True}) is None

    class EvilStr(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    assert summary_counts_or_none(
        [{"kind": EvilStr("zzz"), "value": "ok",
          "count": 1}]) is None
    assert summary_counts_or_none(
        [{"kind": "str", "value": "ok", "count": 1,
          "extra": SECRET}]) is None


def _project_plan(last, indices):
    return {"entries": [{
        "goal_count": 1, "last_activity": last, "output_count": 0,
        "outputs": [], "outputs_capped": False,
        "goals": [{"task_count": 0, "completed_tasks": 0,
                   "failed_tasks": 0, "artifact_indices": indices,
                   "owners_is_dict": True}]}], "order": [0]}


def test_verdict_giant_and_shape_no_crash():
    assert project_verdict_or_none(
        _project_plan({"kind": "float", "value": 10 ** 400}, []),
        [{"preview": False, "artifact_counts": [0]}]) is None
    assert project_verdict_or_none(
        _project_plan({"kind": "none"}, [0]),
        [{"preview": False, "artifact_counts": ["x"]}]) is None
    assert project_verdict_or_none(
        _project_plan({"kind": "none"}, [0]),
        [{"preview": False, "artifact_counts": [True]}]) is None
    assert owner_window_verdict_or_none(
        {"completed_hours": 24, "completed_since_kind": "finite",
         "completed_since_value": 0}, 10 ** 400) is None
    assert summary_recorded_at(
        "2026-12-28T12:00+14:59") is None
    assert summary_recorded_at(
        "2026-12-28T12:00+14:00") == "2026-12-28T12:00+14:00"


def test_point_unit_and_shadow_extra_refused():
    row = {"space_id": "alice", "metric": "m", "value": 1,
           "recorded_at": "2026-12-28", "source": "manual"}
    assert summary_point(row, {"m": (SECRET, "x")}) is None
    assert summary_point(
        {**row, "metric": "step_count",
         "ｓｐａｃｅ_ｉｄ": "bob"},
        {"step_count": ("count", "55423-8")}) is None
    assert summary_point(
        {**row, "metric": "step_count"},
        {"step_count": ("count", "55423-8")})["unit"] == "count"


def test_connect_verdict_no_alias():
    statuses = ["not_connected", "pending_authorization",
                "saved_unverified", "connected", "degraded",
                "expired", "invalid", "revoked", "disabled"]
    entries = [{"kind": "str", "value": s, "count": 0}
               for s in statuses]
    plan = {
        "status_counts": {}, "count_entries": entries,
        "statuses": statuses,
        "status_labels": {
            "not_connected": "未连接",
            "pending_authorization": "待授权",
            "saved_unverified": "已保存待验证",
            "connected": "已连接（已验证）",
            "degraded": "异常降级", "expired": "已过期",
            "invalid": "凭证无效", "revoked": "已撤销",
            "disabled": "已停用"},
        "tool_policies": ["allow", "ask_each_time",
                          "read_only", "deny"],
        "total_accounts": 0, "needs_attention": 0}
    verdict = connect_summary_verdict_or_none(
        copy.deepcopy(plan), 0)
    assert verdict is not None
    verdict2 = connect_summary_verdict_or_none(plan, 0)
    assert verdict2["count_entries"] is not entries
    entries[0]["count"] = 999
    assert verdict2["count_entries"][0]["count"] == 0


def test_health_ledger_duplicate_keys_and_source_echo(tmp_path):
    from src.ai.health_summary import (
        import_csv)
    ledger = tmp_path / "h.json"
    ledger.write_text(
        '{"points": [], "points": [{"space_id": "alice"}]}')
    result = import_csv(
        space_id="alice",
        csv_text="metric,value,recorded_at\n"
                 "step_count,1,2026-12-28\n",
        path=ledger)
    assert result["added"] == 0 and result["rejected"] == 1
    assert ledger.read_text() == \
        '{"points": [], "points": [{"space_id": "alice"}]}'
    result = import_csv(
        space_id="alice",
        csv_text="metric,value,recorded_at\n"
                 "step_count,1,2026-12-28\n",
        source=" manual ", path=tmp_path / "h2.json")
    assert result["added"] == 1
    assert result["source"] == "manual"
