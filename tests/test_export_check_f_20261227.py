"""export-check f: model registry + avatar state export faces."""
import json
import threading

import pytest

from src.avatar_state.engine import (
    AvatarState, AvatarStateEngine, AvatarTaskStatus, _Agent, _Scope, _Task,
)
from src.models.registry import ModelMetadata, ModelRegistry


def _registry(tmp_path):
    return ModelRegistry(
        storage_path=str(tmp_path / "reg.json"),
        pricing_path=str(tmp_path / "pricing.json"))


def test_registry_export_tampered_row_cleaned_no_secret(tmp_path):
    reg = _registry(tmp_path)
    model = ModelMetadata(
        model_id="m1", version="1", model_type="llm", name="M")
    model.description = {"api_key": "SECRET1"}
    model.estimated_cost_per_1k = float("nan")
    model.temperature = float("inf")
    model.capabilities = "chat"
    model.eval_metrics = {"acc": float("inf"), "ok": 0.5}
    reg._models["m1"] = model
    out = tmp_path / "out.json"
    assert reg.export_registry(str(out)) == str(out)
    text = out.read_text(encoding="utf-8")
    assert "SECRET1" not in text
    data = json.loads(text)
    json.dumps(data, allow_nan=False)
    row = data["models"][0]
    assert row["description"] == ""
    assert row["capabilities"] == []
    assert row["eval_metrics"] == {"ok": 0.5}
    assert row["estimated_cost_per_1k"] == 0.01
    assert row["temperature"] == 0.0


def test_registry_export_bad_rows_skipped_good_kept(tmp_path):
    reg = _registry(tmp_path)
    reg._models["good"] = ModelMetadata(
        model_id="good", version="1", model_type="llm", name="G")
    reg._models["bad"] = {"api_key": "SECRET2"}
    reg._models["alsobad"] = object()
    out = tmp_path / "out.json"
    reg.export_registry(str(out))
    text = out.read_text(encoding="utf-8")
    assert "SECRET2" not in text
    assert [m["model_id"] for m in json.loads(text)["models"]] == ["good"]
    reg._models = "bare"
    reg.export_registry(str(out))
    assert json.loads(out.read_text(encoding="utf-8"))["models"] == []


def test_registry_export_path_judged_and_parent_created(tmp_path):
    reg = _registry(tmp_path)
    with pytest.raises(ValueError) as exc:
        reg.export_registry({"api_key": "SECRET3"})
    assert "SECRET3" not in str(exc.value)
    out = tmp_path / "no" / "dir" / "out.json"
    assert reg.export_registry(str(out)) == str(out)
    assert json.loads(out.read_text(encoding="utf-8"))["models"] == []
    reg.storage_path = {"api_key": "SECRET4"}
    with pytest.raises(ValueError) as exc:
        reg.export_registry()
    assert "SECRET4" not in str(exc.value)


def _engine():
    engine = object.__new__(AvatarStateEngine)
    engine._lock = threading.RLock()
    engine._next_seq = 7
    engine._seen_event_ids = {"ev1": None}
    agent = _Agent(last_seq=3, last_event_id="ev1", updated_at=100.0)
    agent.scopes = {None: _Scope(
        state=AvatarState.WORKING,
        detail={"prompt": "hi", "nested": {"note": "ok"}})}
    agent.tasks = {"t1": _Task(
        status=AvatarTaskStatus.RUNNING, run_id="r1",
        detail={"note": "ok"}, last_seq=2, updated_at=99.0)}
    engine._agents = {"a1": agent}
    return engine


def test_avatar_export_tampered_cleaned_no_secret_no_alias():
    engine = _engine()
    engine._next_seq = {"api_key": "SECRET5"}
    engine._seen_event_ids = {"ev1": None, 123: None, "x" * 5000: None}
    agent = engine._agents["a1"]
    agent.last_seq = "banana"
    agent.last_event_id = {"token": "SECRET6"}
    agent.updated_at = float("inf")
    scope = agent.scopes[None]
    scope.completed_deadline = float("nan")
    scope.detail = {"api_key": "SECRET7", "nested": {"token": "SECRET8"}}
    scope.activity = {"type": "collaborating", "collaborators": "bob",
                      "step": {"x": 1}}
    task = agent.tasks["t1"]
    task.run_id = {"api_key": "SECRET9"}
    task.detail = {"password": "SECRET10", "nested": {"note": "ok"}}
    task.last_seq = "x"
    task.updated_at = "y"
    out = engine.export_state()
    text = json.dumps(out, allow_nan=False)
    for secret in ("SECRET5", "SECRET6", "SECRET7", "SECRET8",
                   "SECRET9", "SECRET10"):
        assert secret not in text
    assert out["next_seq"] == 1
    assert out["seen_event_ids"] == ["ev1"]
    row = out["agents"]["a1"]
    assert row["last_seq"] == -1
    assert row["last_event_id"] is None
    assert row["updated_at"] is None
    assert row["scopes"][0]["completed_deadline"] is None
    assert row["scopes"][0]["detail"] == {"nested": {}}
    assert row["scopes"][0]["activity"]["collaborators"] == ["bob"]
    assert row["tasks"][0]["run_id"] is None
    assert row["tasks"][0]["detail"] == {"nested": {"note": "ok"}}
    assert row["tasks"][0]["last_seq"] == -1
    assert row["tasks"][0]["updated_at"] is None
    out["agents"]["a1"]["tasks"][0]["detail"]["nested"]["note"] = "POISON"
    assert task.detail["nested"]["note"] == "ok"


def test_avatar_export_bad_shapes_read_empty_not_crash():
    engine = _engine()
    engine._agents["bad"] = {"api_key": "SECRET11"}
    engine._agents["a1"].scopes["t2"] = _Scope(state="working")
    engine._agents["a1"].scopes["t3"] = _Scope(state="bogus")
    engine._agents["a1"].tasks[42] = _Task()
    engine._agents["a1"].tasks["t4"] = _Task(status="running")
    engine._agents["a1"].tasks["t5"] = _Task(status="bogus")
    out = engine.export_state()
    assert "bad" not in out["agents"]
    states = {s["task_id"]: s["state"]
              for s in out["agents"]["a1"]["scopes"]}
    assert states == {None: "working", "t2": "working"}
    statuses = {t["task_id"]: t["status"]
                for t in out["agents"]["a1"]["tasks"]}
    assert statuses == {"t1": "running", "t4": "running"}
    engine._agents = "bare"
    engine._seen_event_ids = "ev1"
    out = engine.export_state()
    assert out["agents"] == {}
    assert out["seen_event_ids"] == []


def test_avatar_export_roundtrip_import():
    engine = _engine()
    out = engine.export_state()
    restored = _engine()
    restored._agents = {}
    restored.import_state(out)
    again = restored.export_state()
    assert again["next_seq"] == 7
    assert again["seen_event_ids"] == ["ev1"]
    assert again["agents"]["a1"]["scopes"][0]["state"] == "working"
    assert again["agents"]["a1"]["tasks"][0]["status"] == "running"
