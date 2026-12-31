"""Dual-engine 296th batch A: correction rules
judgement sole authority is the TS core
(correction.rules)."""
import json

import pytest

from src.ai import correction_rules as cr


def _store(tmp_path):
    return cr.CorrectionRuleStore(str(tmp_path / "rules.json"))


def test_scope_and_add_validation(tmp_path):
    store = _store(tmp_path)
    assert cr.normalise_scope("") == "*"
    assert cr.normalise_scope(" GLOBAL ") == "*"
    assert cr.normalise_scope("全部") == "*"
    assert cr.normalise_scope(" Alice ") == "Alice"
    with pytest.raises(cr.CorrectionRuleError):
        cr.normalise_scope("x" * 129)
    with pytest.raises(cr.CorrectionRuleError):
        store.add_rule("Alice", "   ")
    with pytest.raises(cr.CorrectionRuleError):
        store.add_rule("Alice", "y" * 2001)
    # Content gate precedes the scope gate (legacy order).
    with pytest.raises(cr.CorrectionRuleError) as exc:
        store.add_rule("x" * 129, "")
    assert "不能为空" in str(exc.value)
    rule = store.add_rule(
        " Alice ", "  不要重犯  ", source=" s " * 300,
        by="", now=1000.0)
    assert rule["bot"] == "Alice"
    assert rule["scope"] == "bot"
    assert rule["content"] == "不要重犯"
    assert len(rule["source"]) == 500
    assert rule["created_by"] == "owner"
    assert rule["status"] == "active"
    assert rule["history"] == [
        {"event": "created", "at": 1000.0, "by": "owner"}]
    glob = store.add_rule("all", "全局规矩", now=1001.0)
    assert glob["bot"] == "*"
    assert glob["scope"] == "global"


def test_list_effective_and_block(tmp_path):
    store = _store(tmp_path)
    store.add_rule("Alice", "alice rule", now=1.0)
    store.add_rule("*", "global rule", now=2.0)
    store.add_rule("Bob", "bob rule", now=3.0)
    effective = store.list_rules(effective_for="Alice")
    assert [r["content"] for r in effective] == [
        "global rule", "alice rule"]
    assert [r["content"] for r in store.list_rules(bot="*")] == [
        "global rule"]
    assert len(store.list_rules()) == 3
    block = store.rules_block_for("Alice")
    assert block.startswith(cr.BLOCK_HEADER)
    assert "- （全局）global rule" in block
    assert "- （Bot Alice）alice rule" in block
    assert "bob rule" not in block
    assert store.rules_block_for("Carol").count("global rule") == 1


def test_revoke_idempotent_and_history_trim(tmp_path):
    store = _store(tmp_path)
    rule = store.add_rule("Alice", "rule", now=1.0)
    with pytest.raises(cr.CorrectionRuleError):
        store.revoke_rule("  ")
    with pytest.raises(cr.CorrectionRuleError):
        store.revoke_rule("rule-missing")
    revoked = store.revoke_rule(
        rule["id"], by="boss", reason="r" * 600, now=2.0)
    assert revoked["status"] == "revoked"
    assert revoked["revoked_by"] == "boss"
    assert len(revoked["revoke_reason"]) == 500
    assert len(revoked["history"][-1]["reason"]) == 600
    again = store.revoke_rule(rule["id"], by="other", now=3.0)
    assert again == revoked
    assert store.list_rules() == []
    assert len(store.list_rules(include_revoked=True)) == 1
    assert store.get_rule(rule["id"])["status"] == "revoked"
    assert store.get_rule("nope") is None


def test_store_row_normalisation(tmp_path):
    path = tmp_path / "rules.json"
    path.write_text(json.dumps({"version": 1, "rules": [
        {"id": " a ", "bot": "global", "content": " keep ",
         "status": "weird", "source": "x" * 600,
         "history": "not-a-list"},
        {"id": "", "content": "drop"},
        {"id": "b", "content": "  "},
        {"id": "c", "bot": "x" * 129, "content": "drop long bot"},
        "not-a-dict",
        {"id": "d", "bot": "Alice", "content": "revoked one",
         "status": "revoked"},
    ]}), encoding="utf-8")
    store = cr.CorrectionRuleStore(str(path))
    rows = store.list_rules(include_revoked=True)
    assert [r["id"] for r in rows] == ["a", "d"]
    assert rows[0]["bot"] == "*"
    assert rows[0]["status"] == "active"
    assert len(rows[0]["source"]) == 500
    assert rows[0]["history"] == []
    assert rows[0]["created_by"] == "owner"


def test_contract_space_claim_mismatch_refused():
    from src.dual_engine import correction_rules_judgement as c

    with pytest.raises(c.CorrectionRulesRefusalError):
        c.judge("correction_rules", "global_legacy", {
            "phase": "scope", "eq_lower": [True] + [False] * 6,
            "eq_raw": [False] * 7, "length": 0,
            "correction_rules_space_id": "other"})
