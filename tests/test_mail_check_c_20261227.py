import json
import pytest
from src.ai.email_rules import (EmailMessage, EmailRule, add_rule,
    load_rules, mailbox_status, match_rule, process_incoming_email,
    save_rules)
from src.integrations.google_workspace import GmailClient, apply_mail_rules

SECRET = "sk-SECRETVALUE123456"

class Store:
    def __init__(self, result=None):
        self.calls = []
        self.result = {"plan_id": "p1"} if result is None else result
    def create_plan(self, **kw):
        self.calls.append(kw)
        return self.result

def test_load_duplicate_keys_and_unbounded(tmp_path):
    p = tmp_path / "r.json"
    p.write_text('[{"id":"1","sender_contains":"a","enabled":false,"enabled":true}]')
    assert load_rules(p) == []
    p.write_text(json.dumps([{"id": str(i), "sender_contains": "a"}
                             for i in range(5000)]))
    assert len(load_rules(p)) <= 1000
    p.write_text("[" + " " * 2_000_000 + "]")
    assert load_rules(p) == []

def test_save_add_neutral_and_exact(tmp_path):
    with pytest.raises(ValueError):
        save_rules("abc", tmp_path / "s.json")
    with pytest.raises(ValueError) as e:
        save_rules([EmailRule(id=SECRET, sender_contains="a"),
                    EmailRule(id=SECRET, sender_contains="b")],
                   tmp_path / "s.json")
    assert SECRET not in str(e.value)
    with pytest.raises(ValueError) as e:
        add_rule(EmailRule(sender_contains="a", action=SECRET),
                 tmp_path / "r.json")
    assert SECRET not in str(e.value)

def test_process_container_fields_no_repr():
    store = Store()
    out = process_incoming_email(
        EmailMessage("m", [SECRET], [SECRET]),
        [EmailRule(id="1", sender_contains="a")], plan_store=store)
    # container sender/subject cannot match a sender rule
    assert out["matched"] is False and store.calls == []
    store = Store(result={"plan_id": [SECRET]})
    out = process_incoming_email(
        EmailMessage("m", "a@b", "hi"),
        [EmailRule(id=[SECRET], sender_contains="a")],
        plan_store=store, owner_account_id="root")
    assert out["plan_id"] is None and out["rule_id"] is None
    assert SECRET not in json.dumps(store.calls, default=str)
    with pytest.raises(ValueError):
        process_incoming_email(
            EmailMessage("m", "a@b", "hi"),
            [EmailRule(id="1", sender_contains="a")],
            plan_store=Store(), owner_account_id=[SECRET])
    assert process_incoming_email(
        EmailMessage("m", "a@b", "hi"), "abc",
        plan_store=Store())["matched"] is False

def test_summary_and_enabled_exact():
    rule = EmailRule(id="2", sender_contains="a",
                     action="create_task_and_summarize")
    out = process_incoming_email(
        EmailMessage("m", "a@b", "hi"), [rule], plan_store=Store(),
        summarizer=lambda e: {"x": SECRET})
    assert out["summary"] is None and out["summary_status"] == "failed"
    out = process_incoming_email(
        EmailMessage("m", "a@b", "hi"), [rule], plan_store=Store(),
        summarizer=lambda e: "S" * 100000)
    assert len(out["summary"]) <= 10000
    assert match_rule(EmailMessage("m", "a@b", "hi"),
                      EmailRule(sender_contains="a", enabled="false")) is False
    out = process_incoming_email(
        EmailMessage("m", "a@b", "hi"), [rule], plan_store=Store(["x"]))
    assert out["matched"] is True and out["plan_id"] is None

def test_mailbox_fake_connected(monkeypatch):
    import src.integrations.google_workspace as gw
    monkeypatch.setattr(gw, "google_status",
                        lambda *a, **k: {"configured": "false",
                                         "status": [SECRET]})
    out = mailbox_status()
    assert out["connected"] is False
    assert SECRET not in json.dumps(out)

def test_gmail_send_and_apply_residual(monkeypatch):
    import src.integrations.google_workspace as gw
    class Resp:
        def raise_for_status(self): pass
        def json(self): raise ValueError(SECRET)
    class Client:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def post(self, *a, **k): return Resp()
    monkeypatch.setattr(gw, "_client", lambda transport=None: Client())
    c = GmailClient(token="tok")
    assert c.send_message("a@b.com", "hi", "body") == {"id": "", "sent": True}
    class Evil(dict):
        def get(self, k, d=None): raise RuntimeError(SECRET)
    assert apply_mail_rules(Evil(subject="待办")) is None
    out = apply_mail_rules(
        {"subject": "待办 x", "from": "Bob <b@x>", "id": [SECRET],
         "snippet": "s" * 5000},
        rules=[{"id": [SECRET], "name": [SECRET],
                "match_subject_contains": ["待办"]}])
    assert out is not None and SECRET not in json.dumps(out)
    assert out["external_ref"] == "gmail:" and out["rule_id"] == ""
