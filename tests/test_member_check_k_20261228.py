"""Member residual k: wrapped/overlay/leet/labelled identities.

Probe-proven 2026-12-28: wrapped/tail-variant ([alice]/alice•),
overlay and non-ASCII-namespace and leet-reserved space ids,
labelled PII / synonym-secret values and leet sensitive
spellings rode member/owner/gate/space/model identities and
squad name/kind beside the bare identity; leet/wrapped shadow
row keys (0wner/[role]) presented a second identity; wrapped/
leet team status read idle (failed revived); and a bare email
owner was refused (component regression vs member-check-i).
Judgement delegates to principal_names / retention / redaction /
privacy authorities; bare email, cafe, Alice Smith, llama3:8b
and openai/gpt-4 keep.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.member_value import (  # noqa: E402
    member_gate_id, member_id_or_none, member_model_id_or_none,
    member_owner_or_none, member_row_out, member_space_id_or_none,
    squad_member_row_out, team_member_row_out)

WRAPPED = ("[alice]", "\u00abalice\u00bb", "(alice)",
           "alice\u2022", "alice\u3002")
SPACE_BAD = WRAPPED + ("alice\u0336", "a\u0332lice",
                       "human\u5bc6alice", "role\U0001f600alice",
                       "nu11", "n0ne", "undef1ned",
                       "gl0bal_legacy", "alice\u2022bob")
LABELLED = ("\u8eab\u4efd\u8bc1\u53f7-110101199001011234",
            "magic_link-abc123", "passw0rd")


def test_wrapped_tail_identity_refused():
    for bad in WRAPPED:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_gate_id(bad) is None, bad
        assert member_model_id_or_none(bad) is None, bad
    assert member_owner_or_none("alice@example.com") == \
        "alice@example.com"
    assert member_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert member_owner_or_none("Alice Smith") == "Alice Smith"
    assert member_id_or_none("caf\u00e9") == "caf\u00e9"
    assert member_model_id_or_none("llama3:8b") == "llama3:8b"
    assert member_model_id_or_none("openai/gpt-4") == "openai/gpt-4"


def test_space_overlay_namespace_leet_refused():
    for bad in SPACE_BAD:
        assert member_space_id_or_none(bad) is None, repr(bad)
    assert member_space_id_or_none("ops") == "ops"
    assert member_space_id_or_none("\u4e2d\u6587") == "\u4e2d\u6587"


def test_labelled_pii_secret_identity_refused():
    for bad in LABELLED:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_space_id_or_none(bad) is None, bad
    squad = {"member_id": "m1", "owner": "alice", "kind": "ai",
             "name": "Bob", "agent_id": "a1", "model_id": "gpt",
             "active": 1, "created_at": 1, "updated_at": 2}
    assert squad_member_row_out(squad)["name"] == "Bob"
    for field, bad in (("name", LABELLED[0]), ("name", LABELLED[1]),
                       ("kind", "passw0rd"), ("owner", "[alice]")):
        row = dict(squad)
        row[field] = bad
        assert squad_member_row_out(row) is None, (field, bad)


def test_shadow_row_keys_and_team_status():
    row = {"space_id": "ops", "principal_id": "alice",
           "role": "owner", "created_at": 1}
    assert member_row_out(row)["role"] == "owner"
    for key in ("[role]", "r0le"):
        assert member_row_out({**row, key: "admin"}) is None, key
    squad = {"member_id": "m1", "owner": "alice", "kind": "ai",
             "name": "Bob", "agent_id": "a1", "model_id": "gpt",
             "active": 1, "created_at": 1, "updated_at": 2}
    assert squad_member_row_out({**squad, "0wner": "bob"}) is None
    team = {"role": "lead", "agent_id": "a1",
            "display_name": "Bob", "status": "idle",
            "consecutive_failures": 0, "escalated": 0,
            "updated_at": 1}
    for status, want in (("[running]", "running"),
                         ("runn1ng", "running"),
                         ("running\u2022", "running"),
                         ("f41led", "failed"),
                         ("garbage", "idle")):
        out = team_member_row_out({**team, "status": status},
                                  ("lead",))
        assert out["status"] == want, status
