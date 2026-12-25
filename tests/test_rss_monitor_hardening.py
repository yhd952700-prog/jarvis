"""RSS 后端完整性硬化测试（2026-12-24 closeout 探查）。

覆盖 fail-open 面：SSRF 回环推理端口豁免、账本损坏吞空、去重键
碰撞、条件 GET 校验器陈旧、超大 body 静默截断、XML 实体、条目
上限淘汰顺序与重拉 churn、巡检单源故障拖垮整轮、Space 负测。
只测后端核心，不碰界面。
"""
from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request

import pytest

from src.ai import rss_monitor as rss

RSS_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Example News</title><link>https://example.com/</link>
<item><title>First Post</title><link>https://example.com/1</link>
<guid>urn:example:1</guid></item>
<item><title>Second Post</title><link>https://example.com/2</link>
<guid>urn:example:2</guid></item>
</channel></rss>"""


def _fetcher(payload=RSS_XML, status=200, headers=None):
    def fetch(url, *, etag=None, modified=None, timeout=15.0):
        return rss.FetchResult(status=status, body=payload,
                               headers=headers or {})
    return fetch


def _sub(store, space="sp-a", url="https://example.com/feed.xml", **kw):
    return rss.add_subscription(space_id=space, name="Example",
                                url=url, path=store, **kw)


def _ledger(store):
    return json.loads(store.read_text(encoding="utf-8"))


def _feed(items):
    body = b"".join(
        b"<item><title>%s</title><link>%s</link><guid>%s</guid></item>"
        % (t.encode(), link.encode(), guid.encode())
        for t, link, guid in items)
    return (b'<?xml version="1.0"?><rss version="2.0"><channel>'
            b"<title>T</title>" + body + b"</channel></rss>")


# ---------------------------------------------------------------- SSRF

def test_validate_rejects_loopback_inference_and_numeric_forms(tmp_path):
    store = tmp_path / "rss.json"
    for bad in ("http://localhost:8080/feed",
                "http://localhost:11434/api/tags",
                "http://sub.localhost:8080/feed",
                "http://127.0.0.1:8080/feed",
                "http://[::1]:11434/feed",
                "http://2130706433/feed",
                "http://0x7f000001/feed",
                "http://0177.0.0.1/feed",
                "https://example.com:99999/feed",
                "https://example.com:abc/feed",
                "https://example.com/" + "a" * 3000,
                "https://example.com/feed\nhttps://evil.example/"):
        with pytest.raises(rss.RssError):
            _sub(store, url=bad)
    assert rss.list_subscriptions(space_id="sp-a", path=store) == []


def test_guard_rejects_loopback_hop_regardless_of_port():
    # 重定向逐跳走同一 _guard：回环推理端口豁免不得适用于 RSS
    for url in ("http://127.0.0.1:8080/admin",
                "http://localhost:11434/api/tags",
                "http://[::ffff:127.0.0.1]:8080/feed"):
        with pytest.raises(rss.RssBlocked):
            rss._guard(url)


def test_redirect_strips_conditional_headers_cross_host(monkeypatch):
    seen = []
    monkeypatch.setattr(rss, "_guard", lambda url: seen.append(url))
    handler = rss._CheckedRedirectHandler()
    req = urllib.request.Request(
        "https://example.com/feed",
        headers={"If-None-Match": '"v1"', "If-Modified-Since": "D1",
                 "User-Agent": "x"})
    same = handler.redirect_request(
        req, None, 302, "Found", {}, "https://example.com/other")
    assert same.get_header("If-none-match") == '"v1"'
    cross = handler.redirect_request(
        req, None, 302, "Found", {}, "https://other.example.net/feed")
    assert cross.get_header("If-none-match") is None
    assert cross.get_header("If-modified-since") is None
    assert seen == ["https://example.com/other",
                    "https://other.example.net/feed"]


def test_dns_failure_is_network_error_not_ssrf(tmp_path, monkeypatch):
    import src.ai.net_guard as net_guard

    def dns_down(url, **kw):
        raise net_guard.RuntimeTargetRejected("无法解析", kind="dns_failed")

    monkeypatch.setattr(net_guard, "assert_safe_runtime_target", dns_down)
    store = tmp_path / "rss.json"
    sub = _sub(store)
    out = rss.fetch_subscription(sub["id"], path=store)  # 默认 fetcher 走守卫
    assert out["status"] == "network_error"


# ---------------------------------------------------------------- 账本

def test_corrupt_ledger_fail_closed_and_preserved(tmp_path):
    store = tmp_path / "rss.json"
    for payload in ("{not json!!", "[]", "",
                    '{"subscriptions": {"a": 1}, "entries": []}',
                    '{"subscriptions": [42], "entries": []}',
                    '{"subscriptions": [], "entries": ["oops"]}'):
        store.write_text(payload, encoding="utf-8")
        with pytest.raises(rss.RssError):
            rss.list_subscriptions(space_id="sp-a", path=store)
        with pytest.raises(rss.RssError):
            _sub(store)
        # 损坏账本绝不被空账本覆盖（原文件保留待人工恢复）
        assert store.read_text(encoding="utf-8") == payload
    store.write_bytes(b"\xff\xfe{bad utf8")
    with pytest.raises(rss.RssError):
        rss.list_subscriptions(space_id="sp-a", path=store)
    assert store.read_bytes() == b"\xff\xfe{bad utf8"
    store.unlink()
    assert rss.list_subscriptions(space_id="sp-a", path=store) == []


def test_poll_isolates_bad_subscription(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, url="https://example.com/a")
    _sub(store, url="https://example.com/b")

    def deleting(url, **kw):
        if url.endswith("/a"):
            rss.delete_subscription(a["id"], space_id="sp-a", path=store)
        return rss.FetchResult(status=200, body=RSS_XML, headers={})

    out = rss.poll_due(path=store, fetcher=deleting,
                       notifier=lambda *x, **k: None, now=2_000_000.0)
    assert out["polled"] == 2 and out["errors"] == 1
    assert out["new_entries"] == 2  # b 源照常拉取入账


def test_poll_corrupt_interval_skipped_not_fatal(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, url="https://example.com/a")
    _sub(store, url="https://example.com/b")
    state = _ledger(store)
    state["subscriptions"][0]["interval_seconds"] = "soon"
    state["subscriptions"][0]["last_fetch_at"] = 1.0
    store.write_text(json.dumps(state), encoding="utf-8")
    out = rss.poll_due(path=store, fetcher=_fetcher(),
                       notifier=lambda *x, **k: None, now=2_000_000.0)
    assert out["errors"] == 1 and out["new_entries"] == 2
    assert a["id"] in [r["subscription_id"] for r in out["results"]]


def test_poll_backoff_and_round_cap(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, interval_seconds=3600)
    out = rss.fetch_subscription(a["id"], path=store,
                                 fetcher=_fetcher(b"", status=503),
                                 now=1_000_000.0)
    assert out["status"] == "http_error"
    # 连续失败 1 次：间隔未退避到期前不重拉（3600*2）
    early = rss.poll_due(path=store, fetcher=_fetcher(),
                         notifier=lambda *x, **k: None,
                         now=1_000_000.0 + 3601)
    assert early["polled"] == 0
    late = rss.poll_due(path=store, fetcher=_fetcher(),
                        notifier=lambda *x, **k: None,
                        now=1_000_000.0 + 7201)
    assert late["polled"] == 1

    store2 = tmp_path / "rss2.json"
    for i in range(55):
        _sub(store2, url=f"https://example.com/{i}.xml")
    out = rss.poll_due(path=store2, fetcher=_fetcher(),
                       notifier=lambda *x, **k: None, now=2_000_000.0)
    assert out["polled"] == 50 and out["deferred"] == 5


def test_subscription_cap_per_space(tmp_path, monkeypatch):
    monkeypatch.setattr(rss, "_MAX_SUBSCRIPTIONS_PER_SPACE", 2)
    store = tmp_path / "rss.json"
    _sub(store, url="https://example.com/1")
    _sub(store, url="https://example.com/2")
    with pytest.raises(rss.RssError):
        _sub(store, url="https://example.com/3")
    _sub(store, space="sp-b", url="https://example.com/3")  # 他 Space 不受限


# ---------------------------------------------------------------- 去重

def test_dedup_cross_feed_generic_guid_not_collision(tmp_path):
    store = tmp_path / "rss.json"
    a = _sub(store, url="https://a.example/feed")
    b = _sub(store, url="https://b.example/feed")
    feed_a = _feed([("A One", "https://a.example/1", "1")])
    feed_b = _feed([("B One", "https://b.example/1", "1")])
    assert rss.fetch_subscription(
        a["id"], path=store, fetcher=_fetcher(feed_a))["new_entries"] == 1
    # 不同源同为通用 guid "1"、链接不同：不得互相吞条目
    assert rss.fetch_subscription(
        b["id"], path=store, fetcher=_fetcher(feed_b))["new_entries"] == 1
    # 同链接不同 guid（同文转载）：仍跨源去重
    feed_c = _feed([("A One mirror", "https://a.example/1", "other")])
    assert rss.fetch_subscription(
        b["id"], path=store, fetcher=_fetcher(feed_c))["new_entries"] == 0


def test_dedup_legacy_key_recognised_after_upgrade(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    legacy = hashlib.sha256(
        "sp-a\nurn:example:1".encode("utf-8")).hexdigest()
    state = _ledger(store)
    state["entries"] = [{
        "id": legacy[:16], "key": legacy, "space_id": "sp-a",
        "subscription_id": sub["id"], "source_name": "Example",
        "title": "First Post", "link": "https://example.com/1",
        "summary": "", "published_at": None, "fetched_at": 1.0}]
    store.write_text(json.dumps(state), encoding="utf-8")
    out = rss.fetch_subscription(sub["id"], path=store,
                                 fetcher=_fetcher())
    assert out["new_entries"] == 1  # 只有 Second Post 是新的
    assert out["total_entries"] == 2


def test_entry_cap_keeps_newest_and_tombstone_no_churn(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    feeds = []
    for batch in range(5):
        items = [(f"t{batch}-{i}", f"https://example.com/{batch}/{i}",
                  f"g{batch}-{i}") for i in range(500)]
        feeds.append(_feed(items))
        out = rss.fetch_subscription(
            sub["id"], path=store, fetcher=_fetcher(feeds[-1]),
            now=1_000_000.0 + batch * 3600)
        assert out["new_entries"] == 500
    state = _ledger(store)
    assert len(state["entries"]) == 2000
    titles = {e["title"] for e in state["entries"]}
    assert "t4-0" in titles and "t0-0" not in titles  # 留最新批次
    # 被淘汰条目重拉不得当新条目重复提醒（墓碑键）
    out = rss.fetch_subscription(sub["id"], path=store,
                                 fetcher=_fetcher(feeds[0]),
                                 now=1_000_000.0 + 5 * 3600)
    assert out["new_entries"] == 0


# ------------------------------------------------------------ 条件 GET

def test_conditional_validators_replaced_not_stale(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    rss.fetch_subscription(
        sub["id"], path=store,
        fetcher=_fetcher(headers={"ETag": '"v1"',
                                  "Last-Modified": "D1"}))
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["etag"] == '"v1"' and row["last_modified"] == "D1"
    # 200 且服务端不再发校验器：旧校验器必须清除，防永久 304 漏更新
    rss.fetch_subscription(sub["id"], path=store, fetcher=_fetcher())
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["etag"] is None and row["last_modified"] is None
    # 304 带新校验器：必须更新
    rss.fetch_subscription(
        sub["id"], path=store,
        fetcher=_fetcher(b"", status=304, headers={"ETag": '"v2"'}))
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["etag"] == '"v2"' and row["last_status"] == "not_modified"


def test_oversize_body_rejected_not_truncated(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    big = RSS_XML.replace(b"</channel>",
                          b"<!--" + b"x" * (6 * 1024 * 1024)
                          + b"--></channel>")
    out = rss.fetch_subscription(
        sub["id"], path=store,
        fetcher=_fetcher(big, headers={"ETag": '"big"'}))
    assert out["status"] == "parse_error" and out["new_entries"] == 0
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["etag"] is None  # 截断内容不得落校验器，尾部条目不永久丢失
    assert _ledger(store)["entries"] == []


def test_default_fetcher_304_headers_and_truncation(monkeypatch):
    monkeypatch.setattr(rss, "_guard", lambda url: None)

    class Resp:
        status = 200
        headers = {"ETag": '"x"'}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=-1):
            return b"x" * (6 * 1024 * 1024)

    class Opener:
        def open(self, req, timeout=None):
            return Resp()

    monkeypatch.setattr(urllib.request, "build_opener",
                        lambda *a, **k: Opener())
    result = rss._default_fetcher("https://example.com/feed")
    assert result.truncated is True
    assert len(result.body) <= rss._MAX_BODY_BYTES

    class Opener304:
        def open(self, req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url, 304, "Not Modified",
                {"ETag": '"c2"'}, None)

    monkeypatch.setattr(urllib.request, "build_opener",
                        lambda *a, **k: Opener304())
    result = rss._default_fetcher("https://example.com/feed")
    assert result.status == 304 and result.headers.get("ETag") == '"c2"'


# ---------------------------------------------------------------- 解析

def test_parse_caps_links_and_entities():
    many = _feed([(f"t{i}", f"https://example.com/{i}", f"g{i}")
                  for i in range(600)])
    assert len(rss.parse_feed(many)) == 500
    huge = _feed([(f"t{i}", f"https://example.com/{i}", f"g{i}")
                  for i in range(6000)])
    with pytest.raises(rss.RssError):
        rss.parse_feed(huge)
    rel = _feed([("A", "/post/1", "g1"), ("B", "javascript:alert(1)", "g2"),
                 ("C", "https://example.com/" + "a" * 5000, "g3")])
    rows = rss.parse_feed(rel, base_url="https://example.com/feed.xml")
    assert rows[0]["link"] == "https://example.com/post/1"
    assert rows[1]["link"] == ""
    assert len(rows[2]["link"]) <= 2048


def test_parse_entity_bomb_rejected_simple_entity_ok():
    laughs = (b'<?xml version="1.0"?><!DOCTYPE rss ['
              b'<!ENTITY a "0123456789">'
              b'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
              b'<rss version="2.0"><channel><title>T</title>'
              b'<item><title>&b;</title>'
              b'<link>https://example.com/1</link></item>'
              b'</channel></rss>')
    with pytest.raises(rss.RssError):
        rss.parse_feed(laughs)
    xxe = laughs.replace(b'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">',
                         b'<!ENTITY b SYSTEM "file:///etc/passwd">')
    with pytest.raises(rss.RssError):
        rss.parse_feed(xxe)
    nbsp = (b'<?xml version="1.0"?>'
            b'<!DOCTYPE rss [<!ENTITY nbsp "&#160;">]>'
            b'<rss version="2.0"><channel><title>T</title>'
            b'<item><title>a&nbsp;b</title>'
            b'<link>https://example.com/1</link></item>'
            b'</channel></rss>')
    assert rss.parse_feed(nbsp)[0]["title"] == "a b"


def test_valid_empty_feed_is_ok_not_parse_error(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    empty = (b'<?xml version="1.0"?><rss version="2.0"><channel>'
             b'<title>T</title><link>https://example.com/</link>'
             b'</channel></rss>')
    out = rss.fetch_subscription(
        sub["id"], path=store,
        fetcher=_fetcher(empty, headers={"ETag": '"e1"'}))
    assert out["status"] == "ok" and out["new_entries"] == 0
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["etag"] == '"e1"' and row["consecutive_failures"] == 0
    out = rss.fetch_subscription(
        sub["id"], path=store,
        fetcher=_fetcher(b"<html><body>not a feed</body></html>"))
    assert out["status"] == "parse_error"


# ------------------------------------------------------- Space / 竞态

def test_delete_preserves_other_space_entries(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store)
    state = _ledger(store)
    state["entries"] = [{
        "id": "e1", "key": "k", "space_id": "sp-b",
        "subscription_id": sub["id"], "title": "B", "fetched_at": 1.0}]
    store.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(rss.RssError):
        rss.update_subscription(sub["id"], space_id="sp-b", path=store,
                                enabled=False)
    rss.delete_subscription(sub["id"], space_id="sp-a", path=store)
    assert len(_ledger(store)["entries"]) == 1  # 他 Space 条目不被连带删


def test_url_changed_during_fetch_discards_result(tmp_path):
    store = tmp_path / "rss.json"
    sub = _sub(store, url="https://example.com/old.xml")

    def racing(url, **kw):
        rss.update_subscription(sub["id"], space_id="sp-a", path=store,
                                url="https://example.com/new.xml")
        return rss.FetchResult(status=200, body=RSS_XML,
                               headers={"ETag": '"old-etag"'})

    out = rss.fetch_subscription(sub["id"], path=store, fetcher=racing)
    assert out["new_entries"] == 0
    row = rss.list_subscriptions(space_id="sp-a", path=store)[0]
    assert row["url"].endswith("/new.xml") and row["etag"] is None
    assert _ledger(store)["entries"] == []


def test_name_whitespace_collapsed(tmp_path):
    store = tmp_path / "rss.json"
    sub = rss.add_subscription(space_id="sp-a", name="a\n b\t c",
                               url="https://example.com/f", path=store)
    assert sub["name"] == "a b c"
