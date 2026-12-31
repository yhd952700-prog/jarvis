"""Profile-check-g: variant/overlay identity, bare-email keep,
wrapped/leet vocabulary (2026-12-28)."""
from src.common import profile_value as pv


def test_variant_overlay_identity_refused():
    for bad in ("alice•bob", "alice⁄bob", "alice⧵bob",
                "alice⦂bob", "alice⸱bob", "alice։bob",
                "alice।bob", "alice∷bob", "alice˸bob",
                "a\u0336lice"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("space_id", bad) is None, bad
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{bad}/avatar") == "", bad
    assert pv.profile_or_none("name", "alice.bob") == "alice.bob"
    assert pv.profile_or_none("name", "mary-ann") == "mary-ann"
    assert pv.profile_or_none("name", "café") == "café"
    assert pv.registry_or_none("model_id", "llama3:8b") == "llama3:8b"


def test_bare_email_identity_kept_labelled_refused():
    assert pv.profile_or_none(
        "name", "alice@example.com") == "alice@example.com"
    assert pv.registry_or_none(
        "parent_agent_id", "alice@example.com") == "alice@example.com"
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/alice@example.com/avatar",
        "alice@example.com") == \
        "/v1/workbench/bots/alice@example.com/avatar"
    assert pv.profile_or_none(
        "job", "email: alice@example.com") is None
    assert pv.profile_or_none(
        "name", "email: alice@example.com") is None


def test_wrapped_leet_vocabulary_reads_true_word():
    for shape in ("[blob]", "blob。", "bl0b", "«blob»"):
        assert pv.registry_or_none("shape", shape) == "blob", shape
    assert pv.registry_or_none("shape", "not-a-shape") is None
    for field in ("[name]", "name。", "n4me", "«name»"):
        assert pv.profile_or_empty(field, "alice") == "alice", field
    assert pv.profile_or_empty("nope", "alice") == ""


def test_department_wrapped_overlay_refused():
    for bad in ("[sales]", "«sales»", "a\u0336lice"):
        assert pv.registry_or_none("department", bad) is None, bad
    assert pv.registry_or_none(
        "department", "sales, ops") == "sales, ops"
    assert pv.registry_or_none("department", "R&D") == "R&D"
    assert pv.registry_or_none("department", "财务部") == "财务部"
