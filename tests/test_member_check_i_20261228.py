"""Member residual i: namespace/alias/Co-Cn identities.

Probe-proven 2026-12-28: space:/company:/system:/member: and
separator human/alice spellings rode as member/owner/agent/
model/gate identities beside the bare identity, Windows alias
and path ids (CON/con.txt/alice./alice:ads/a/b/../alice) rode
the same faces, and private-use/unassigned codepoints rode
space ids -- approval/consent/space faces already refuse
these.  Namespace judgement delegates to principal_names, the
component judgement to path_value; model ids keep their
legitimate colon/slash forms (llama3:8b, openai/gpt-4).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.member_value import (  # noqa: E402
    member_gate_id, member_id_or_none, member_model_id_or_none,
    member_owner_or_none, member_space_id_or_none,
    squad_member_row_out)

NAMESPACE = ("space:ops", "company:acme", "system:root",
             "member:alice", "team:ops", "admin:alice",
             "human/alice", "agent/alice", "human|alice")
ALIAS = ("CON", "con.txt", "nul", "COM1", "lpt9.log", "alice.",
         "alice:ads", "a/b", "../alice", "..\\alice")


def test_namespace_second_identity_refused():
    for bad in NAMESPACE:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_gate_id(bad) is None, bad
        assert member_model_id_or_none(bad) is None, bad
    assert member_model_id_or_none("llama3:8b") == "llama3:8b"
    assert member_model_id_or_none("openai/gpt-4") == "openai/gpt-4"


def test_windows_alias_path_identity_refused():
    for bad in ALIAS:
        assert member_id_or_none(bad) is None, bad
        assert member_owner_or_none(bad) is None, bad
        assert member_gate_id(bad) is None, bad
    for bad in ("CON", "con.txt", "nul", "COM1"):
        assert member_model_id_or_none(bad) is None, bad
    assert member_owner_or_none("alice@example.com") == "alice@example.com"
    assert member_owner_or_none("Alice Smith") == "Alice Smith"
    assert member_id_or_none("caf\u00e9") == "caf\u00e9"
    assert member_id_or_none("console") == "console"


def test_space_id_private_unassigned_refused():
    for bad in ("alice\ue000", "alice\u0378", "ops\uf8ff"):
        assert member_space_id_or_none(bad) is None, repr(bad)
    assert member_space_id_or_none("ops") == "ops"
    assert member_space_id_or_none("\u4e2d\u6587") == "\u4e2d\u6587"


def test_squad_row_namespace_alias_skipped():
    squad = {"member_id": "m1", "owner": "alice", "kind": "ai",
             "name": "Bob", "agent_id": "a1", "model_id": "gpt",
             "active": 1, "created_at": 1, "updated_at": 2}
    assert squad_member_row_out(squad)["member_id"] == "m1"
    for field, bad in (("member_id", "space:m1"), ("owner", "CON"),
                       ("agent_id", "../a1"),
                       ("model_id", "system:gpt")):
        row = dict(squad)
        row[field] = bad
        assert squad_member_row_out(row) is None, (field, bad)
