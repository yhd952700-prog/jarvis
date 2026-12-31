"""Count sweep 2026-12-26: counts must not lie or crash."""
import math


def test_usage_field_rejects_negative_bool_inf_and_cache_over_total():
    from src.ai.providers import _usage_breakdown

    assert _usage_breakdown(
        {"prompt_tokens": -5, "completion_tokens": True}) == (0, 0, 0, 0)
    assert _usage_breakdown(
        {"prompt_tokens": math.inf, "completion_tokens": 3}) == (0, 3, 0, 0)
    # cached subset can never exceed the prompt total it is part of
    total, out, read, write = _usage_breakdown({
        "prompt_tokens": 10, "completion_tokens": 2,
        "prompt_tokens_details": {"cached_tokens": 999,
                                  "cache_write_tokens": 999}})
    assert (total, out) == (10, 2)
    assert read <= total and write <= total
    # DeepSeek hit likewise
    assert _usage_breakdown({
        "prompt_tokens": 10, "completion_tokens": 1,
        "prompt_cache_hit_tokens": 50})[2] == 10


def test_usage_meter_inf_bool_negative_do_not_crash_or_count():
    from src.ai.usage_meter import UsageMeter

    meter = UsageMeter()
    meter.add("m", math.inf, True, cache_read=-3, cache_write=math.nan)
    snap = meter.snapshot()
    assert snap["tokens_in"] == 0 and snap["tokens_out"] == 0
    assert snap["calls"] == 0


def test_pagination_bool_inf_and_bad_total():
    from src.common.pagination import clamp_page, paginate

    assert clamp_page(True, True) == (50, 0)
    assert clamp_page(math.inf, math.nan) == (50, 0)
    r = paginate([1, 2, 3], limit=2, offset=0, total=-9)
    assert r["total"] == 2 and r["has_more"] is False
    r = paginate([1, 2], limit=2, offset=0, total=math.inf)
    assert r["total"] == 2


def test_radar_negative_limit_is_not_all_rows(tmp_path):
    from src.ai import opportunity_radar as radar

    import json
    path = tmp_path / "radar.json"
    path.write_text(json.dumps({"signals": [], "findings": [
        {"space_id": "s1", "verdict": "watch"} for _ in range(3)],
        "last_scan_at": None}))
    assert len(radar.list_findings(space_id="s1", limit=2, path=path)) == 2
    assert radar.count_findings(space_id="s1", path=path) == 3
    assert radar.list_findings(space_id="s1", limit=-1, path=path) == []
    assert radar.list_findings(space_id="s1", limit=0, path=path) == []


def test_evidence_limit_inf_and_count_runs(tmp_path):
    from src.ai import evidence_chain as ev

    path = tmp_path / "ev.json"
    for i in range(3):
        ev.record_run(space_id="s1", question=f"q{i}", claims=[],
                      path=path)
    assert len(ev.list_runs(space_id="s1", limit=math.inf, path=path)) == 3
    assert ev.count_runs(space_id="s1", path=path) == 3
    assert len(ev.list_runs(space_id="s1", limit=1, path=path)) == 1
    assert ev.count_runs(space_id="s1", path=path) == 3


def test_employee_checkpoint_counters_sanitized():
    from src.ai.employee import Agent

    agent = Agent(id="a1", agent_type="t", name="n", provider=None)
    agent.checkpoint_state = {"completed_tasks": -4, "failed_tasks": math.inf}
    agent.recover()
    assert agent.completed_tasks == 0 and agent.failed_tasks == 0
