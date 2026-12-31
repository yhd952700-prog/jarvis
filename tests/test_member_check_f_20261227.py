"""Member residual f guards (member-check-f 2026-12-27).

Shadow/invisible/consistency shapes: giant/future epochs crashed
or pinned rows fresh, evil dict/role hooks crashed row reads,
fullwidth space/gate ids were second identities beside the
canonical Space, shadow role/status spellings read garbage/idle,
pure-punctuation names and secret-shaped space ids rode in, and
required-role / gate-name collections scanned unbounded.
"""
import time

from src.common.member_value import (
    member_epoch, member_gate_id, member_gate_names, member_owner_or_none,
    member_row_out, member_space_id_or_none, public_member_out,
    required_roles_or_none, squad_member_row_out, team_member_row_out,
)

SECRET = "sk-" + "a" * 24


class _EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError("hook " + SECRET)


class _EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("eq " + SECRET)

    __hash__ = str.__hash__


def test_epoch_giant_future_negative_zero():
    assert member_epoch(10 ** 400) == 0.0
    assert member_epoch(time.time() + 86400) == 0.0
    assert member_epoch(-0.0) == 0.0
    assert str(member_epoch(-0.0)) == "0.0"
    assert member_epoch(1700000000) == 1700000000.0


def test_row_evil_hooks_and_shadow_keys():
    row = {"space_id": "s1", "principal_id": "alice", "role": "owner"}
    assert member_row_out(_EvilDict(row)) is None
    assert member_row_out({**row, "role": _EvilStr("owner")}) is None
    assert member_row_out({**row, "role\u200b": "viewer"}) is None
    assert member_row_out(row)["role"] == "owner"
    assert team_member_row_out(_EvilDict(role="coder"), ("coder",)) is None
    assert team_member_row_out({"role": _EvilStr("coder")}, ("coder",)) is None
    squad = {"member_id": "m1", "owner": "alice", "kind": "bot",
             "name": "Bob", "agent_id": "", "active": 1}
    assert squad_member_row_out(_EvilDict(squad)) is None
    assert public_member_out(_EvilDict(squad))["name"] == ""


def test_shadow_identity_one_spelling():
    assert member_space_id_or_none("ｓ１") == "s1"
    assert member_space_id_or_none("s1") == "s1"
    assert member_gate_id("ａｇｅｎｔ１") == "agent1"
    # Stored shadow row is not canonical: skipped, never promoted.
    assert member_row_out({"space_id": "ｓ１", "principal_id": "alice",
                           "role": "owner"}) is None
    squad = squad_member_row_out(
        {"member_id": "m1", "owner": "ａｌｉｃｅ", "kind": "bot",
         "name": "Bob", "agent_id": "", "active": 1,
         "created_at": 200, "updated_at": 100})
    assert squad["owner"] == "alice"
    assert squad["updated_at"] >= squad["created_at"]


def test_shadow_vocabulary_reads_true_value():
    assert required_roles_or_none(["owner\u200b"]) == ("owner",)
    assert required_roles_or_none(["ｏｗｎｅｒ"]) == ("owner",)
    assert required_roles_or_none("owner\u200b") == ("owner",)
    team = team_member_row_out(
        {"role": "coder\u200b", "status": "ｒｕｎｎｉｎｇ"}, ("coder",))
    assert team["role"] == "coder"
    assert team["status"] == "running"


def test_substance_and_secret_ids_refused():
    assert member_space_id_or_none("!!!") is None
    assert member_space_id_or_none(SECRET) is None
    assert member_space_id_or_none("sk-\u0301" + "a" * 24) is None
    assert member_space_id_or_none("global_legacy") is None
    assert member_space_id_or_none("role:admin") is None
    assert member_owner_or_none("!!!") is None
    assert squad_member_row_out(
        {"member_id": "m1", "owner": "alice", "kind": "!!!",
         "name": "Bob", "agent_id": "", "active": 1}) is None
    # Legitimate symbol/accented names keep working.
    assert member_owner_or_none("café ★") == "café ★"


def test_collections_bounded():
    def endless():
        while True:
            yield "viewer"

    assert required_roles_or_none(endless()) == ()
    assert required_roles_or_none(["viewer"] * 5000) == ()
    assert required_roles_or_none(["viewer", "owner"]) == ("viewer", "owner")
    assert member_gate_names({str(i) for i in range(5000)}) is None
    assert member_gate_names(["alice"]) == ["alice"]
