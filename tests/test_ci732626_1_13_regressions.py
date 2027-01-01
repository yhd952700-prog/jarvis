"""CI 53076732626 lines 1-13 regression guards.

These cases pin the producer/consumer shapes that caused the
failures, without deleting tests, lowering assertions, skipping,
or mocking the production path under test.
"""

import multiprocessing
import os
import shutil

from src.ai.budget import _clean_row_cached
from src.automation.confirm import SqliteConfirmationBroker
from src.common.audit_value import trail_details_or_none


def test_policy_traceability_producer_shape_survives_audit_details():
    details = trail_details_or_none({
        "policy_traceability": ["RULE:default_deny:deny"],
        "policy_unresolved_operands": ["action.name"],
        "policy_rule": "default_deny",
    })

    assert details == {
        "policy_traceability": ["RULE:default_deny:deny"],
        "policy_unresolved_operands": ["action.name"],
        "policy_rule": "default_deny",
    }
    assert trail_details_or_none({
        "policy_traceability": ["Bad Rule"],
    }) == {"policy_traceability": "[redacted]"}


def test_confirmation_broker_remints_secret_shaped_token(tmp_path, monkeypatch):
    import src.automation.confirm as confirm

    minted = iter(["00" + "A" * 41, "A" * 43])
    monkeypatch.setattr(
        confirm.secrets, "token_urlsafe", lambda _size: next(minted))

    broker = SqliteConfirmationBroker(str(tmp_path / "tickets.db"))
    ticket = broker.issue(
        principal="h",
        principal_kind="human",
        session_id="s",
        step_no=1,
        action_fingerprint="f",
        preview="p",
    )

    assert ticket.ticket == "A" * 43
    consumed = broker.consume(
        ticket=ticket.ticket,
        principal="h",
        session_id="s",
        step_no=1,
        action_fingerprint="f",
    )
    assert consumed.ok is True


def test_budget_clean_row_cache_is_exact_and_mutation_isolated():
    row = {
        "window": "2027-01",
        "usage": {
            "calls": 2,
            "tokens": 3,
            "cost": 0.5,
            "cost_complete": True,
            "cost_unknown_calls": 0,
            "last_source": "x",
            "updated_at": "t",
        },
        "releases": [],
        "space_id": "s1",
        "updated_at": "t",
        "api_key": "secret-value",
    }

    cleaned = _clean_row_cached("employee", row)
    assert "api_key" not in cleaned
    assert cleaned["usage"]["calls"] == 2

    cleaned["usage"]["calls"] = 999
    assert _clean_row_cached("employee", row)["usage"]["calls"] == 2

    changed = dict(row)
    changed["usage"] = dict(row["usage"], calls=9)
    assert _clean_row_cached("employee", changed)["usage"]["calls"] == 9


def _epoch_worker(queue):
    from src.common.warning_value import epoch_or_none

    queue.put([epoch_or_none(1700000000 + i) for i in range(8)])


def test_warning_resident_client_is_fork_safe(monkeypatch):
    assert shutil.which("node") or os.environ.get("JARVIS_NODE_BIN")

    import src.dual_engine.warning_value_judgement as contract
    from src.common.warning_value import epoch_or_none

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    assert epoch_or_none(1700000000) == 1700000000.0

    ctx = multiprocessing.get_context("fork")
    queue = ctx.Queue()
    processes = [ctx.Process(target=_epoch_worker, args=(queue,))
                 for _ in range(4)]
    for process in processes:
        process.start()
    try:
        results = [queue.get(timeout=60) for _ in processes]
    finally:
        for process in processes:
            process.join(timeout=60)
            if process.is_alive():
                process.terminate()
                process.join(timeout=10)

    assert [process.exitcode for process in processes] == [0, 0, 0, 0]
    expected = [float(1700000000 + i) for i in range(8)]
    assert results == [expected, expected, expected, expected]
    assert epoch_or_none(1700000001) == 1700000001.0
