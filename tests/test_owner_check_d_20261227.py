"""owner-check-d guards (2026-12-27): owner gate / summary residual
shapes fail closed.  Probe-proven defects: is_root="false" passed
the owner-only gate returning a container principal, bare-string
subtree character-split into owners, summary counts int()-coerced,
telegram int sender unbounded crash, approvers uncapped."""
import pytest

from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, owner_actor_or_empty)
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import (
    _is_root, _owners_for, _principal, require_root_principal)
from src.gateway.owner_summary import _task_count


def test_owner_gate_false_string_never_root():
    for flag in ("false", 1, "yes", [1], {"x": 1}):
        viewer = GoalViewer(principal="alice", subtree=("alice",),
                            is_root=flag)
        assert _is_root(viewer) is False
        with pytest.raises(Exception) as exc:
            require_root_principal(viewer, "owner only")
        assert getattr(exc.value, "status_code", None) == 403
    root = GoalViewer(principal="alice", subtree=("alice",), is_root=True)
    assert _is_root(root) is True
    assert require_root_principal(root, "owner only") == "alice"


def test_owners_for_judged_shapes():
    viewer = GoalViewer(principal={"secret": "LEAK"}, subtree="alicebob",
                        standalone="false")
    assert _owners_for(viewer) == []
    viewer = GoalViewer(
        principal="human:alice",
        subtree=[{"secret": "LEAK"}, "bob", 123, None, "role:admin"],
        standalone=True)
    owners = _owners_for(viewer)
    assert owners == ["alice", "bob", "local-default"]
    assert not any("LEAK" in item for item in owners)
    viewer = GoalViewer(principal="alice", subtree=("alice",),
                        standalone="false")
    assert _owners_for(viewer) == ["alice"]
    assert _owners_for(None) is None


def test_principal_judged_never_repr():
    viewer = GoalViewer(principal={"secret": "LEAK"}, subtree=())
    assert _principal(viewer) == ""
    viewer = GoalViewer(principal="human:alice", subtree=())
    assert _principal(viewer) == "alice"
    assert _principal(None) == ""


def test_task_count_error_neutral_no_repr():
    class Ledger:
        def list_tasks(self, **kwargs):
            return {"total": {"secret": "LEAKME"}}

    with pytest.raises(ValueError) as exc:
        _task_count(Ledger(), "failed", [], [])
    assert "LEAKME" not in str(exc.value)

    class Good:
        def list_tasks(self, **kwargs):
            return {"total": 3}

    assert _task_count(Good(), "failed", [], []) == 3


def test_telegram_sender_int_bounded():
    assert channel_sender_or_none("telegram", 0) is None
    assert channel_sender_or_none("telegram", 10 ** 5000) is None
    assert channel_sender_or_none("telegram", -(10 ** 5000)) is None
    assert channel_sender_or_none("telegram", 123456789) == "123456789"
    assert channel_sender_or_none("telegram", -1001234567890) == \
        "-1001234567890"


def test_approvers_capped():
    assert approvers_or_none([f"u{i}" for i in range(5000)]) is None
    assert approvers_or_none(["alice", "bob"]) == frozenset(
        {"alice", "bob"})


def test_actor_max_len_judged():
    assert owner_actor_or_empty("hello world", max_len={"s": 1}) == \
        "hello world"
    assert owner_actor_or_empty("hello world", max_len=-3) == "hello world"
    assert owner_actor_or_empty("hello world", max_len=True) == "hello world"
    assert owner_actor_or_empty("hello world", max_len=5) == "hello"
