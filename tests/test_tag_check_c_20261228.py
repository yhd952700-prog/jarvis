"""tag-check-c: tag residual shapes (injection/entity/namespace/case/garbage)."""
from src.common import clickup_value, knowledge_value, publish_value
from src.common.tag_value import tag_or_none, tags_or_empty


def test_injection_and_entity_tags_refused():
    for bad in ["alice;bob", "alice|bob", "alice<bob", "alice>bob",
                "alice?bob", "alice#bob", "alice,bob", ";bad",
                "alice&sol;bob", "alice&colon;ads", "caf&eacute;",
                "alice&copybob"]:
        assert tag_or_none(bad) is None, bad
    assert tag_or_none("fish & chips") == "fish & chips"
    assert tag_or_none("AT&T") == "AT&T"
    assert tag_or_none("café") == "café"
    assert tag_or_none("中文") == "中文"


def test_namespace_tag_shape():
    assert tag_or_none("bot:alice") == "bot:alice"
    assert tag_or_none("route_grade:light") == "route_grade:light"
    for bad in ["bot:", "bot:../alice", "bot:alice/bob",
                "bot:alice:bob", "agent:", ":alice"]:
        assert tag_or_none(bad) is None, bad


def test_case_shadow_dedupe_and_garbage_prefix():
    assert tags_or_empty(["Coder", "coder", "CODER"]) == ["Coder"]
    assert tags_or_empty(["Coder", "coder"], dedupe=False) == ["Coder"]
    assert tags_or_empty(["Coder", "Coder"], dedupe=False) == \
        ["Coder", "Coder"]
    assert tags_or_empty([";bad"] * 5000 + ["alice"]) == ["alice"]
    assert tags_or_empty(["alice"] * 5000 + ["bob"]) == ["alice", "bob"]
    assert knowledge_value.judged_tags([";bad"] * 5000 + ["alice"]) == \
        ["alice"]
    assert publish_value.pub_tags([";bad"] * 500 + ["alice"]) == ["alice"]


def test_judged_params_and_clickup_names():
    assert tags_or_empty(["abcdefghij"], chars=-3, truncate=True) == []
    assert tags_or_empty(["alice"], chars=0) == []
    assert tags_or_empty(["alice"], chars=True) == []
    names = clickup_value.clickup_tag_names({"tags": [
        {"name": "alice;bob"}, {"name": "Ａｌｉｃｅ"},
        {"name": "Alice"}, {"name": "bob"}]})
    assert names == ["Alice", "bob"]
