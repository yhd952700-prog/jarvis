"""upgrade-check-b guards: orchestrator journal/request/commit/port shapes."""
import json
import pytest
from src.upgrade import orchestrator as o

def test_journal_garbage_cleaned_and_update_works(tmp_path):
    p=o.journal_path(tmp_path); p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"schema":o.JOURNAL_SCHEMA,"phase":["x"],"events":"abc","gateway_pid":"x","gateway_port":99999,"attempt":"z","message":{"token":1},"token":"secret"}))
    j=o.Journal.load(tmp_path)
    assert j is not None and "token" not in j.data
    assert j.data["phase"]=="idle" and j.data["events"]==[] and j.data["gateway_pid"]==0
    j.update("checking",message="m",backup_id=["x"],health={"ok":"false"})
    assert j.data["phase"]=="checking" and j.data["backup_id"]=="" 
    s=o.orchestration_summary(tmp_path); assert s["phase"]=="checking" and s["gateway_port"]==0

def test_needs_recovery_and_busy_garbage():
    assert o.needs_recovery(["x"]) is False
    assert o.needs_recovery({"phase":["checking"]}) is False
    assert o.needs_recovery({"phase":"checking"}) is True
    b=o.OrchestratorBusy({"token":"s"})
    assert b.phase=="未知" and "token" not in str(b)

def test_commit_marker_schema_and_override(tmp_path):
    o.commit_path(tmp_path).parent.mkdir(parents=True,exist_ok=True)
    o.commit_path(tmp_path).write_text(json.dumps({"schema":"evil","to_version":"9","token":"s"}))
    assert o.load_commit_marker(tmp_path) is None
    o.write_commit_marker(tmp_path,{"schema":"evil","committed_at":"x","from_version":"0.1","to_version":"0.2","backup_id":"b","token":"s","health":{"ok":True,"token":"s"}})
    m=o.load_commit_marker(tmp_path)
    assert m["schema"]=="jarvis.upgrade-commit/1" and m["committed_at"]!="x" and "token" not in m and m["to_version"]=="0.2"

def test_request_garbage_rejected_and_write_judged(tmp_path):
    o.request_path(tmp_path).parent.mkdir(parents=True,exist_ok=True)
    o.request_path(tmp_path).write_text(json.dumps({"schema":o.REQUEST_SCHEMA,"version":["1"],"port":"abc","python":{"x":1},"app_root":123}))
    assert o.read_request(tmp_path) is None
    for kw in [dict(version=["1"],app_root=tmp_path),dict(version="",app_root=tmp_path),dict(version="1",app_root=tmp_path,port=True),dict(version="1",app_root=tmp_path,port=99999),dict(version="1",app_root=tmp_path,port=float("nan")),dict(version="1",app_root=tmp_path,python=["x"]),dict(version="1",app_root=["x"])]:
        with pytest.raises((ValueError,TypeError)):
            o.write_request(tmp_path,**kw)
    ok=o.write_request(tmp_path,version="0.2.0",app_root=tmp_path,port=8765)
    assert o.read_request(tmp_path)==ok

def test_recorded_gateway_port_judged(tmp_path,monkeypatch):
    (tmp_path/"run").mkdir()
    for v in [True,99999,3.9,-1,"abc"]:
        (tmp_path/"run"/"instance.json").write_text(json.dumps({"port":v}))
        monkeypatch.setenv("PORT","99999")
        assert o.recorded_gateway_port(tmp_path)==8080
    (tmp_path/"run"/"instance.json").write_text(json.dumps({"port":"8765"}))
    assert o.recorded_gateway_port(tmp_path)==8765
