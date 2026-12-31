"""Dual-engine 297th batch A: RSS subscription
judgement sole authority is the TS core
(rss.subscription)."""
import json

import pytest

from src.ai import rss_monitor as rss


def _path(tmp_path):
    return tmp_path / "rss.json"


def test_add_validation_and_normalisation(tmp_path):
    path = _path(tmp_path)
    with pytest.raises(rss.RssError):
        rss.add_subscription(
            space_id=" ", name="Feed",
            url="https://example.com/feed.xml", path=path)
    with pytest.raises(rss.RssError):
        rss.add_subscription(
            space_id="s1", name="   ",
            url="https://example.com/feed.xml", path=path)
    # Name gate precedes the URL gate (legacy order).
    with pytest.raises(rss.RssError) as exc:
        rss.add_subscription(
            space_id="s1", name=" ",
            url="http://127.0.0.1/feed", path=path)
    assert "名称" in str(exc.value)
    with pytest.raises(rss.RssBlocked):
        rss.add_subscription(
            space_id="s1", name="Feed",
            url="http://127.0.0.1/feed", path=path)
    with pytest.raises(rss.RssError):
        rss.add_subscription(
            space_id="s1", name="Feed",
            url="https://example.com/feed.xml",
            interval_seconds=299, path=path)
    with pytest.raises(rss.RssError):
        rss.add_subscription(
            space_id="s1", name="Feed",
            url="https://example.com/feed.xml",
            interval_seconds="soon", path=path)
    sub = rss.add_subscription(
        space_id=" s1 ", name="  My   Feed  " + "x" * 90,
        url=" https://example.com/feed.xml ",
        interval_seconds=600.9, enabled=1, path=path)
    assert sub["space_id"] == "s1"
    assert sub["name"].startswith("My Feed ")
    assert len(sub["name"]) == 80
    assert sub["url"] == "https://example.com/feed.xml"
    assert sub["interval_seconds"] == 600
    assert sub["enabled"] is True
    assert sub["last_status"] is None
    assert sub["consecutive_failures"] == 0


def test_list_space_isolation_and_cap(tmp_path):
    path = _path(tmp_path)
    rss.add_subscription(
        space_id="s1", name="A",
        url="https://example.com/a.xml", path=path)
    rss.add_subscription(
        space_id="s2", name="B",
        url="https://example.com/b.xml", path=path)
    assert [s["name"] for s in rss.list_subscriptions(
        space_id="s1", path=path)] == ["A"]
    with pytest.raises(rss.RssError):
        rss.list_subscriptions(space_id="", path=path)
    state = json.loads(path.read_text(encoding="utf-8"))
    state["subscriptions"] = [
        {"id": f"id{i}", "space_id": "s1", "name": "x",
         "url": "https://example.com/x.xml"}
        for i in range(200)]
    path.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(rss.RssError):
        rss.add_subscription(
            space_id="s1", name="One more",
            url="https://example.com/c.xml", path=path)
    # The cap is per Space: another Space still accepts.
    rss.add_subscription(
        space_id="s2", name="Other",
        url="https://example.com/c.xml", path=path)


def test_update_fields_and_url_clears_validators(tmp_path):
    path = _path(tmp_path)
    sub = rss.add_subscription(
        space_id="s1", name="A",
        url="https://example.com/a.xml", path=path)
    state = json.loads(path.read_text(encoding="utf-8"))
    state["subscriptions"][0]["etag"] = '"v1"'
    state["subscriptions"][0]["last_modified"] = "Wed, 01 Jan 2025"
    path.write_text(json.dumps(state), encoding="utf-8")
    updated = rss.update_subscription(
        sub["id"], space_id="s1", name="  Renamed   Feed ",
        interval_seconds=900, enabled=False, path=path)
    assert updated["name"] == "Renamed Feed"
    assert updated["interval_seconds"] == 900
    assert updated["enabled"] is False
    assert updated["etag"] == '"v1"'
    updated = rss.update_subscription(
        sub["id"], space_id="s1",
        url="https://example.com/new.xml", path=path)
    assert updated["url"] == "https://example.com/new.xml"
    assert updated["etag"] is None
    assert updated["last_modified"] is None
    with pytest.raises(rss.RssError):
        rss.update_subscription(
            sub["id"], space_id="s2", name="Nope", path=path)
    with pytest.raises(rss.RssError):
        rss.update_subscription(
            "missing", space_id="s1", name="Nope", path=path)
    with pytest.raises(rss.RssError):
        rss.update_subscription(
            sub["id"], space_id="s1", name="  ", path=path)
    with pytest.raises(rss.RssError):
        rss.update_subscription(
            sub["id"], space_id="s1",
            interval_seconds=604801, path=path)


def test_delete_cascades_only_own_space(tmp_path):
    path = _path(tmp_path)
    sub = rss.add_subscription(
        space_id="s1", name="A",
        url="https://example.com/a.xml", path=path)
    state = json.loads(path.read_text(encoding="utf-8"))
    state["subscriptions"].append(
        {"id": sub["id"], "space_id": "s2", "name": "Twin",
         "url": "https://example.com/twin.xml"})
    state["entries"] = [
        {"subscription_id": sub["id"], "space_id": "s1",
         "key": "k1"},
        {"subscription_id": sub["id"], "space_id": "s2",
         "key": "k2"},
        {"subscription_id": "other", "space_id": "s1",
         "key": "k3"},
    ]
    state["seen_keys"] = [
        {"subscription_id": sub["id"], "space_id": "s1",
         "key": "k1"},
        {"subscription_id": sub["id"], "space_id": "s2",
         "key": "k2"},
    ]
    path.write_text(json.dumps(state), encoding="utf-8")
    result = rss.delete_subscription(
        sub["id"], space_id="s1", path=path)
    assert result == {"id": sub["id"], "deleted": True}
    state = json.loads(path.read_text(encoding="utf-8"))
    assert [s["space_id"] for s in state["subscriptions"]] == ["s2"]
    assert [e["key"] for e in state["entries"]] == ["k2", "k3"]
    assert [r["key"] for r in state["seen_keys"]] == ["k2"]
    with pytest.raises(rss.RssError):
        rss.delete_subscription(sub["id"], space_id="s1", path=path)


def test_contract_space_claim_mismatch_refused():
    from src.dual_engine import rss_subscription_judgement as c

    with pytest.raises(c.RssSubscriptionRefusalError):
        c.judge("rss_subscription", "s1", {
            "phase": "space", "space_empty": False,
            "rss_subscription_space_id": "other"})
