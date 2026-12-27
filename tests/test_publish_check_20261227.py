"""publish-check 20261227: Medium publish read/write shapes fail-closed.

Fake _api_call only; nothing is really published.
"""
import math

import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.medium_adapter import (
    MediumAdapter, MediumPost, MediumPublishStatus,
)


def _adapter():
    cfg = IntegrationConfig(
        name="m", base_url="https://api.medium.com/v1",
        auth_type=AuthType.BEARER_TOKEN, access_token="x")
    return MediumAdapter(cfg)


class _EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("secret-get")


def test_connect_garbage_identity_not_fake_success():
    a = _adapter()
    a._api_call = lambda *x, **k: {"data": {
        "id": {"api_key": "S"}, "username": ["u"], "name": "n"}}
    with pytest.raises(Exception):
        a.connect()
    assert not a.is_connected()
    a._api_call = lambda *x, **k: ["junk"]
    with pytest.raises(Exception):
        a.connect()
    a._api_call = lambda *x, **k: {"data": {
        "id": "u1", "username": "bob", "name": "Bob",
        "url": "javascript:alert(1)", "api_key": "S"}}
    assert a.connect() is True
    assert a.get_user().url == ""
    assert "S" not in repr(a.get_user().extra)


def test_parse_post_garbage_never_crashes_or_rides():
    a = _adapter()
    for data in ("junk", None, _EvilDict(title="x"),
                 {"publishStatus": "bogus", "wordCount": "abc",
                  "contentFormat": 123, "license": None,
                  "readingTime": "nan", "publishedAt": "x"}):
        p = a._parse_post_response(data)
        assert p.word_count == 0 and p.reading_time == 0.0
        assert p.published_at is None
        assert p.publish_status is MediumPublishStatus.DRAFT
    p = a._parse_post_response({
        "title": {"x": "S"}, "content": ["S"], "tags": "abc",
        "url": "javascript:alert(1)", "id": {"s": 1},
        "authorId": ["a"], "api_key": "S",
        "wordCount": -5, "readingTime": float("inf")})
    assert p.title == "" and p.content == "" and p.tags == []
    assert p.url == "" and p.id == "" and p.author_id == ""
    assert "S" not in repr(p.extra)
    p = a._parse_post_response({
        "title": "Hi", "tags": ["ok", {"s": 1}, "ok", "x" * 200],
        "publishStatus": "public", "wordCount": 42,
        "readingTime": 3.5, "publishedAt": 1700000000000})
    assert p.title == "Hi" and p.tags == ["ok"]
    assert p.word_count == 42 and math.isfinite(p.reading_time)
    assert p.published_at == 1700000000000


def test_publications_and_contributors_bad_rows_skipped():
    a = _adapter()
    a._api_call = lambda *x, **k: {"data": [
        {"id": "p1", "name": "Pub", "api_key": "S"},
        "junk", {"id": {"s": 1}, "name": ["n"]}]}
    pubs = a.list_user_publications("u1")
    assert [p.id for p in pubs] == ["p1"]
    assert "S" not in repr(pubs[0].extra)
    a._api_call = lambda *x, **k: {"data": "junk"}
    assert a.list_user_publications("u1") == []
    a._api_call = lambda *x, **k: {"data": [
        {"id": "c1", "name": "Ann", "token": "S"}, "junk"]}
    rows = a.list_publication_contributors("p1")
    assert rows == [{"id": "c1", "name": "Ann"}]
    a._api_call = lambda *x, **k: {"data": "junk"}
    with pytest.raises(Exception):
        a.get_user_by_username("bob")


def test_build_payload_garbage_rejected_before_send():
    a = _adapter()
    for post in (
            MediumPost(title={"s": 1}, content="x"),
            MediumPost(title="T", content=["x"]),
            MediumPost(title="T", content="x", tags="abc"),
            MediumPost(title="T", content="x",
                       notify_followers="false"),
            MediumPost(title="T", content="x",
                       canonical_url="javascript:alert(1)"),
            MediumPost(title="", content="x")):
        with pytest.raises(ValueError):
            a._build_post_payload(post)
    payload = a._build_post_payload(MediumPost(
        title="T", content="# hi", tags=["a", "a"]))
    assert payload["title"] == "T" and payload["tags"] == ["a"]
    assert payload["notifyFollowers"] is True
