"""I/J v64: MCP write-call pending admission cap.

Probe before fix: 60 distinct-argument request_write_call calls
all admitted, 60 pending approvals created, zero rejection -- a
looping dispatcher could flood the owner's approval queue and the
workflow ledger (run+step+approval rows each) without bound, and
every create scans all pending/approved candidates so it also
slows quadratically. Now JARVIS_MCP_MAX_PENDING_WRITE_CALLS
(default 32, clamp [1,256], garbage fallback) is enforced inside
the store create transaction (count + create atomic, so
concurrency/restart cannot race or reset the budget); reuse of an
existing pending call still returns it without a new slot; full
fails fast mcp_write_pending_busy retryable creating nothing;
deciding a pending call frees a slot; gateway maps it to 503.
"""
from __future__ import annotations

import pathlib
import threading

import pytest

from src.mcp_client import approval_flow
from src.mcp_client.approval_flow import MCPWritePendingBusyError, _max_pending_write_calls
from src.workflow.store import WorkflowStore


def _store(tmp_path, monkeypatch, cap="2"):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("JARVIS_MCP_MAX_PENDING_WRITE_CALLS", cap)
    return WorkflowStore(str(tmp_path / "wf.db"))


def _request(store, x):
    return approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": x},
        submitted_by="owner", owner_account_id="owner", store=store)


def _pending(store):
    return store.list_approvals(status="pending", limit=50)


def test_pending_cap_full_rejects_without_creating(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    _request(store, 1)
    _request(store, 2)
    with pytest.raises(MCPWritePendingBusyError,
                       match="待批准") as caught:
        _request(store, 3)
    assert caught.value.retryable is True
    assert caught.value.code == "mcp_write_pending_busy"
    assert len(_pending(store)) == 2


def test_reuse_at_cap_returns_existing_without_slot(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    first = _request(store, 1)
    _request(store, 2)
    dup = _request(store, 1)
    assert dup["approval_id"] == first["approval_id"]
    assert dup["reused"] is True
    assert len(_pending(store)) == 2


def test_decide_frees_slot(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    first = _request(store, 1)
    _request(store, 2)
    with pytest.raises(MCPWritePendingBusyError):
        _request(store, 3)
    decided = approval_flow.decide_write_call(
        first["approval_id"], approver="owner", approved=False,
        store=store)
    assert decided["ok"] is True
    assert _request(store, 3)["status"] == "pending"
    assert len(_pending(store)) == 2


def test_concurrent_creators_cannot_race_past(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch, cap="4")
    outcomes = []

    def create(i):
        try:
            _request(store, i)
            outcomes.append("created")
        except MCPWritePendingBusyError:
            outcomes.append("busy")

    threads = [threading.Thread(target=create, args=(i,))
               for i in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert outcomes.count("created") == 4
    assert outcomes.count("busy") == 12
    assert len(_pending(store)) == 4


def test_env_clamp_and_garbage_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_MAX_PENDING_WRITE_CALLS", "garbage")
    assert _max_pending_write_calls() == 32
    monkeypatch.setenv("JARVIS_MCP_MAX_PENDING_WRITE_CALLS", "0")
    assert _max_pending_write_calls() == 1
    monkeypatch.setenv("JARVIS_MCP_MAX_PENDING_WRITE_CALLS", "99999")
    assert _max_pending_write_calls() == 256
    monkeypatch.delenv("JARVIS_MCP_MAX_PENDING_WRITE_CALLS")
    assert _max_pending_write_calls() == 32


def test_gateway_maps_pending_busy_503_retryable():
    source = pathlib.Path("src/gateway/mcp.py").read_text(
        encoding="utf-8")
    assert "MCPWritePendingBusyError" in source
    assert '"code": "mcp_write_pending_busy", "retryable": True' \
        in source
