"""RSS/Atom 主动监测摄入测试（能力差距分片B，P1）。

解析唯一权威 feedparser（BSD-2-Clause）；调度挂既有巡检链不造
第二调度；条目单账本 guid/link 哈希去重、Space 隔离；SSRF 复用
net_guard 三层守卫私网默认拒；拉取失败诚实分档不冒充成功。
"""
from __future__ import annotations

import pytest

from src.ai import rss_monitor as rss

RSS_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Example News</title><link>https://example.com/</link>
<description>d</description>
<item><title>First Post</title><link>https://example.com/1</link>
<guid>urn:example:1</guid><description>&lt;p&gt;Hello &lt;b&gt;world&lt;/b&gt;&lt;/p&gt;</description>
<pubDate>Sat, 20 Dec 2026 01:00:00 GMT</pubDate></item>
<item><title>Second Post</title><link>https://example.com/2</link>
<guid>urn:example:2</guid><description>Second body</description>
<pubDate>Sat, 20 Dec 2026 02:00:00 GMT</pubDate></item>
</channel></rss>"""

ATOM_XML = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
<title>Example News</title><link href="https://example.com/"/>
<updated>2026-12-20T02:00:00Z</updated><id>urn:example:feed</id>
<entry><title>First Post</title><link href="https://example.com/1"/>
<id>urn:example:1</id><summary>Hello world</summary>
<updated>2026-12-20T01:00:00Z</updated></entry>
<entry><title>Second Post</title><link href="https://example.com/2"/>
<id>urn:example:2</id><summary>Second body</summary>
<updated>2026-12-20T02:00:00Z</updated></entry>
</feed>"""


def _fetcher(payload, status=200, headers=None):
    def fetch(url, *, etag=None, modified=None, timeout=15.0):
        return rss.FetchResult(status=status, body=payload,
                               headers=headers or {})
    return fetch


def _sub(store, space="sp-a", url="https://example.com/feed.xml", **kw):
    return rss.add_subscription(space_id=space, name="Example",
                                url=url, path=store, **kw)


def test_parse_rss_and_atom_equivalent(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, space="sp-a")
    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(RSS_XML))
    assert out["status"] == "ok" and out["new_entries"] == 2
    entries = rss.list_entries(space_id="sp-a", path=store)
    assert [e["title"] for e in entries] == ["Second Post", "First Post"]
    assert entries[1]["link"] == "https://example.com/1"
    assert entries[1]["summary"] == "Hello world"  # HTML 已剥为纯文本
    assert entries[1]["published_at"] is not None
    # Atom 同内容同 guid -> 同一去重键，换源不重复入账
    b = _sub(store, space="sp-a", url="https://example.com/atom.xml")
    out2 = rss.fetch_subscription(b["id"], path=store,
                                  fetcher=_fetcher(ATOM_XML))
    assert out2["status"] == "ok" and out2["new_entries"] == 0
    assert len(rss.list_entries(space_id="sp-a", path=store)) == 2


def test_dedup_refetch_and_link_fallback(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store)
    rss.fetch_subscription(a["id"], path=store, fetcher=_fetcher(RSS_XML))
    again = rss.fetch_subscription(a["id"], path=store,
                                   fetcher=_fetcher(RSS_XML))
    assert again["new_entries"] == 0 and again["total_entries"] == 2
    # 无 guid 时以 link 哈希去重
    no_guid = RSS_XML.replace(b"<guid>urn:example:1</guid>", b"") \
                     .replace(b"<guid>urn:example:2</guid>", b"")
    store2 = tmp_path / "rss2.json"
    c = _sub(store2)
    rss.fetch_subscription(c["id"], path=store2, fetcher=_fetcher(no_guid))
    out = rss.fetch_subscription(c["id"], path=store2,
                                 fetcher=_fetcher(no_guid))
    assert out["new_entries"] == 0 and out["total_entries"] == 2


def test_space_isolation_negative(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, space="sp-a")
    b = _sub(store, space="sp-b")
    rss.fetch_subscription(a["id"], path=store, fetcher=_fetcher(RSS_XML))
    # 同一 feed 在另一 Space 是独立账本行，不串、不互相去重
    out_b = rss.fetch_subscription(b["id"], path=store,
                                   fetcher=_fetcher(RSS_XML))
    assert out_b["new_entries"] == 2
    assert len(rss.list_entries(space_id="sp-a", path=store)) == 2
    assert len(rss.list_entries(space_id="sp-b", path=store)) == 2
    assert len(rss.list_entries(space_id="sp-c", path=store)) == 0
    assert [s["id"] for s in rss.list_subscriptions(
        space_id="sp-a", path=store)] == [a["id"]]
    # 跨 Space 删订阅/拉取按不存在处理，不泄漏
    with pytest.raises(rss.RssError):
        rss.delete_subscription(b["id"], space_id="sp-a", path=store)
    with pytest.raises(rss.RssError):
        rss.fetch_subscription(b["id"], space_id="sp-a", path=store,
                               fetcher=_fetcher(RSS_XML))
    st = rss.status(space_id="sp-a", path=store)
    assert st["subscriptions"] == 1 and st["entries"] == 2
    assert st["latest_title"] == "Second Post"


def test_ssrf_private_and_bad_urls_rejected(tmp_path):
    store = tmp_path / "rss.json"
    for bad in ("http://127.0.0.1/feed", "http://10.0.0.5/feed",
                "http://192.168.1.1/feed", "http://[::1]/feed",
                "file:///etc/passwd", "ftp://example.com/feed",
                "https://user:pass@example.com/feed", "not-a-url", ""):
        with pytest.raises(rss.RssError):
            _sub(store, url=bad)
    assert rss.list_subscriptions(space_id="sp-a", path=store) == []
    # 拉取时守卫再验（DNS/重定向层）：注入守卫拒绝 -> ssrf_blocked 分档
    a = _sub(store)

    def blocked(url):
        raise rss.RssBlocked("私网目标已拒绝")

    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(RSS_XML), guard=blocked)
    assert out["status"] == "ssrf_blocked" and out["new_entries"] == 0
    sub = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert sub["last_status"] == "ssrf_blocked"


def test_failure_tiers_honest(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store)
    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(b"", status=503))
    assert out["status"] == "http_error" and out["http_status"] == 503

    def boom(url, **kw):
        raise OSError("connection refused")

    out = rss.fetch_subscription(a["id"], path=store, fetcher=boom)
    assert out["status"] == "network_error"

    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(b"<html>not a feed"))
    assert out["status"] == "parse_error" and out["new_entries"] == 0

    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(b"", status=304))
    assert out["status"] == "not_modified" and out["new_entries"] == 0
    sub = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert sub["consecutive_failures"] == 0  # 304 不是失败
    assert sub["last_status"] == "not_modified"


def test_conditional_get_etag_roundtrip(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store)
    seen = {}

    def fetch(url, *, etag=None, modified=None, timeout=15.0):
        seen["etag"] = etag
        return rss.FetchResult(status=200, body=RSS_XML,
                               headers={"ETag": '"v1"',
                                        "Last-Modified": "Sat, 20 Dec 2026 02:00:00 GMT"})

    rss.fetch_subscription(a["id"], path=store, fetcher=fetch)
    rss.fetch_subscription(a["id"], path=store, fetcher=fetch)
    assert seen["etag"] == '"v1"'


def test_poll_due_interval_and_disabled(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, interval_seconds=3600)
    b = _sub(store, url="https://example.com/off.xml", enabled=False)
    sent = []
    out = rss.poll_due(path=store, fetcher=_fetcher(RSS_XML),
                       notifier=lambda *x, **k: sent.append((x, k)),
                       now=1_000_000.0)
    assert out["polled"] == 1 and out["new_entries"] == 2
    assert sent and "Example" in sent[0][0][1]
    # 间隔未到不重复拉；停用源永不拉
    out2 = rss.poll_due(path=store, fetcher=_fetcher(RSS_XML),
                        notifier=lambda *x, **k: sent.append((x, k)),
                        now=1_000_100.0)
    assert out2["polled"] == 0 and len(sent) == 1
    out3 = rss.poll_due(path=store, fetcher=_fetcher(RSS_XML),
                        notifier=lambda *x, **k: sent.append((x, k)),
                        now=1_000_000.0 + 3601)
    assert out3["polled"] == 1 and out3["new_entries"] == 0
    assert len(sent) == 1  # 无新条目不重复提醒


def test_subscription_validation_and_update(tmp_path):
    store = tmp_path / "rss.json"
    with pytest.raises(rss.RssError):
        rss.add_subscription(space_id="", name="x",
                             url="https://example.com/f", path=store)
    with pytest.raises(rss.RssError):
        _sub(store, interval_seconds=10)  # 间隔下限
    a = _sub(store)
    upd = rss.update_subscription(a["id"], space_id="sp-a", path=store,
                                  enabled=False, name="Renamed")
    assert upd["enabled"] is False and upd["name"] == "Renamed"
    rss.delete_subscription(a["id"], space_id="sp-a", path=store)
    assert rss.list_subscriptions(space_id="sp-a", path=store) == []
