"""wordpress-check 守卫（20261226）：形状判定唯一权威
wordpress_value，写面垃圾零调用拒绝、读面垃圾清洗不崩。"""
import pytest

from src.integrations.base_adapter import (
    AuthType, ConnectionStatus, IntegrationConfig, IntegrationError)
from src.integrations.wordpress_adapter import (
    WPMedia, WPUser, WordPressAdapter)


def _adapter():
    cfg = IntegrationConfig(
        name="wp", base_url="https://example.com/wp-json/",
        username="u", password="p", auth_type=AuthType.BASIC_AUTH)
    a = WordPressAdapter(cfg)
    a._approval_gate = type(
        "G", (), {"require": lambda self, *x, **k: True})()
    calls = []

    def fake(method, path, params=None, json_body=None):
        calls.append((method, path, params, json_body))
        return {"id": 1, "title": {"rendered": "t"}, "name": "n",
                "username": "u", "content": {"rendered": "c"}}

    a._api_call = fake
    a._api_call_with_headers = lambda m, p, params=None, json_body=None: (
        [fake(m, p, params, json_body), "junk", {"id": 2}],
        {"X-WP-Total": "x", "X-WP-TotalPages": "2"})
    return a, calls


def test_kwargs_approval_never_leaks_and_garbage_refused():
    a, calls = _adapter()
    a.create_post("real", approval_id="SECRET", meta={"k": 1})
    assert "approval_id" not in calls[-1][3]
    a.update_post(1, approval_id="SECRET", status="publish")
    assert calls[-1][3] == {"status": "publish"}
    for fn in (lambda: a.create_post(["t"]),
               lambda: a.create_post("t", sticky="false"),
               lambda: a.create_post("t", status="banana"),
               lambda: a.update_post([1], status="publish"),
               lambda: a.update_post(1, token="x"),
               lambda: a.create_comment(["c"], post_id=1),
               lambda: a.create_comment(
                   "c", post_id="1&force=true"),
               lambda: a.create_comment(
                   "c", post_id=1, author_url="javascript:x")):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_delete_force_bool_and_user_reassign_sent():
    a, calls = _adapter()
    with pytest.raises(ValueError):
        a.delete_post(1, force="false")
    assert calls == []
    a.delete_user(2, reassign=5)
    assert calls[-1][2] == {"force": "true", "reassign": 5}
    a.delete_media(3, force=False)
    assert calls[-1][2] is None


def test_list_shapes_and_totals():
    a, calls = _adapter()
    posts, total, pages = a.list_posts(
        status="publish", categories="12")
    assert len(posts) == 2 and total == 0 and pages == 2
    assert calls[-1][2]["categories"] == "12"
    assert calls[-1][2]["status"] == "publish"
    for fn in (lambda: a.list_posts(page="x"),
               lambda: a.list_posts(per_page=1000),
               lambda: a.list_posts(order="sideways"),
               lambda: a.list_posts(categories=[{"x": 1}]),
               lambda: a.list_categories(hide_empty="false")):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_parse_and_direct_construction_cleaned():
    a, _ = _adapter()
    media = a._parse_media({
        "id": "x", "title": "hello",
        "source_url": "javascript:alert(1)"})
    assert media.id == 0 and media.title == "hello"
    assert media.source_url == ""
    assert "javascript" not in str(media.extra)
    assert a._parse_category("junk").id == 0
    assert a._parse_comment(
        {"id": 1, "content": "hi"}).content == "hi"
    user = a._parse_user({
        "id": [1], "username": {"a": 1},
        "roles": "administrator", "link": "javascript:x",
        "avatar_urls": {"96": "javascript:x"}})
    assert user.id == 0 and user.username == ""
    assert user.roles == ["administrator"] and user.link == ""
    assert user.avatar_urls == {}
    direct = WPMedia(id=[1], title={"a": 1},
                     source_url="javascript:x",
                     extra={"token": "S"})
    assert direct.id == 0 and direct.title == ""
    assert direct.extra == {}
    assert WPUser(id=5, username="ed",
                  roles=["editor"]).roles == ["editor"]


def test_connect_identity_must_be_real():
    a, _ = _adapter()
    a._api_call = lambda m, p, params=None, json_body=None: (
        {"name": ["x"], "url": "javascript:x"} if p == ""
        else {"id": "false", "username": ["u"]})
    with pytest.raises(IntegrationError):
        a.connect()
    assert a._status is ConnectionStatus.ERROR
    a._api_call = lambda m, p, params=None, json_body=None: (
        {"name": "Site", "url": "https://example.com"}
        if p == "" else {"id": 7, "username": "admin"})
    assert a.connect() is True and a._current_user_id == 7


def test_create_user_roles_and_upload_shapes():
    a, calls = _adapter()
    a.create_user("u", "e@x.com", "pw", roles="administrator")
    assert calls[-1][3]["roles"] == ["administrator"]
    for fn in (lambda: a.create_user("u", "bad", "pw"),
               lambda: a.create_user("u", "e@x.com", ["pw"]),
               lambda: a.upload_media("../evil.php", b"x"),
               lambda: a.upload_media("a.png", "notbytes"),
               lambda: a.upload_media("a.png", b""),
               lambda: a.upload_media(
                   "a.png", b"x", post_id="1&x=2")):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []
