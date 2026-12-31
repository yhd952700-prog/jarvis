"""Dual-engine support ticket core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.support_ticket import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch, tmp_path):
    import src.dual_engine.support_ticket as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    monkeypatch.setenv(
        "JARVIS_SUPPORT_TICKETS_FILE", str(tmp_path / "tickets.json"))
    return client


def test_ticket_judges_through_ts_core(ts_core):
    from src.support import tickets as store

    with pytest.raises(ValueError, match="工单标题不能为空"):
        store.create_ticket(subject="   ")
    first = store.create_ticket(subject="  a   b  ", category="")
    assert first["subject"] == "a b"
    assert first["category"] == "feedback"
    assert first["status"] == "open"
    second = store.create_ticket(subject="x" * 300, body="y" * 9000)
    assert len(second["subject"]) == 200
    assert len(second["body"]) == 8000
    assert [t["id"] for t in store.list_tickets()] == [
        second["id"], first["id"]]
    assert [t["id"] for t in store.list_tickets("open")] == [
        second["id"], first["id"]]
    with pytest.raises(store.InvalidTicketTransition, match="未知工单状态"):
        store.list_tickets("done")
    with pytest.raises(store.InvalidTicketTransition, match="未知工单状态"):
        store.transition_ticket("missing", "done")
    moved = store.transition_ticket(first["id"], "in_progress")
    assert moved["status"] == "in_progress"
    closed = store.transition_ticket(first["id"], "closed")
    assert closed["closed_at"] is not None
    with pytest.raises(
            store.InvalidTicketTransition, match="不能从 closed 转到 open"):
        store.transition_ticket(first["id"], "open")
    with pytest.raises(store.TicketNotFound):
        store.transition_ticket("missing", "closed")


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.support_ticket as contract
    from src.dual_engine.support_ticket import SupportTicketClient
    from src.support import tickets as store

    monkeypatch.setenv(
        "JARVIS_SUPPORT_TICKETS_FILE", str(tmp_path / "tickets.json"))

    def down(request):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(
        contract, "default_client", lambda: SupportTicketClient(down))
    with pytest.raises(Exception, match="sidecar down|unavailable"):
        store.create_ticket(subject="hello")
    with pytest.raises(Exception, match="sidecar down|unavailable"):
        store.list_tickets()
