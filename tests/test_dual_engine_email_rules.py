"""Dual-engine 308A: email rules judgement TS sole authority."""
from __future__ import annotations

import json
import re

import pytest

from src.ai.email_rules import (
    EmailMessage,
    EmailRule,
    add_rule,
    email_rules_enabled,
    load_rules,
    match_rule,
    poll_gmail_once,
    process_incoming_email,
)


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.email_rules_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_enabled_switch(monkeypatch):
    monkeypatch.delenv("JARVIS_EMAIL_RULES_ENABLED", raising=False)
    assert email_rules_enabled() is False
    for value in ("1", " true ", "YES", "on"):
        monkeypatch.setenv("JARVIS_EMAIL_RULES_ENABLED", value)
        assert email_rules_enabled() is True
    monkeypatch.setenv("JARVIS_EMAIL_RULES_ENABLED", "0")
    assert email_rules_enabled() is False


def test_match_rule_and_conditions():
    email = EmailMessage(
        message_id="m1", sender="Boss@Example.com",
        subject="Invoice 42 due", snippet="please pay",
        body="amount 10")
    assert match_rule(email, EmailRule(sender_contains="boss@")) is True
    assert match_rule(email, EmailRule(
        sender_contains="boss@", subject_contains="invoice",
        subject_regex=r"Invoice \d+", body_contains="AMOUNT")) is True
    assert match_rule(email, EmailRule(subject_contains="receipt")) is False
    assert match_rule(email, EmailRule()) is False
    assert match_rule(email, EmailRule(
        sender_contains="boss@", enabled=False)) is False
    assert match_rule(email, EmailRule(subject_regex="([")) is False


def test_rule_store_roundtrip_and_validation(tmp_path):
    path = tmp_path / "rules.json"
    assert load_rules(path) == []
    rule = add_rule(EmailRule(name="boss", sender_contains="boss@"), path)
    assert rule.id.startswith("emr-")
    assert [r.name for r in load_rules(path)] == ["boss"]
    with pytest.raises(ValueError, match="不认识的邮件动作"):
        add_rule(EmailRule(action="delete"), path)
    with pytest.raises(re.error):
        add_rule(EmailRule(subject_regex="(["), path)
    path.write_text("{bad", encoding="utf-8")
    assert load_rules(path) == []
    path.write_text(json.dumps([{"name": "x"}, 3, {"action": ""}]),
                    encoding="utf-8")
    loaded = load_rules(path)
    assert [r.name for r in loaded] == ["x", ""]
    assert loaded[1].action == "create_task"
    assert loaded[0].enabled is True


class _PlanStore:
    def __init__(self):
        self.calls = []

    def create_plan(self, **kwargs):
        self.calls.append(kwargs)
        return {"plan_id": "plan-1"}


def test_process_first_match_and_summary_states():
    email = EmailMessage(message_id="m1", sender="a@b.c",
                         subject="Hello", body="hi")
    store = _PlanStore()
    result = process_incoming_email(
        email, [EmailRule(subject_contains="nope")], plan_store=store)
    assert result["matched"] is False
    assert result["summary_status"] == "not_applicable"
    assert store.calls == []
    rules = [EmailRule(id="r1", subject_contains="hell",
                       action="create_task_and_summarize"),
             EmailRule(id="r2", subject_contains="hell")]
    result = process_incoming_email(email, rules, plan_store=store)
    assert result["rule_id"] == "r1"
    assert result["summary_status"] == "unavailable_no_model"
    assert store.calls[-1]["steps"][1]["title"] == "等模型配好再回摘要"
    result = process_incoming_email(
        email, rules, plan_store=store,
        summarizer=lambda _email: "  brief  ")
    assert result["summary_status"] == "ready"
    assert result["summary"] == "brief"
    result = process_incoming_email(
        email, rules, plan_store=store,
        summarizer=lambda _email: "   ")
    assert result["summary_status"] == "failed_empty"

    def _boom(_email):
        raise RuntimeError("model down")
    result = process_incoming_email(
        email, rules, plan_store=store, summarizer=_boom)
    assert result["summary_status"] == "failed"


def test_poll_gates(monkeypatch):
    monkeypatch.delenv("JARVIS_EMAIL_RULES_ENABLED", raising=False)
    result = poll_gmail_once()
    assert result["ran"] is False
    assert result["reason"] == "disabled"
