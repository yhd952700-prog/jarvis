"""Invite check c 2026-12-27: invite-link atomicity residual faces.

Prior batches judged activation-code shapes (invite a/b) and invite
row/token shapes (token-c).  What remained: create/redeem were
load-modify-save with no lock, so concurrent redeems of a one-time
link succeeded many times and concurrent creates lost most invites;
expired rows accumulated forever; InviteBody coerced ttl "7"/True;
an evil-eq role impersonated a known role; unbounded stored
timestamps rode back out; a failed attempt-count persist still
reported a plain invalid code (restart would reset the count).
"""
from __future__ import annotations

import json
import threading

import pytest

from src.gateway import a2a
from src.kernels.identity import IdentityManager
from src.kernels.identity import _accounts as A


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2a_state.json"
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    return path


def _run_concurrent(fn, n=20):
    results = []
    threads = [threading.Thread(target=lambda: results.append(fn()))
               for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_concurrent_redeem_exactly_once(state_file):
    inv = a2a.create_invite("m1", created_by="owner")
    results = _run_concurrent(lambda: a2a.redeem_invite(inv["token"])["ok"])
    assert sum(results) == 1
    assert a2a.invite_status(inv["token"])["state"] == "used"


def test_concurrent_create_loses_none(state_file):
    counter = iter(range(20))
    lock = threading.Lock()

    def create():
        with lock:
            i = next(counter)
        return a2a.create_invite(f"m{i}", created_by="owner")["token"]

    tokens = _run_concurrent(create)
    assert len(tokens) == 20
    assert all(a2a.invite_status(t)["ok"] for t in tokens)


def test_create_prunes_expired_invites(state_file):
    expired = {
        "principal": "old", "role": "viewer", "created_by": "owner",
        "created_at": "2020-01-01T00:00:00+00:00",
        "expires_at": "2020-01-08T00:00:00+00:00",
        "used": False, "used_at": None,
    }
    state_file.write_text(json.dumps(
        {"invites": {a2a._invite_digest("old-token"): expired}}),
        encoding="utf-8")
    a2a.create_invite("m1", created_by="owner")
    stored = json.loads(state_file.read_text(encoding="utf-8"))
    assert a2a._invite_digest("old-token") not in stored["invites"]


def test_invite_body_ttl_not_coerced(state_file):
    for bad in ("7", True, 1.9):
        with pytest.raises(Exception):
            a2a.InviteBody(principal="m", ttl_days=bad)
    assert a2a.InviteBody(principal="m", ttl_days=7).ttl_days == 7


def test_evil_role_and_huge_timestamps_fail_closed(state_file):
    class EvilStr(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    with pytest.raises(ValueError):
        a2a.create_invite("m1", created_by="owner", role=EvilStr("x"))
    row = {
        "principal": "m1", "role": "viewer", "created_by": "owner",
        "created_at": "x" * 100000,
        "expires_at": "2999-01-01T00:00:00+00:00",
        "used": False, "used_at": "y" * 100000,
    }
    state_file.write_text(json.dumps(
        {"invites": {a2a._invite_digest("t"): row}}), encoding="utf-8")
    assert a2a.invite_status("t")["ok"] is False
    assert a2a.redeem_invite("t")["ok"] is False


def test_failed_attempt_persist_is_not_plain_invalid():
    A.limiter.reset("activate:mem")
    node = A.AccountNode(
        principal="mem", parent_id="root", depth=1, root_id="root",
        permissions=frozenset(), status=A.ACCOUNT_STATUS_PENDING,
        activation_hash=A.hash_code("AC-TEST-CODE"),
        activation_expires_at=A.expires_at())
    m = object.__new__(IdentityManager)
    m._lock = threading.RLock()
    m._accounts = {"mem": node}
    m._identities = {}
    m._principal_index = {}
    m._persist_account = lambda n: False
    m._account_audit = lambda **k: None
    m._audit_denial = lambda **k: None
    with pytest.raises(A.AccountError) as exc:
        m.verify_activation_code("mem", "AC-WRONG")
    assert exc.value.status_code == 503
    # In-memory count still advances so this process keeps limiting.
    assert m._accounts["mem"].activation_attempts == 1
