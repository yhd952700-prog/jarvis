"""recovery-check 2026-12-27: recovery-code lifecycle judgement.

Probe-proven (temp dirs only): concurrent consume both succeeded,
a consume racing a rotate killed the freshly rotated code, clear
reason containers/secrets rode into the audit payload, an evil-eq
source/status member impersonated self_service+active and was
issued a code, a duplicated recovery hash verified as the wrong
account, a deleted root verified and was resurrected by consume,
a junk account row crashed verification, and parallel guesses
all passed the limiter check before any failure registered.
"""
import threading
from dataclasses import replace

import pytest

from src.kernels.identity import IdentityManager, _accounts


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.sqlite3"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE",
                       str(tmp_path / "humans.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "k" * 64)
    m = IdentityManager()
    _node, code = m.register_root_account("alice")
    _accounts.limiter.reset("recover:root")
    m._test_code = code
    return m


def test_authority_shapes():
    from src.common.recovery_value import (
        recovery_holder_kind, recovery_issue_allowed,
        recovery_reason_or_empty, recovery_use_allowed)
    assert recovery_reason_or_empty("local_handoff_failed") == \
        "local_handoff_failed"
    for bad in ({"api_key": "x"}, ["x"], "x\nforged", "y" * 100, 123,
                "Has Space", ""):
        assert recovery_reason_or_empty(bad) == "", bad
    root = dict(principal="alice", parent_id=None, depth=0,
                root_id="alice", source="runtime")
    assert recovery_holder_kind(**root) == "root"
    assert recovery_holder_kind(**{**root, "depth": 1}) is None
    assert recovery_holder_kind(**{**root, "root_id": "mallory"}) is None
    member = dict(principal="bob", parent_id="alice", depth=1,
                  root_id="alice", source="self_service")
    assert recovery_holder_kind(**member) == "self_service"
    assert recovery_holder_kind(
        **{**member, "source": "runtime"}) is None

    class EvilEq(str):
        def __eq__(self, other):
            return True
        __hash__ = str.__hash__
    assert recovery_holder_kind(
        **{**member, "source": EvilEq("x")}) is None
    assert recovery_issue_allowed("root", "suspended") is True
    assert recovery_issue_allowed("root", "deleted") is False
    assert recovery_issue_allowed("self_service", "pending_approval")
    assert recovery_use_allowed("root", "suspended") is True
    assert recovery_use_allowed("root", "deleted") is False
    assert recovery_use_allowed("self_service", "pending_approval") \
        is False
    assert recovery_use_allowed("root", EvilEq("x")) is False


def test_double_consume_only_one_wins(manager):
    code = manager._test_code
    orig = manager._verified_recovery_account
    barrier = threading.Barrier(2)

    def patched(c):
        node = orig(c)
        try:
            barrier.wait(timeout=5)
        except threading.BrokenBarrierError:
            pass  # post-fix consume is serialized; window is closed
        return node
    manager._verified_recovery_account = patched
    results = []

    def run():
        try:
            results.append(("ok", manager.consume_recovery_code(code)))
        except Exception as exc:  # noqa: BLE001
            results.append(("err", getattr(exc, "code", type(exc).__name__)))
    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r[0] for r in results) == ["err", "ok"]


def test_stale_consume_does_not_kill_rotated_code(manager):
    code = manager._test_code
    orig = manager._verified_recovery_account
    holder = {}

    def patched(c):
        node = orig(c)
        holder["new"] = manager.rotate_recovery_code("alice")
        return node
    manager._verified_recovery_account = patched
    with pytest.raises(Exception):
        manager.consume_recovery_code(code)
    manager._verified_recovery_account = orig
    _accounts.limiter.reset("recover:root")
    assert manager.verify_recovery_code(holder["new"]) == "alice"


def test_clear_reason_never_rides_audit(manager, monkeypatch):
    import src.kernels.audit as audit
    captured = []
    monkeypatch.setattr(audit, "log_event",
                        lambda **kw: captured.append(kw))
    for reason in ({"api_key": "SECRET123"}, "x\nforged", "y" * 100000,
                   ["SECRET123"], 123):
        manager.rotate_recovery_code("alice")
        captured.clear()
        assert manager.clear_recovery_code("alice", reason=reason) is True
        payload = str(captured[-1]["details"]) if captured else ""
        assert "SECRET123" not in payload
        assert "forged" not in payload
        assert len(payload) < 500


def test_evil_member_not_issued_and_dup_hash_ambiguous(manager):
    class EvilEq(str):
        def __eq__(self, other):
            return True
        __hash__ = str.__hash__
    root = manager._accounts["alice"]
    manager._accounts["mallory"] = replace(
        root, principal="mallory", parent_id="alice", depth=1,
        source=EvilEq("whatever"), status=EvilEq("whatever"))
    with pytest.raises(Exception):
        manager.rotate_recovery_code("mallory")
    # Duplicated hash: ambiguous, never verifies as either account.
    code = manager.rotate_recovery_code("alice")
    root = manager._accounts["alice"]
    manager._accounts = {
        "mallory": replace(root, principal="mallory", parent_id="alice",
                           depth=1, source="self_service",
                           status="active"),
        "alice": root,
    }
    _accounts.limiter.reset("recover:root")
    with pytest.raises(Exception):
        manager.verify_recovery_code(code)


def test_deleted_root_not_resurrected_junk_row_skipped(manager):
    code = manager._test_code
    root = manager._accounts["alice"]
    manager._accounts["alice"] = replace(root, status="deleted")
    _accounts.limiter.reset("recover:root")
    with pytest.raises(Exception):
        manager.verify_recovery_code(code)
    with pytest.raises(Exception):
        manager.consume_recovery_code(code)
    assert manager._accounts["alice"].status == "deleted"
    # Suspended root regain is the legacy contract: still works.
    manager._accounts["alice"] = replace(root, status="suspended")
    _accounts.limiter.reset("recover:root")
    assert manager.consume_recovery_code(code) == "alice"
    assert manager._accounts["alice"].status == "active"
    # Junk rows never crash verification of the real code.
    code = manager.rotate_recovery_code("alice")
    manager._accounts["junk"] = {"api_key": "SECRET123"}
    _accounts.limiter.reset("recover:root")
    assert manager.verify_recovery_code(code) == "alice"


def test_parallel_guesses_hit_limiter(manager):
    _accounts.limiter.reset("recover:root")
    results = []

    def guess():
        try:
            manager.verify_recovery_code(
                "RC-AAAA-AAAA-AAAA-AAAA-AAAA-AAAA")
            results.append("ok")
        except Exception as exc:  # noqa: BLE001
            results.append(getattr(exc, "code", type(exc).__name__))
    threads = [threading.Thread(target=guess) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ACCOUNT_RECOVERY_CODE_INVALID") <= 5
    assert results.count("ACCOUNT_RECOVERY_LOCKED") >= 15
