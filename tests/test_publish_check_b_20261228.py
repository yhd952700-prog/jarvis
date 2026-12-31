"""publish-check-b 20261228: publish residual new shapes fail-closed.

Fake transport only; nothing is really published/uploaded.
"""
import pytest

from src.common.publish_value import (
    pub_extra, pub_image_bytes, pub_tags, pub_tags_or_raise, pub_url,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.medium_adapter import MediumAdapter, MediumPost

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


def _adapter():
    cfg = IntegrationConfig(
        name="m", base_url="https://api.medium.com/v1",
        auth_type=AuthType.BEARER_TOKEN, access_token="tok123456")
    return MediumAdapter(cfg)


def _raw(name):
    fn = MediumAdapter.__dict__[name]
    return getattr(fn, "__wrapped__", fn)


def test_numeric_and_encoded_hosts_never_ride_url():
    for url in ("https://2130706433/post",
                "https://0x7f000001/post",
                "https://0177.0.0.1/post",
                "https://127.1/post",
                "https://%65vil.example/post",
                "https://example.com./post"):
        assert pub_url(url) == "", url
    assert pub_url("https://example.com/post")
    assert pub_url("https://8.8.8.8/post")


def test_identity_mismatch_never_rides():
    a = _adapter()
    a._api_call = lambda p, **k: {"data": {
        "id": "bob-id", "username": "bob", "name": "Bob"}}
    with pytest.raises(Exception):
        a.get_user_by_username("alice")
    a._api_call = lambda p, **k: {"data": {
        "id": "alice-id", "username": "Alice", "name": "Alice"}}
    assert a.get_user_by_username("alice").username == "Alice"
    a._api_call = lambda p, **k: {"data": {"id": "OTHER",
                                           "name": "OtherPub"}}
    with pytest.raises(Exception):
        a.get_publication("pub1")
    a._api_call = lambda p, **k: {"data": {"id": "pub1",
                                           "name": "RealPub"}}
    assert a.get_publication("pub1").name == "RealPub"


def test_cache_alias_never_poisons():
    a = _adapter()
    a._api_call = lambda p, **k: {"data": {"id": "p1", "title": "real",
                                           "tags": ["x"]}}
    post = a.get_post("p1")
    post.title = "POISONED"
    post.tags.append("evil")
    post.extra["title"] = "POISONED"
    again = a.get_post("p1")
    assert again.title == "real"
    assert again.tags == ["x"]
    assert again.extra.get("title") == "real"
    a._api_call = lambda p, **k: {"data": [
        {"id": "pub1", "name": "RealPub"}]}
    pubs = a.list_user_publications("u1")
    pubs[0].name = "POISONED"
    assert a._publications == [] or \
        a._publications[0].name == "RealPub"


def test_errors_envelope_never_reads_empty_success():
    a = _adapter()
    a._api_call = lambda p, **k: {"errors": [{"message": "boom"}]}
    with pytest.raises(Exception):
        a.list_user_publications("u1")
    with pytest.raises(Exception):
        a.list_publication_contributors("pub1")
    a._api_call = lambda p, **k: {"data": []}
    assert a.list_user_publications("u1") == []
    assert a.list_publication_contributors("pub1") == []


def test_image_magic_must_match_declared_type():
    assert pub_image_bytes(PNG, "image/png") == PNG
    assert pub_image_bytes(JPEG, "image/jpeg") == JPEG
    for data, ctype in ((b"<script>alert(1)</script>", "image/png"),
                        (PNG, "image/jpeg"),
                        (JPEG, "image/png"),
                        (b"GIF89a" + b"\x00" * 16, "image/png"),
                        (b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8,
                         "image/gif")):
        with pytest.raises(ValueError):
            pub_image_bytes(data, ctype)
    a = _adapter()
    with pytest.raises(ValueError):
        _raw("upload_image")(a, b"not an image", "image/png")


def test_extra_numerics_and_shadow_tags_judged():
    extra = pub_extra(
        {"id": "p1", "publishedAt": -5, "readingTime": -3,
         "wordCount": 10 ** 14},
        ("id", "publishedAt", "readingTime", "wordCount"))
    assert extra == {"id": "p1"}
    extra = pub_extra(
        {"publishedAt": 1700000000000, "readingTime": 2.5,
         "wordCount": 42},
        ("publishedAt", "readingTime", "wordCount"))
    assert extra == {"publishedAt": 1700000000000,
                     "readingTime": 2.5, "wordCount": 42}
    assert pub_tags(["Café", "café", "CAFE", "tea"]) == ["Café", "tea"]
    with pytest.raises(ValueError):
        pub_tags_or_raise(["Café", "café"])
    assert pub_tags_or_raise(["Café", "tea"]) == ["Café", "tea"]
    # create payload path uses the same judgement
    a = _adapter()
    with pytest.raises(ValueError):
        a._build_post_payload(MediumPost(
            title="t", content="c", tags=["Café", "CAFE"]))
