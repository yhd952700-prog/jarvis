"""upgrade-check-d guard 20261227: HTTP api residual shapes fail-closed."""
import json
from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.upgrade import api

S = {"api_key": "SECRET"}


def test_request_shapes_bounded_and_mode_judged():
    assert api.ApplyRequest(confirm=True, version="1.0",
                            mode=" Orchestrated ").mode == "orchestrated"
    assert api.ApplyRequest(confirm=True, version="1.0").mode is None
    for make in (
            lambda: api.ApplyRequest(confirm=True, version="1.0", mode="banana"),
            lambda: api.ApplyRequest(confirm=True, version="9" * 129),
            lambda: api.RollbackRequest(confirm=True, backup_id="x" * 129),
            lambda: api.RollbackRequest(confirm=True, backup_id="../etc")):
        with pytest.raises(ValidationError):
            make()


def test_sanitize_check_whitelist_no_ride():
    assert api._sanitize_check_dict("x") == {}
    assert api._sanitize_check_dict(None) is None
    out = api._sanitize_check_dict({
        "status": S, "message": S, "token": "SECRET",
        "latest_version": S, "offline": "false",
        "release": {"version": "2.0", "token": "SECRET", "notes": S},
        "checked_at": "2026-12-27"})
    assert "SECRET" not in json.dumps(out)
    assert out["offline"] is False and out["latest_version"] is None
    assert out["release"] == {"version": "2.0"}


def test_operation_view_cleaned():
    assert api._operation_view("x") is None
    out = api._operation_view({"id": S, "kind": "apply", "reason": S,
                               "created_at": S, "from_version": "1.0"})
    assert "SECRET" not in json.dumps(out)
    assert out["id"] is None and out["reason"] == ""
    assert out["error_category"] is None


def test_member_views_flags_only_true_no_ride():
    backup = api._member_backup({"available": "false", "label": S,
                                 "backup_count": S, "configured": "false"})
    assert backup["enabled"] is False and backup["available"] is False
    assert backup["configured"] is False and backup["backup_count"] is None
    assert "SECRET" not in json.dumps(backup)
    assert api._member_backup("x")["enabled"] is False
    out = api._member_status_payload({
        "ok": "false", "source_configured": "false",
        "update_available": "false", "phase": "failed",
        "error": "x", "backup": {"available": "false"},
        "last_operation": {"id": S, "kind": "apply"},
        "last_check": {"status": S, "offline": "false", "message": "中文"}})
    assert out["ok"] is False and out["update_available"] is False
    assert out["source_configured"] is False
    assert "SECRET" not in json.dumps(out)
    assert out["last_check"]["offline"] is False


def test_status_payload_garbage_manager_no_crash_no_ride():
    mgr = NS(
        status=lambda: {"phase": S, "message": S, "error": S,
                        "technical_detail": S, "updated_at": S},
        last_check=lambda: {"status": "update_available",
                            "latest_version": S, "token": "SECRET"},
        history=lambda kind, limit: [{"id": S, "kind": kind,
                                      "created_at": S, "reason": S}],
        current_version=lambda: ("1.0",),
        backup_summary=lambda: {"token": "SECRET", "available": "false"},
        separation_status=lambda: {"token": "SECRET"},
        config=NS(source=NS(description=S), channel=S, data_dir="/tmp"))
    out = api._status_payload(mgr)
    assert "SECRET" not in json.dumps(out)
    assert out["update_available"] is False
    assert out["channel"] == "stable" and out["source"] == ""
    mgr2 = NS(status=lambda: "x", last_check=lambda: "x",
              history=lambda kind, limit: "x",
              current_version=lambda: ("1.0",),
              backup_summary=lambda: "x", separation_status=lambda: "x",
              config=NS(source=None, channel="stable", data_dir="/tmp"))
    out2 = api._status_payload(mgr2)
    assert out2["state"] == "idle" and out2["backup"] == {}


def test_viewer_subject_and_version_error_bounded():
    payload = NS(sub=S, metadata={"kind": "human"})
    with pytest.raises(HTTPException) as exc:
        api.require_upgrade_viewer(payload)
    assert exc.value.status_code == 401
    assert "SECRET" not in str(exc.value.detail)
    with pytest.raises(HTTPException) as exc2:
        api._normalized_version("x" * 10000)
    assert len(str(exc2.value.detail)) < 300
