"""startup-check 20261226 guards: startup shape judgement sole authority."""
from src.desktop import startup as desk
from src.gateway import startup as gw
from src.gateway import startup_profile as prof


def test_desktop_startup_garbage_shapes_do_not_crash_or_repr():
    assert desk.probe_startup(["http://x"])["state"] == "starting"
    text = desk.describe_startup({
        "state": "degraded", "elapsed": {"a": 1},
        "errors": ["boom", {"step": ["x"], "error": {"token": "sek"}},
                   {"step": "预热", "error": "失败"}],
        "plugins": {"status": "failed", "total": "x", "failed": float("nan"),
                    "failures": [{"plugin_id": ["p"], "error": {"t": 1}}]},
    })
    assert "预热" in text and "sek" not in text and "{'a'" not in text
    assert "等待 0s" in desk.describe_startup(
        {"state": "timeout", "timeout": "x", "last_stage": ["a"]})
    gate = desk.unavailable_gate(["x"])
    assert gate["state"] == "failed" and "['x']" not in gate["detail"]
    built = desk._build_result(
        {"reachable": "false", "legacy": "false", "body": {}},
        state="ready", elapsed=0, polls=1, timeout=1, log_dir=None)
    assert built["reachable"] is False and built["legacy"] is False


def test_wait_until_ready_garbage_params_fail_closed(monkeypatch):
    monkeypatch.setattr(desk, "probe_startup", lambda base_url, timeout=2.0: {
        "reachable": True, "state": "ready", "body": {}, "error": None,
        "legacy": False})
    # is_alive 回 "false" 不是活着：不得报 ready
    result = desk.wait_until_ready(
        "http://127.0.0.1:8080", timeout="x", sleep=lambda _s: None,
        is_alive=lambda: "false")
    assert result["state"] == "exited" and result["console_ok"] is False


def test_profile_mark_extra_cannot_override_or_leak():
    prof.begin_run()
    prof.mark("真实阶段", elapsed_ms=-999, delta_ms=-1,
              approval_id="sek", nested={"token": "x"}, count=3)
    stage = prof.stages()[-1]
    assert stage["name"] == "真实阶段"
    assert stage["elapsed_ms"] >= 0 and stage["delta_ms"] >= 0
    assert "approval_id" not in stage and "nested" not in stage
    assert stage["count"] == 3
    stage["count"] = 99
    assert prof.stages()[-1]["count"] == 3


def test_profile_background_step_false_string_is_failure():
    prof.begin_run()
    prof.background_step("预热", "false", float("nan"), {"token": "sek"})
    state = prof.background_state()
    assert state["status"] == "failed"
    assert state["steps"][-1]["ok"] is False
    assert state["steps"][-1]["elapsed_ms"] == 0.0
    assert "sek" not in str(state)
    prof.background_step(["x"], True, 1.0)
    assert prof.background_state()["steps"][-1]["name"] == "未知步骤"


def test_profile_run_id_bool_and_argv_bare_string():
    run = prof.begin_run()
    assert run >= 1
    prof.background_started(run_id=True)
    assert prof.background_state()["status"] == "pending"
    prof.enable_from_argv("--profile-startup")
    assert prof.enabled() is True


def test_gateway_sanitize_cycle_and_sensitive_keys():
    payload = {"approval_id": "sek", "token": "sek2",
               "host": ["x"], "nested": {"password": "sek3", "ok": 1}}
    payload["self"] = payload
    cleaned = gw._sanitize(payload)
    assert "sek" not in str(cleaned)
    assert cleaned["nested"]["ok"] == 1
    assert cleaned["host"] == "<本机地址>"
