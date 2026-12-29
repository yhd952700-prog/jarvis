from src.common.chat_value import (
    judged_message_branch,
    message_branch_may_fork,
)

BASE = dict(role="user", message_id="msg-1", parent_id="msg-1",
            preserve_original=True, run_in_progress=False,
            branch_count=1)


def test_edit_user_message_forks_branch():
    assert judged_message_branch("edit", **BASE) == "fork_branch"
    assert message_branch_may_fork("edit", **BASE) is True
    assert judged_message_branch(
        "regenerate", **{**BASE, "role": "assistant"}) == "fork_branch"


def test_history_is_never_rewritten_in_place():
    # Editing a past message must fork; the original branch the
    # human saw (and any tool calls under it) stays intact.
    assert judged_message_branch(
        "edit", **{**BASE, "preserve_original": False}
    ) == "refuse_in_place_history_rewrite"
    assert message_branch_may_fork(
        "edit", **{**BASE, "preserve_original": False}) is False
    assert judged_message_branch(
        "edit", **{**BASE, "parent_id": "msg-9"}
    ) == "refuse_parent_mismatch"


def test_role_and_run_state_gate():
    assert judged_message_branch(
        "edit", **{**BASE, "role": "assistant"}
    ) == "refuse_edit_assistant"
    assert judged_message_branch(
        "regenerate", **BASE) == "refuse_regenerate_user"
    assert judged_message_branch(
        "edit", **{**BASE, "run_in_progress": True}
    ) == "refuse_run_in_progress"
    assert judged_message_branch(
        "edit", **{**BASE, "branch_count": 100}
    ) == "refuse_branch_limit"


def test_garbage_never_forks():
    for bad in ("delete", "EDIT", "", None, 1, True):
        assert judged_message_branch(bad, **BASE) is None
        assert message_branch_may_fork(bad, **BASE) is False
    for field, bad in (("role", "system"), ("message_id", ""),
                       ("preserve_original", "yes"),
                       ("run_in_progress", 1),
                       ("branch_count", -1), ("branch_count", True),
                       ("branch_count", "2")):
        assert judged_message_branch(
            "edit", **{**BASE, field: bad}) is None
