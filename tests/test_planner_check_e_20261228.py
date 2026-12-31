"""Planner-check-e residual guards (2026-12-28).

Spaced-token / wrapped / namespace second identities rode planner
labels, bot refs and roster rows beside the bare identity; shadow
spellings posed second capabilities/requirements/inputs; labelled
text rode goal/comment/note/prompt bodies; stored-row unknown keys
carried sensitive/shadow/labelled facts and wrapped status read
phantom; garbage prefixes hid true roster/capability rows.
"""
from src.common.planner_value import (
    approval_view_or_none, audit_event_view_or_none, bot_ref_or_none,
    capabilities_or_none, emit_facts_or_none, labels_or_none,
    plan_body_text_or_none, plan_inputs_or_none,
    plan_optional_body_or_none, plan_prompt_or_none,
    plan_row_view, plan_title_text_or_none, present_keys_or_none,
    requirements_or_none, roster_employee_or_none, targets_or_none,
)


def test_identity_labels_and_shadow_duplicates():
    for bad in ("teacher account:alice", "lead human密alice",
                "team nu11", "【alice】", "account:alice",
                "tenant:alice", "nu11"):
        assert bot_ref_or_none(bad) is None, bad
        assert labels_or_none([bad]) is None, bad
    assert bot_ref_or_none("alice") == "alice"
    assert bot_ref_or_none("alice@example.com") == "alice@example.com"
    assert bot_ref_or_none("global_legacy") == "global_legacy"
    assert labels_or_none(["read:docs", "llama3:8b",
                           "token_count", "author"]) == [
        "read:docs", "llama3:8b", "token_count", "author"]
    # Shadow spellings are one capability, first spelling wins.
    assert labels_or_none(["read", "r3ad", "【read】"]) == ["read"]
    assert capabilities_or_none(
        ["read", "r3ad", "【read】"]) == ["read"]
    assert requirements_or_none(
        {"author": ["read"], "4uthor": ["write"]}) is None
    assert present_keys_or_none(
        {"author": 1, "4uthor": 2}) is None
    assert present_keys_or_none({"author": 1, "path": 0}) == [
        "author", "path"]
    assert roster_employee_or_none({
        "name": "teacher account:alice", "role": "coder",
        "capabilities": ["read"], "agent_ids": ["alice"]}) is None
    assert roster_employee_or_none({
        "name": "Alice Smith", "role": "my pin is 1234",
        "capabilities": ["read"], "agent_ids": ["alice"]}) is None
    assert roster_employee_or_none({
        "name": "Alice Smith", "role": "coder",
        "capabilities": ["read", "【read】"],
        "agent_ids": ["alice"]}) == {
            "name": "Alice Smith", "role": "coder",
            "capabilities": ["read"], "agent_ids": ["alice"]}


def test_targets_and_labelled_bodies():
    for bad in ("docs/【alice】.txt", "team nu11.txt",
                "magiclinkSECRETVALUE123.txt",
                "docs/teacher account:alice.txt"):
        assert targets_or_none([bad]) is None, bad
    assert targets_or_none(
        ["docs/guide.txt", "password-manager.txt",
         "café.txt"]) == [
             "docs/guide.txt", "password-manager.txt", "café.txt"]
    for bad in ("my pin is 1234", "magiclinkSECRETVALUE123",
                "credit score 750"):
        assert plan_body_text_or_none(bad) is None, bad
        assert plan_optional_body_or_none(bad) is None, bad
        assert plan_prompt_or_none(bad) is None, bad
        assert plan_title_text_or_none(bad) is None, bad
    assert plan_body_text_or_none(
        "token count 5, bank account explained") == \
        "token count 5, bank account explained"
    assert plan_title_text_or_none("Weekly report") == "Weekly report"


def test_stored_views_clean_and_vocab():
    row = plan_row_view({
        "plan_id": "【p1】", "title": "Weekly report",
        "goal": "magiclinkSECRETVALUE123",
        "status": "【completed】",
        "created_by": "teacher account:alice",
        "author": "alice", "4uthor": "bob",
        "bank_account": "123", "note": "my pin is 1234",
        "token_count": 5, "steps": []})
    assert row["plan_id"] == ""
    assert row["goal"] == ""
    assert row["status"] == "completed"
    assert row["created_by"] == ""
    assert row["author"] == "alice"
    assert "4uthor" not in row
    assert "bank_account" not in row
    assert "note" not in row
    assert row["token_count"] == 5
    approval = approval_view_or_none({
        "approval_id": "【a1】", "status": "appr0ved",
        "decided_by": "teacher account:alice",
        "comment": "my pin is 1234",
        "expires_at": 9999999999}, 0)
    assert approval["approval_id"] == ""
    assert approval["status"] == "approved"
    assert approval["decided_by"] == ""
    assert approval["comment"] == ""
    assert emit_facts_or_none(
        {"plan_id": "p1", "title": "Weekly report"},
        {"bot_id": "teacher account:alice", "n": 1,
         "note": "ok", "title": "Step"}) is None
    emit = emit_facts_or_none(
        {"plan_id": "p1", "title": "Weekly report"},
        {"bot_id": "alice", "n": 1,
         "note": "magiclinkSECRETVALUE123", "title": "Step"})
    assert emit["note"] == ""
    audit = audit_event_view_or_none({
        "event_id": "【e1】",
        "principal_id": "teacher account:alice",
        "outcome": "【ok】",
        "details": {"action": "workflow.plan.created",
                    "bank_account": "123",
                    "note": "my pin is 1234",
                    "author": "alice", "4uthor": "bob"}})
    assert audit["event_id"] == ""
    assert audit["principal_id"] == ""
    assert audit["outcome"] == "ok"
    assert audit["details"] == {
        "action": "workflow.plan.created", "author": "alice"}


def test_inputs_shadow_and_garbage_prefix():
    assert plan_inputs_or_none(
        {"author": "a", "4uthor": "b"}) is None
    assert plan_inputs_or_none(
        {"nested": {"author": "a", "4uthor": "b"}}) is None
    assert plan_inputs_or_none(
        {"author": "alice@example.com", "token_count": 5}) == {
            "author": "alice@example.com", "token_count": 5}
    # Cheap garbage does not eat the capability budget.
    caps = capabilities_or_none([None] * 600 + ["read"])
    assert caps == ["read"]
    from src.common.planner_value import roster_list_or_empty
    raw = [None] * 300 + [{
        "name": "Alice Smith", "role": "coder",
        "capabilities": ["read"], "agent_ids": ["alice"]}]
    roster = roster_list_or_empty(raw)
    assert [row["name"] for row in roster] == ["Alice Smith"]
