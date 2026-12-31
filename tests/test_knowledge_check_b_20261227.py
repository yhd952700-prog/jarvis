"""knowledge-check-b guards: enterprise knowledge residual shapes."""
import json

import pytest

from src.ai.knowledge.memory import _normalize_scope
from src.ai.knowledge.service import (
    KnowledgeError, Viewer, _can_manage_category, _can_see_category,
    _clean_identifier, _clean_title, _normalize_doc_key,
    _normalize_visibility,
)
from src.ai.knowledge.store import dumps_tags, loads_tags

S = {"api_key": "SECRET"}


def test_viewer_container_principal_space_and_bare_subtree_fail_closed():
    v = Viewer(principal=S, subtree="alice", is_root="false", space_id=S)
    assert "SECRET" not in repr(v)
    assert v.principal == "" and v.is_root is False
    assert v.owners == ()
    assert not v.can_see("alice", "team")
    assert not v.covers_space(str(S))
    assert "SECRET" not in v.write_space_id


def test_viewer_legit_unchanged():
    v = Viewer(principal="boss", subtree=("boss", "alice"), is_root=True,
               space_id="sp1")
    assert v.can_see("alice", "team", "sp1")
    assert not v.can_see("alice", "team", "sp2")
    assert v.write_space_id == "sp1"


def test_clean_helpers_reject_containers_without_riding():
    for fn in (lambda: _clean_title(S, "fb"),
               lambda: _clean_identifier(S, "f", 200),
               lambda: _normalize_doc_key(S, "fb"),
               lambda: _normalize_visibility(S, "team"),
               lambda: _normalize_scope(S)):
        with pytest.raises(KnowledgeError) as exc:
            fn()
        assert "SECRET" not in str(exc.value)
    assert _clean_title(" hi ", "fb") == "hi"
    assert _clean_title("", "fb") == "fb"
    assert _clean_identifier(None, "f", 200) == ""


def test_tags_judged_no_repr_riding():
    assert json.loads(dumps_tags([S, "ok", 7, " x "])) == ["ok", "x"]
    assert loads_tags('[1, {"x": "SECRET"}, "ok"]') == ["ok"]
    assert loads_tags([S, "ok"]) == ["ok"]
    assert loads_tags('"abc"') == []


def test_category_flags_and_creator_judged():
    viewer = Viewer(principal="boss", subtree=("boss",), is_root=True)
    cat = {"system": "false", "created_by": S, "visibility": "team",
           "space_id": ""}
    assert not _can_manage_category(viewer, cat)
    assert not _can_see_category(viewer, cat)
    legit = {"system": True, "created_by": "root", "visibility": "team",
             "space_id": ""}
    assert _can_manage_category(viewer, legit)
    assert _can_see_category(viewer, legit)


def test_confidence_and_claim_shapes_judged():
    from src.ai.knowledge.memory import claim_global_legacy
    from src.common.knowledge_value import judged_confidence
    for bad in (True, float("nan"), float("inf"), "0.5", S):
        with pytest.raises(ValueError):
            judged_confidence(bad)
    assert judged_confidence(2) == 1.0
    viewer = Viewer(principal="boss", subtree=("boss",))
    with pytest.raises(KnowledgeError):
        claim_global_legacy(viewer, "mem1", S)
