"""Dual-engine push ledger core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
import threading

import pytest


def _oneshot():
    from src.dual_engine.push_ledger import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.push_ledger as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _notify(tmp_path, *, attempted=None, sender=None, account="owner",
            item_id="evt1", ledger=None, client=None):
    from src.tasks.push_ledger import (
        load_push_ledger,
        notify_once,
        save_push_ledger,
    )

    path = tmp_path / "ledger.json"
    if ledger is not None:
        save_push_ledger(path, ledger)
    return notify_once(
        lock=threading.Lock(),
        attempted=attempted if attempted is not None else set(),
        load_ledger=lambda: load_push_ledger(path),
        save_ledger=lambda data: save_push_ledger(path, data),
        kind="patrol",
        item_id=item_id,
        id_field="event_id",
        payload={"title": "t", "body": "b", "url": "/", "tag": "x"},
        account=account,
        sender=sender,
        log_label="test",
        client=client,
    ), path


def test_dedup_and_status_judge_through_ts_core(ts_core, tmp_path):
    calls = []

    def sender(payload, account):
        calls.append((payload, account))
        return {"sent": 1, "failed": 0}

    attempted = set()
    result, path = _notify(tmp_path, attempted=attempted, sender=sender)
    assert result == {"status": "sent", "sent": 1, "failed": 0, "reason": ""}
    result, _ = _notify(tmp_path, attempted=attempted, sender=sender)
    assert result["status"] == "duplicate_skipped"
    assert len(calls) == 1
    # Ledger-only duplicate (fresh process set) also skips + marks.
    attempted2 = set()
    result, _ = _notify(tmp_path, attempted=attempted2, sender=sender)
    assert result["status"] == "duplicate_skipped"
    assert attempted2 == {"patrol:evt1"}
    assert len(calls) == 1


def test_no_id_no_account_and_reason_precedence(ts_core, tmp_path):
    result, _ = _notify(tmp_path, item_id="")
    assert result["status"] == "skipped_no_id"
    result, _ = _notify(tmp_path, account="  ", item_id="evt2")
    assert result == {"status": "skipped_no_account", "sent": 0,
                      "failed": 0, "reason": "no_account"}
    result, _ = _notify(
        tmp_path, item_id="evt3",
        sender=lambda payload, account: {"sent": 5, "reason": "disabled"})
    assert result["status"] == "skipped_disabled"
    assert result["sent"] == 5


def test_ledger_shape_judges_through_ts_core(ts_core, tmp_path):
    from src.tasks.push_ledger import load_push_ledger

    path = tmp_path / "ledger.json"
    assert load_push_ledger(path) == {"entries": {}}
    path.write_text('{"entries": {"k": {"n": 1}}}', encoding="utf-8")
    assert load_push_ledger(path)["entries"]["k"] == {"n": 1}
    path.write_text('{"other": 1}', encoding="utf-8")
    assert load_push_ledger(path) == {"other": 1, "entries": {}}
    path.write_text('[1, 2]', encoding="utf-8")
    assert load_push_ledger(path) == {"entries": {}}
    path.write_text('not json', encoding="utf-8")
    assert load_push_ledger(path) == {"entries": {}}


def test_core_unavailable_fails_closed_without_burning_dedup(tmp_path):
    from src.dual_engine.push_ledger import PushLedgerClient

    def dead_transport(request):
        raise RuntimeError("sidecar down")

    sent = []
    attempted = set()
    result, path = _notify(
        tmp_path, attempted=attempted,
        sender=lambda payload, account: sent.append(1) or {"sent": 1},
        client=PushLedgerClient(dead_transport))
    assert result["status"] == "failed"
    assert result["sent"] == 0
    assert sent == []  # fail closed: nothing sent
    assert attempted == set()  # dedup slot not burned; retry stays possible
    assert not path.exists()
