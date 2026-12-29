from src.common.learning_value import (
    judged_learning_transfer,
    learning_may_transfer,
)

BASE = dict(scope="same_space", owner_approved=False,
            deidentified=False, provenance="run-1")


def test_same_space_learning_stays_home():
    assert judged_learning_transfer(
        "learned_knowledge", **BASE) == "transfer_same_space"
    assert judged_learning_transfer(
        "user_memory", **BASE) == "transfer_same_space"
    assert learning_may_transfer("learned_knowledge", **BASE) is True


def test_private_learning_never_crosses_users_or_spaces():
    # Agno-style learned knowledge transfers across users; a user
    # profile or user memory must never ride along, even approved.
    for kind in ("user_profile", "user_memory"):
        for scope in ("cross_space", "cross_user"):
            kw = {**BASE, "scope": scope, "owner_approved": True,
                  "deidentified": True}
            assert judged_learning_transfer(
                kind, **kw) == "refuse_private_transfer"
            assert learning_may_transfer(kind, **kw) is False


def test_cross_boundary_knowledge_needs_approval_and_scrubbing():
    kw = {**BASE, "scope": "cross_space"}
    assert judged_learning_transfer(
        "learned_knowledge", **kw) == "refuse_unapproved_transfer"
    kw = {**kw, "owner_approved": True}
    assert judged_learning_transfer(
        "learned_knowledge", **kw) == "refuse_not_deidentified"
    kw = {**kw, "deidentified": True, "provenance": ""}
    assert judged_learning_transfer(
        "learned_knowledge", **kw) == "refuse_no_provenance"
    kw = {**kw, "provenance": "run-9"}
    assert judged_learning_transfer(
        "learned_knowledge", **kw) == "transfer_approved"
    assert learning_may_transfer("learned_knowledge", **kw) is True


def test_garbage_never_transfers():
    for bad in ("insight", "LEARNED_KNOWLEDGE", "", None, 1, True):
        assert judged_learning_transfer(bad, **BASE) is None
        assert learning_may_transfer(bad, **BASE) is False
    for field in ("owner_approved", "deidentified"):
        for bad in ("true", 1, None):
            assert judged_learning_transfer(
                "learned_knowledge", **{**BASE, field: bad}) is None
    assert judged_learning_transfer(
        "learned_knowledge", **{**BASE, "scope": "everywhere"}) is None
    assert judged_learning_transfer(
        "learned_knowledge", **{**BASE, "provenance": None}) is None
