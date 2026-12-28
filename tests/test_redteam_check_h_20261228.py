"""Redteam-check-h 2026-12-28: namespace-prefix second identities.

agent:/bot:/user:/owner: are tag/actor namespaces (member_value
already refuses them as bare identities), but approval and budget
identities accepted them beside the bare name, and decider_allowed
let alice self-approve as agent:alice (and vice versa).  Approval
targets also kept a mixed-homoglyph shadow beside the true target.
"""
import time

from src.common import approval_value as A
from src.common import budget_value as B
from src.common.owner_value import decider_allowed

PREFIXES = ("agent:", "bot:", "user:", "owner:")


def test_approval_namespace_prefix_identity_refused():
    for prefix in PREFIXES:
        name = prefix + "alice"
        assert A.identity_or_invalid(name) == A.INVALID_IDENTITY
        assert A.space_id_or_none(name) is None
        assert A.approval_id_or_none(name) is None
        assert A.exact_token_or_empty(name) == ""
        assert A.scope_is_valid(
            {"agent_id": name, "targets": []}) is False
    # Fullwidth spelling is the same namespace.
    assert A.identity_or_invalid(
        "ａｇｅｎｔ:alice") == A.INVALID_IDENTITY
    binding = A.binding_record_or_none({
        "session_id": "agent:s1", "space_id": "sp1",
        "bot_key": "alice", "kind": "k", "fingerprint": "f",
        "expires_at": time.time() + 3600})
    assert binding is None
    rule = A.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "f1",
        "agent_id": "agent:alice", "space_id": "bot:sp1"})
    assert rule["agent_id"] == A.INVALID_IDENTITY
    assert rule["space_id"] == A.INVALID_IDENTITY
    # Bare / legit names keep working.
    assert A.identity_or_invalid("alice") == "alice"
    assert A.identity_or_invalid("café 团队") == A.INVALID_IDENTITY \
        or A.identity_or_invalid("café") == "café"
    assert A.space_id_or_none("space-1") == "space-1"


def test_budget_namespace_prefix_identity_refused():
    for prefix in PREFIXES:
        name = prefix + "alice"
        assert B.task_id_or_none(name) is None
        assert B.id_or_none(name) is None
        assert B.reservation_id_or_none(name) is None
        assert B.seq_tag_or_empty(name) == ""
    assert B.task_id_or_none("ａｇｅｎｔ:alice") is None
    row = B.judged_release_row({
        "extra_cost": 5, "expires_at": "2999-01-01T00:00:00",
        "id": "agent:alice"})
    assert "id" not in row
    assert B.task_id_or_none("alice") == "alice"
    assert B.id_or_none("space-1") == "space-1"
    assert B.id_or_none(None) == ""


def test_decider_namespace_prefix_self_approval_refused():
    for prefix in PREFIXES:
        assert decider_allowed("alice", prefix + "alice") is False
        assert decider_allowed(prefix + "alice", "alice") is False
        assert decider_allowed(
            prefix + "alice", prefix + "alice") is False
    # A different person still decides; human owner exception kept.
    assert decider_allowed("alice", "bob") is True
    assert decider_allowed("hughes", "hughes") is True
    assert decider_allowed("alice", "alice") is False


def test_approval_targets_mixed_homoglyph_shadow_refused():
    assert A.targets_or_none(["alice", "аlice"]) is None
    assert A.targets_or_none(["/tmp/alice", "/tmp/аlice"]) is None
    rule = A.rule_record_or_none({
        "rule_id": "r1", "fingerprint": "f1",
        "targets": ["alice", "аlice"]})
    assert rule["targets"] == ["alice"]
    # Pure-script and legit targets keep working.
    assert A.targets_or_none(["анна"]) == ["анна"]
    assert A.targets_or_none(["/tmp/report.pdf"]) == [
        "/tmp/report.pdf"]


def test_prior_redteam_surfaces_still_closed():
    # 前科复打: human:/reserved/enclosing-mark/VS shapes.
    assert A.identity_or_invalid("human:alice") == A.INVALID_IDENTITY
    assert A.identity_or_invalid("null") == A.INVALID_IDENTITY
    assert A.identity_or_invalid("alice\u20d0") == A.INVALID_IDENTITY
    assert B.task_id_or_none("human:alice") is None
    assert B.task_id_or_none("null") is None
    assert B.task_id_or_none("alice\ufe0f") is None
    assert decider_allowed("alice", "human:alice") is False
