"""Member residual l: synonym namespace / bank-pin / dot-leet labels.

Probe-proven 2026-12-28: synonym namespace identities
(account:/person:/worker:alice, non-ASCII separator
account<CJK>alice / worker<emoji>alice, leet 4ccount:alice)
rode member model/name/gate-name (and every face for the
non-ASCII separator) beside the bare identity while
mascot/grant/profile faces already refused them; bank/pin
labelled values (my pin is <digits>, credit-score spaced)
and dot/slash/leet labelled values (magic.link.<value>,
magic/link/<value>, credit.sc0re.750, magic_1ink-<value>,
spaced magic_1ink <value> / credit sc0re 750) rode member
identities and squad name/kind; and bank/pin/PII/synonym
params keys rode the dual-engine IPC envelope.  Judgement
delegates to the mascot synonym-namespace / labelled-text /
secret-key authorities; bare email, Alice Smith, cafe,
llama3:8b, openai/gpt-4, read:docs and prose keep.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.member_value import (  # noqa: E402
    judged_member_params, member_gate_id, member_gate_name,
    member_id_or_none, member_model_id_or_none,
    member_owner_or_none, member_space_id_or_none,
    member_text_or_none, squad_member_row_out)

SYNONYM = ("account:alice", "person:alice", "worker:alice",
           "account\u5bc6alice", "worker\U0001f600alice",
           "4ccount:alice")
LABELLED = ("my pin is 1234", "\u4fe1\u7528\u5206 750",
            "magic.link.abc123", "credit.sc0re.750",
            "magic_1ink-abc123", "magic_1ink abc123",
            "credit sc0re 750")


def test_synonym_namespace_refused():
    for bad in SYNONYM:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_gate_id(bad) is None, bad
        assert member_space_id_or_none(bad) is None, bad
        assert member_model_id_or_none(bad) is None, bad
        assert member_text_or_none(bad, 128) is None, bad
        assert member_gate_name(bad) is None, bad
    assert member_model_id_or_none("llama3:8b") == "llama3:8b"
    assert member_model_id_or_none("openai/gpt-4") == "openai/gpt-4"
    assert member_model_id_or_none("read:docs") == "read:docs"
    assert member_text_or_none("Alice Smith", 128) == "Alice Smith"
    assert member_text_or_none("docs/guide", 128) == "docs/guide"


def test_bank_pin_dot_leet_labelled_refused():
    for bad in LABELLED:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_model_id_or_none(bad) is None, bad
        assert member_text_or_none(bad, 128) is None, bad
        assert member_gate_name(bad) is None, bad
    assert member_model_id_or_none("magic/link/abc123") is None
    assert member_text_or_none("magic/link/abc123", 128) is None
    squad = {"member_id": "m1", "owner": "alice", "kind": "ai",
             "name": "Bob", "agent_id": "a1", "model_id": "gpt",
             "active": 1, "created_at": 1, "updated_at": 2}
    assert squad_member_row_out(squad)["name"] == "Bob"
    for field, bad in (("name", LABELLED[0]), ("name", LABELLED[2]),
                       ("kind", "credit sc0re 750"),
                       ("owner", "account\u5bc6alice")):
        row = dict(squad)
        row[field] = bad
        assert squad_member_row_out(row) is None, (field, bad)
    for keep in ("pin count is 3", "bank account explained",
                 "credit score explained", "password manager",
                 "token count 5", "version 1.2.3"):
        assert member_text_or_none(keep, 128) == keep, keep
    assert member_owner_or_none("alice@example.com") == \
        "alice@example.com"
    assert member_id_or_none("caf\u00e9") == "caf\u00e9"


def test_params_sensitive_keys_dropped():
    params = judged_member_params({
        "space_id": "ops", "author": "alice", "token_count": 5,
        "bank_account": "123", "pin_code": "1", "ssh_key": "x",
        "voter_id": "1", "credit_score": 750,
        "magic_link": "x", "passw0rd": "x",
        "nested": {"bank_account": "1", "role": "owner"}})
    assert params == {"space_id": "ops", "author": "alice",
                      "token_count": 5,
                      "nested": {"role": "owner"}}
