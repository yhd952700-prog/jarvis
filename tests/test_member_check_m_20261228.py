"""Member residual m: spaced/wrapped second identities, shadow keys.

Probe-proven 2026-12-29: spaced synonym/leet-reserved/wrapped
tokens (teacher account:alice, lead human<CJK>alice, team nu11,
<wrapped alice>, wrapped email local) rode member name/gate-name/
model (and owner for the non-ASCII namespace) beside the bare
identity while the unspaced spellings already refused; synonym-
namespace shadow row keys (account:role / account:owner) rode
beside the exact field presenting a second identity; leet shadow
params key 4uthor rode beside author in the dual-engine envelope
and bank params rode the error envelope; wrapped/leet team role
read as no row while wrapped/leet status already read the true
word; and an evil str subclass rode member_gate_names as one name.
Judgement delegates to mascot/principal/catalog/retention
authorities; Alice Smith, bare email, cafe, llama3:8b,
openai/gpt-4, docs/guide and prose keep.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.member_value import (  # noqa: E402
    judged_member_params, member_error_parts, member_gate_name,
    member_gate_names, member_model_id_or_none,
    member_owner_or_none, member_row_out, member_text_or_none,
    squad_member_row_out, team_member_row_out)

SPACED = ("teacher account:alice", "lead human\u5bc6alice",
          "team nu11", "lead \u3010alice\u3011")
WRAPPED = ("\u3010alice\u3011", "\u300aalice\u300b",
           "\u300calice\u300d", "\u3010alice\u3011@example.com")


def test_spaced_wrapped_second_identity_refused():
    for bad in SPACED + WRAPPED:
        assert member_text_or_none(bad, 128) is None, bad
        assert member_gate_name(bad) is None, bad
        assert member_model_id_or_none(bad) is None, bad
    assert member_owner_or_none("lead human\u5bc6alice") is None
    assert member_owner_or_none("team nu11") is None
    for keep in ("Alice Smith", "pin count is 3",
                 "bank account explained", "docs/guide",
                 "version 1.2.3", "caf\u00e9"):
        assert member_text_or_none(keep, 128) == keep, keep
    assert member_model_id_or_none("llama3:8b") == "llama3:8b"
    assert member_model_id_or_none("openai/gpt-4") == "openai/gpt-4"
    assert member_owner_or_none("alice@example.com") == \
        "alice@example.com"


def test_shadow_row_keys_refuse_row():
    row = {"space_id": "s1", "principal_id": "alice",
           "role": "owner", "created_at": 1}
    assert member_row_out(row)["role"] == "owner"
    for key in ("account:role", "account\u5bc6role",
                "worker:principal_id"):
        assert member_row_out(dict(row, **{key: "member"})) is None, key
    squad = {"member_id": "m1", "owner": "alice", "kind": "ai",
             "name": "Bob", "agent_id": "a1", "model_id": "gpt",
             "active": 1, "created_at": 1, "updated_at": 2}
    assert squad_member_row_out(squad)["owner"] == "alice"
    assert squad_member_row_out(
        dict(squad, **{"account:owner": "bob"})) is None


def test_params_shadow_key_and_error_params_cleaned():
    params = judged_member_params({
        "author": "alice", "4uthor": "bob", "token_count": 5,
        "nested": {"author": "alice", "4uthor": "bob",
                   "bank_account": "1"}})
    assert params == {"author": "alice", "token_count": 5,
                      "nested": {"author": "alice"}}
    parts = member_error_parts({
        "message": "bank_account-12345678 failed",
        "params": {"bank_account": "1", "author": "alice",
                   "4uthor": "bob"}})
    assert parts["params"] == {"author": "alice"}
    assert "12345678" not in parts["message"]


def test_team_role_wrapped_reads_true_word_and_gate_names_exact():
    for role in ("\u3010dev\u3011", "d3v", "dev\u3002", "[dev]"):
        out = team_member_row_out(
            {"role": role, "status": "f41led"}, ("dev", "ops"))
        assert out is not None and out["role"] == "dev", role
        assert out["status"] == "failed", role
    assert team_member_row_out(
        {"role": "nope", "status": "idle"}, ("dev",)) is None

    class EvilStr(str):
        pass
    assert member_gate_names(EvilStr("alice")) is None
    assert member_gate_names("alice") == ["alice"]
