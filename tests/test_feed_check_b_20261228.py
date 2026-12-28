"""feed-check-b guards: residual shadow/secret/second-identity shapes."""
from __future__ import annotations

import json

import pytest

from src.ai import rss_monitor as rss
from src.common.feed_value import feed_space_or_none, feed_verdict_or_none
from src.common.rss_value import rss_ledger_or_none, rss_link_or_empty
from src.data_ops import market_intel as digest
from src.dual_engine import market_intel_judgement as mi

SECRET = "sk-" + "a" * 24


def _fake(envelope, params):
    phase = params["phase"]
    if phase == "space":
        return {"action": "refuse_space" if params["space_blank"]
                else "space_ok"}
    if phase == "entries_gate":
        ok = params["entries_is_list"] and params["entries_len"] <= 2000
        return {"action": "entries_ok" if ok else "refuse_entries"}
    if phase == "topics_gate":
        ok = params["topics_is_dict"] and params["topics_len"] <= 50
        return {"action": "topics_ok" if ok else "refuse_topics"}
    if phase == "limit_gate":
        ok = params["limit_is_int"] and not params["limit_below_one"]
        return {"action": "limit_ok" if ok else "refuse_limit"}
    if phase == "digest":
        items, seen, dup, foreign = [], set(), 0, 0
        for row in params["rows"]:
            if not row["is_dict"]:
                return {"action": "refuse_entry"}
            if row["owner_nonempty"] and not row["owner_eq_space"]:
                foreign += 1
                continue
            if not row["title_nonempty"]:
                continue
            if row["title_id"] in seen:
                dup += 1
                continue
            seen.add(row["title_id"])
            matched = [i for i, hit in enumerate(row["topic_matches"])
                       if hit]
            items.append({"entry_index": row["entry_index"],
                          "topics": matched, "has_tag": bool(matched),
                          "has_source": row["source_nonempty"],
                          "has_summary": row["summary_nonempty"]})
        return {"action": "digest", "duplicates_dropped": dup,
                "foreign_dropped": foreign, "summary_limit": 500,
                "items": items}
    if phase == "slice":
        limit = int(params["limit_text"])
        count = params["item_count"]
        kept = max(count + limit, 0) if limit < 0 else min(limit, count)
        return {"action": "slice", "kept": kept}
    return {"action": "finish", "total_in": params["total_in"]}


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(
        mi, "judge",
        lambda method, envelope, params: _fake(envelope, params))


def test_link_credentials_secret_shadow_host():
    for bad in (
            "https://user:pass123@example.com/feed",
            f"https://example.com/feed#{SECRET}",
            f"https://example.com/s.k-{'a' * 24}",
            f"https://example.com/feed?api_key={SECRET}",
            "https://exa_mple.com/feed",
            "https://0x7f000001/feed",
            "https://2130706433/feed",
            "https://0177.0.0.1/feed",
            "https://%65xample.com/feed",
            "https://-bad-.example.com/feed",
            "https://example.com/%2e%2e/admin"):
        assert rss_link_or_empty(bad) == "", bad
    assert rss_link_or_empty("https://EXAMPLE.com./feed") == \
        "https://example.com/feed"
    assert rss_link_or_empty("https://example.com:443/feed") == \
        "https://example.com/feed"
    assert rss_link_or_empty("https://example.com/café?x=1") != ""
    assert rss_link_or_empty("https://127.0.0.1/feed") != ""


def test_space_second_identities():
    for bad in ("agent:alice", "alice:ads", "alice::$DATA", "%61lice",
                "CON", "con.txt", "alice/bob", "../alice", "role:admin",
                "__unassigned__"):
        assert feed_space_or_none(bad) is None, bad
    assert feed_space_or_none("ａｌｉｃｅ") == "alice"
    assert feed_space_or_none("human:alice") == "alice"
    assert feed_space_or_none("global_legacy") == "global_legacy"
    assert feed_space_or_none("café") == "café"
    ledger = json.dumps({"subscriptions": [{
        "id": "s1", "space_id": "agent:alice", "name": "n",
        "url": "https://example.com/feed"}], "entries": [],
        "seen_keys": []})
    state = rss_ledger_or_none(ledger)
    assert state["subscriptions"][0]["space_id"] is None


def test_digest_markdown_injection(fake):
    out = digest.build_digest(space_id="s", entries=[{
        "title": "[click](javascript:alert(1)) ![x](https://t.test/p.gif)",
        "source": "a|b `code`", "summary": "# forged **bold**"}],
        topics={"[tag](https://evil.test)": ["click"]})
    md = out["digest_markdown"]
    assert "[click](" not in md
    assert "![" not in md
    assert "[tag](" not in md
    assert "\\[click\\]" in md


def test_topic_shadow_keyword_and_duplicate_topic(fake):
    out = digest.build_digest(
        space_id="s", entries=[{"title": "GPU news"}],
        topics={"GPU": ["ｇｐｕ"], "gpu": ["gpu"],
                "chips": ["g\u200bpu"]})
    assert out["items"][0]["topics"] == ["GPU", "chips"]


def test_verdict_duplicate_entry_and_limit_text():
    row = {"is_dict": True, "entry_index": 0, "owner_nonempty": False,
           "owner_eq_space": None, "title_nonempty": True,
           "title_id": 0, "topic_matches": [], "source_nonempty": True,
           "summary_nonempty": True}
    row2 = dict(row, title_id=1)
    item = {"entry_index": 0, "topics": [], "has_tag": False,
            "has_source": True, "has_summary": True}
    verdict = {"action": "digest", "duplicates_dropped": 0,
               "foreign_dropped": 0, "summary_limit": 500,
               "items": [item, dict(item)]}
    assert feed_verdict_or_none(
        verdict, {"phase": "digest", "rows": [row, row2]}) is None
    bad_title = dict(row, title_id=-1)
    verdict1 = dict(verdict, items=[item])
    assert feed_verdict_or_none(
        verdict1, {"phase": "digest", "rows": [bad_title]}) is None
    for text in ("007", "-0", "３", "+3"):
        assert feed_verdict_or_none(
            {"action": "slice", "kept": 3},
            {"phase": "slice", "limit_text": text,
             "item_count": 3}) is None, text


def test_feed_url_canonical_and_future_published():
    assert rss.validate_feed_url("https://EXAMPLE.com./feed#frag") == \
        "https://example.com/feed"
    assert rss.validate_feed_url("https://example.com:443/feed") == \
        "https://example.com/feed"
    for bad in ("https://exa_mple.com/feed",
                "https://0x7f000001/feed",
                "https://%65xample.com/feed"):
        with pytest.raises(rss.RssError):
            rss.validate_feed_url(bad)

    class Entry:
        published_parsed = (2099, 1, 1, 0, 0, 0, 0, 1, 0)
        updated_parsed = None

    assert rss._published_at(Entry()) is None
