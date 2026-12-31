"""T3 Code audit guard (queue 133, MIT design learned).

External coding-agent control plane: drives official harnesses
(Claude Code/Codex/Cursor/OpenCode/ACP) the owner already signed
into, never resells tokens, sessions/threads/worktrees/approvals
in one interface, approve from phone. Jarvis stricter: named
Space+worktree, registered harness only, owner subscription (no
token resale/credential borrowing), sandbox required (upstream
has none of its own), approvals owner-visible, spend cap,
garbage None never starts.
"""
from src.common.agent_value import (
    external_agent_may_start,
    judged_external_agent_session,
)

GOOD = dict(
    space_id="space-1",
    harness="claude-code",
    worktree="wt-1",
    owner_subscription=True,
    token_resale=False,
    credential_borrowing=False,
    sandbox=True,
    approvals_visible=True,
    spend_cap_usd=5,
    remote_approval=True,
)


def test_registered_harness_starts():
    assert judged_external_agent_session(**GOOD) == "start"
    assert external_agent_may_start(**GOOD) is True
    for h in ("codex", "cursor", "opencode", "acp"):
        assert judged_external_agent_session(
            **{**GOOD, "harness": h}) == "start"


def test_unregistered_and_wildcard_refused():
    assert judged_external_agent_session(
        **{**GOOD, "harness": "mystery"}) == "refuse_unregistered_harness"
    assert judged_external_agent_session(
        **{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"
    assert judged_external_agent_session(
        **{**GOOD, "worktree": ""}) == "refuse_no_worktree"


def test_no_resale_no_borrowing():
    assert judged_external_agent_session(
        **{**GOOD, "token_resale": True}) == "refuse_token_resale"
    assert judged_external_agent_session(
        **{**GOOD, "credential_borrowing": True}
    ) == "refuse_credential_borrowing"
    assert judged_external_agent_session(
        **{**GOOD, "owner_subscription": False}
    ) == "refuse_no_owner_subscription"


def test_sandbox_approvals_spend():
    assert judged_external_agent_session(
        **{**GOOD, "sandbox": False}) == "refuse_no_sandbox"
    assert judged_external_agent_session(
        **{**GOOD, "approvals_visible": False}
    ) == "refuse_approvals_hidden"
    assert judged_external_agent_session(
        **{**GOOD, "spend_cap_usd": 0}) == "refuse_spend_unbounded"
    assert judged_external_agent_session(
        **{**GOOD, "spend_cap_usd": 10000}) == "refuse_spend_unbounded"


def test_garbage_none_never_starts():
    for bad in (None, True, 5, [], {}):
        assert judged_external_agent_session(
            **{**GOOD, "harness": bad}) is None
    for bad in (None, True, "5", [], {}):
        assert external_agent_may_start(
            **{**GOOD, "spend_cap_usd": bad}) is False
    assert judged_external_agent_session(
        **{**GOOD, "sandbox": 1}) is None
