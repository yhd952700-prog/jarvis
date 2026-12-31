"""Member residual g: homoglyph/reserved identities, evil str.

Probe-proven 2026-12-28: a Cyrillic-homoglyph or reserved
placeholder (null/none/undefined/n/a) space/principal row read
as a canonical membership beside the real identity, reserved
owner/member/agent/model ids rode in squad rows, and evil
str-subclass space/principal/gate values were promoted to the
canonical identity (hooks could run on later comparisons).
Session/identity/consent faces already refuse these; the
member face now delegates the same reserved/homoglyph
judgement, exact str only.  cafe/Chinese/pure non-Latin kept.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.member_value import (  # noqa: E402
    member_gate_id, member_gate_name, member_gate_space,
    member_id_or_none, member_owner_or_none, member_row_out,
    member_space_id_or_none, squad_member_row_out,
    team_member_row_out)

CYR_A = "\u0430"  # Cyrillic small a, looks like Latin a
RESERVED = ("null", "none", "undefined", "n/a", "global_legacy",
            "__unassigned__", "role:admin", "principal:alice")


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("eq hook")

    def __hash__(self):
        raise RuntimeError("hash hook")


def test_space_and_principal_homoglyph_reserved_refused():
    for bad in RESERVED + (CYR_A + "lice", "\u04551"):
        assert member_space_id_or_none(bad) is None, bad
        assert member_row_out(dict(
            space_id=bad, principal_id="alice", role="owner",
            created_at=100.0)) is None, bad
        assert member_row_out(dict(
            space_id="s1", principal_id=bad, role="owner",
            created_at=100.0)) is None, bad
    assert member_space_id_or_none("caf\u00e9") == "caf\u00e9"
    assert member_space_id_or_none("\u4e2d\u6587") == "\u4e2d\u6587"
    assert member_row_out(dict(
        space_id="s1", principal_id="alice", role="owner",
        created_at=100.0))["principal_id"] == "alice"


def test_owner_and_id_reserved_refused():
    for bad in RESERVED:
        assert member_owner_or_none(bad) is None, bad
        assert member_id_or_none(bad) is None, bad
        assert member_gate_id(bad) is None, bad
    assert member_owner_or_none("alice") == "alice"
    assert member_id_or_none("caf\u00e9") == "caf\u00e9"


def test_squad_and_team_reserved_ids_refused():
    base = dict(member_id="m1", owner="alice", kind="ai",
                name="Bob", agent_id="a1", model_id=None,
                active=1, created_at=100.0, updated_at=100.0)
    assert squad_member_row_out(dict(base)) is not None
    for field in ("member_id", "owner", "agent_id", "model_id"):
        for bad in ("null", "role:admin"):
            assert squad_member_row_out(
                {**base, field: bad}) is None, (field, bad)
    team = dict(role="coder", agent_id="a1", display_name="Bob",
                status="idle", consecutive_failures=0,
                escalated=0, updated_at=100.0,
                model_config_id="", model_provider="",
                model_name="", model_base_url="")
    assert team_member_row_out(dict(team), ("coder",)) is not None
    assert team_member_row_out(
        {**team, "agent_id": "null"}, ("coder",))["agent_id"] == ""


def test_evil_str_subclass_never_promoted():
    assert member_space_id_or_none(EvilStr("s1")) is None
    assert member_row_out(dict(
        space_id=EvilStr("s1"), principal_id="alice",
        role="owner")) is None
    assert member_row_out(dict(
        space_id="s1", principal_id=EvilStr("alice"),
        role="owner")) is None
    assert member_gate_space(EvilStr("s1")) is None
    assert member_gate_id(EvilStr("a1")) is None
    assert member_gate_name(EvilStr("alice")) is None
    assert member_gate_space("s1") == "s1"
    assert member_gate_name("alice") == "alice"
