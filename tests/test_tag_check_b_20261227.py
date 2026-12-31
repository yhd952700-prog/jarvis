"""tag-check-b: one tag judgement across tag-list surfaces."""
from src.common import (agent_value, cache_value, event_value,
                        import_value, knowledge_value, publish_value,
                        renewal_value, search_value, verification_value,
                        zendesk_value)


class Evil(str):
    def strip(self, *a):
        raise RuntimeError("hook")


BAD = ["аdmin", "a\u202eb", "!!!", "sk-|token123456789", Evil("ok")]
GOOD = ["café", "中文", "★"]


def _lists():
    return [
        lambda v: sorted(agent_value.tags_or_empty(v)),
        lambda v: sorted(event_value.tags_or_empty(v)),
        publish_value.pub_tags,
        search_value.search_tags_clean,
        knowledge_value.judged_tags,
        import_value.judged_tags,
        verification_value.judged_tags,
        renewal_value.clean_renewal_tags,
    ]


def test_shadow_and_invisible_tags_refused_everywhere():
    for fn in _lists():
        for bad in BAD:
            assert fn([bad]) == [], (fn, bad)
        assert fn(["Ａｌｉｃｅ", "Alice"]) == ["Alice"]
        assert fn(["a\u00a0b"]) == ["a b"]
        assert sorted(fn(GOOD)) == sorted(GOOD)


def test_cache_and_zendesk_tag_lists():
    assert cache_value.cache_tags_or_none(["Ａｌｉｃｅ", "Alice"]) == ["Alice"]
    for bad in BAD:
        assert cache_value.cache_tags_or_none([bad]) is None
    assert zendesk_value.zendesk_tags_or_none(["Ａｌｉｃｅ"]) == ["Alice"]
    for bad in BAD:
        try:
            out = zendesk_value.zendesk_tags_or_none([bad])
        except ValueError:
            out = None
        assert out is None, bad


def test_tag_scan_bounded():
    many = ["t%d" % i for i in range(10000)]
    for fn in _lists():
        assert len(fn(many)) <= 100
    assert event_value.tags_or_empty(set(many)) is not None
