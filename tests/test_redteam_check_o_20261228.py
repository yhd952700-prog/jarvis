"""Redteam-check-o: separator/camel shadow fields + secret synonyms.

Space-check-d folded separator/camel shadow keys to one identity;
approval binding/rule shadow judgement only folded fullwidth, so
``amount-cap``/``amountCap`` beside ``amount_cap`` (or alone) was a
second, unjudged claim.  Binding kind/fingerprint and rule
fingerprint still rode Windows-alias/path spellings.  Decision
extra_inputs carried pwd/passphrase/totp secret-synonym keys (the
memory stripping table learned them in credential-check-f, the log
judged_jsonable table did not) and separator reserved keys.
Budget release rows truncated fractional calls/tokens, a
future-granted row presented (and counted active), and a negative
or astronomical reserve amount judged as real money.
"""
import time
from datetime import datetime, timedelta

from src.common import approval_value as a
from src.common import budget_value as b

BIND = {"session_id": "s1", "space_id": "sp1", "bot_key": "bot1",
        "kind": "desktop", "fingerprint": "fp1",
        "expires_at": time.time() + 3600, "consumed": False}
RULE = {"rule_id": "r1", "fingerprint": "fp1", "amount_cap": 10}


def test_separator_camel_shadow_fields_refused():
    for key in ("amount-cap", "amountCap", "amount cap", "amount.cap",
                "amount/cap"):
        assert a.rule_record_or_none({**RULE, key: 999999}) is None, key
        shadow_only = {"rule_id": "r1", "fingerprint": "fp1", key: 10}
        assert a.rule_record_or_none(shadow_only) is None, key
    for key in ("consumed-at", "consumedAt", "expires-at",
                "session-id", "botKey"):
        assert a.binding_record_or_none(
            {**BIND, key: time.time()}) is None, key
    assert a.rule_record_or_none(RULE)["amount_cap"] == 10.0
    assert a.binding_record_or_none(BIND) is not None
    assert a.scope_is_valid({"space_id": "sp1", "agent_id": "alice",
                             "agent-id": "mallory"}) is False
    assert a.scope_is_valid({"space_id": "sp1", "space-id": "evil",
                             "agent_id": "alice"}) is False
    assert a.scope_is_valid({"space_id": "sp1",
                             "agent_id": "alice"}) is True


def test_binding_rule_kind_fingerprint_alias_refused():
    for field, value in (("kind", "CON"), ("kind", "a/b"),
                         ("fingerprint", "../fp"),
                         ("fingerprint", "CON.txt"),
                         ("fingerprint", "alice:ads")):
        assert a.binding_record_or_none(
            {**BIND, field: value}) is None, (field, value)
    for value in ("../fp", "CON.txt", "alice:ads"):
        assert a.rule_record_or_none(
            {**RULE, "fingerprint": value}) is None, value
    assert a.binding_record_or_none(
        {**BIND, "kind": "desktop.approval"}) is not None


def test_decision_extra_secret_synonyms_and_reserved():
    for extra in ({"pwd": "hunter2"}, {"passphrase": "hunter2"},
                  {"totp": "123456"}, {"seed_phrase": "words"},
                  {"recovery_code": "x"}, {"signing_key": "x"},
                  {"x": {"pwd": "hunter2"}}, {"tit-le": "x"},
                  {"opera.tion": "x"}, {"rea-son": "x"}):
        assert a.decision_extra_or_none(extra) is None, extra
    assert a.decision_extra_or_none({"command": "ls"}) == {
        "command": "ls"}


def test_budget_release_row_fractional_and_future_grant():
    now = datetime.now()
    row = b.judged_release_row({
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "extra_calls": 1.9, "extra_tokens": 2.9, "extra_cost": 1.5})
    assert row["extra_calls"] == 0 and row["extra_tokens"] == 0
    assert row["extra_cost"] == 1.5
    future = b.judged_release_row({
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "granted_at": (now + timedelta(hours=12)).isoformat(),
        "extra_cost": 5})
    assert future is None
    ok = b.judged_release_row({
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "granted_at": now.isoformat(), "extra_calls": 2.0})
    assert ok is not None and ok["extra_calls"] == 2


def test_budget_amount_negative_or_astronomical_refused():
    assert b.amount_or_none(-5) is None
    assert b.amount_or_none(1e308) is None
    assert b.amount_or_none(2) == 2.0
    assert b.amount_or_none(0) == 0.0


def test_prior_rounds_still_closed():
    assert a.identity_or_invalid("human:alice") == a.INVALID_IDENTITY
    assert a.identity_or_invalid("null") == a.INVALID_IDENTITY
    assert b.id_or_none("CON") is None
    assert a.rule_record_or_none(
        {**RULE, "amount_cap": True})["amount_cap"] == a.INVALID_IDENTITY
