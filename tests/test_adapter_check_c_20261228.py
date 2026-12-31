"""adapter-check-c 20261228 守卫：Trello 残留面判定。

登记 docs/ADAPTER-CHECK-C-20261228.md。离线 stub
_api_call/urlopen，不发真请求；写面 stub 审批门。
"""
import base64
import hashlib
import hmac
import io
import urllib.error

import pytest

import src.integrations.trello_adapter as trello_mod
from src.integrations.base_adapter import (
    IntegrationConfig, IntegrationError, RateLimitError,
)
from src.integrations.trello_adapter import TrelloAdapter


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, base_url="", **cfg):
    ad = TrelloAdapter(IntegrationConfig(
        name="trello", base_url=base_url,
        api_key="KEY123", access_token="TOK456", **cfg))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(method, path, params=None, json_body=None):
        calls.append((method, path, params, json_body))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def _real_adapter(monkeypatch, body=b'{"id":"b1","name":"x"}',
                  status=200, headers=None):
    ad = TrelloAdapter(IntegrationConfig(
        name="trello", base_url="",
        api_key="KEY123", access_token="TOK456"))
    ad.set_central_approval_gate(_Gate())
    seen = {}

    class Resp:
        def __init__(self):
            self.status = status
            self.headers = headers or {}

        def read(self, n=-1):
            return body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_open(req, timeout=None):
        seen["url"] = req.full_url
        seen["timeout"] = timeout
        if status >= 400:
            raise urllib.error.HTTPError(
                req.full_url, status, "err",
                hdrs=headers or {}, fp=io.BytesIO(body))
        return Resp()

    monkeypatch.setattr(
        trello_mod, "credential_safe_urlopen", fake_open)
    return ad, seen


def test_base_url_only_trello_https(monkeypatch):
    for bad in ("https://evil.example/1/",
                "http://api.trello.com/1/",
                "https://api.trello.com.evil.example/1/",
                "https://api.trello.com:8443/1/",
                "https://api.trello.com/other/",
                "https://user:pw@api.trello.com/1/"):
        with pytest.raises(ValueError):
            _adapter(base_url=bad)
    for good in ("", "https://api.trello.com",
                 "https://api.trello.com/1",
                 "https://api.trello.com/1/"):
        ad, _ = _adapter(base_url=good)
        assert ad.config.base_url == "https://api.trello.com/1/"
    ad, seen = _real_adapter(monkeypatch)
    ad.config.base_url = "https://evil.example/1/"
    with pytest.raises((ValueError, IntegrationError)):
        ad._make_request("GET", "boards/b1", None, None)
    assert seen == {}
    ad, seen = _real_adapter(monkeypatch)
    ad.config.access_token = {"x": 1}
    with pytest.raises((ValueError, IntegrationError)):
        ad._make_request("GET", "boards/b1", None, None)
    assert seen == {}


def test_connect_no_fake():
    for ret in ({}, {"id": {"x": 1}}, {"id": ""}, []):
        ad, _ = _adapter(ret=ret)
        with pytest.raises(IntegrationError):
            ad.connect()
        assert ad._member_id is None
    ad, _ = _adapter(ret={"id": "m1", "username": "alice"})
    assert ad.connect() is True
    assert ad._member_id == "m1" and ad._username == "alice"
    ad._member_id = {"x": 1}
    ad._username = ["u"]
    status = ad.get_status()
    assert status.extra["member_id"] is None
    assert status.extra["username"] is None


def test_read_rows_clean():
    ad, calls = _adapter(ret=[
        {"id": {"x": 1}, "name": ["n"]},
        "junk",
        {"id": "b2", "name": "ok", "closed": "false",
         "url": "javascript:alert(1)", "api_key": "SECRET",
         "prefs": {"token": "SECRET", "permissionLevel": "org"}},
    ])
    boards = ad.list_boards(fields="name")
    assert [b.id for b in boards] == ["b2"]
    assert boards[0].closed is False
    assert boards[0].url == ""
    assert "api_key" not in boards[0].extra
    assert "token" not in boards[0].prefs
    assert calls[0][2]["fields"] == "name"
    ad, _ = _adapter(ret={"id": "b1"})
    assert ad.list_boards() == []
    ad, _ = _adapter(ret=[{
        "id": "c1", "name": "x", "pos": "nan", "closed": "false",
        "idMembers": "alice", "due": "garbage",
        "labels": [{"id": "l1", "api_key": "S"}]}])
    card = ad.list_cards(board_id="b1")[0]
    assert card.pos == 0.0 and card.closed is False
    assert card.id_members == ["alice"] and card.due == ""
    assert "api_key" not in card.labels[0]
    ad, _ = _adapter(ret={"id": "l1", "name": "x",
                          "pos": {"x": 1}})
    assert ad.get_list("l1").pos == 0.0
    ad, _ = _adapter(ret={"id": "m1", "username": "u",
                          "avatarUrl": "javascript:x",
                          "url": "file:///etc/passwd",
                          "bio": {"s": 1}})
    member = ad.get_member("m1")
    assert member.avatar_url == "" and member.url == ""
    assert member.bio == ""
    assert "javascript" not in str(member.extra)


def test_write_shapes_zero_call():
    ad, calls = _adapter(ret={"id": "b1", "name": "x"})
    for fn in (
            lambda: ad.create_board(
                "n", desc="evil"),
            lambda: ad.create_board(
                "n", default_lists="false"),
            lambda: ad.create_board(
                "n", permission_level="superpublic"),
            lambda: ad.create_board("n", key="HACK"),
            lambda: ad.update_board(
                "b1", closed="false"),
            lambda: ad.update_board(
                "b1", api_key="SECRET"),
            lambda: ad.update_board("b1"),
            lambda: ad.create_card(
                "l1", "n", due="not-a-date"),
            lambda: ad.create_card(
                "l1", "n", url_source="javascript:alert(1)"),
            lambda: ad.create_card(
                "l1", "n", pos={"x": 1}),
            lambda: ad.list_cards(board_id="b1", limit=True),
            lambda: ad.list_cards(board_id="b1", limit=0),
            lambda: ad.list_cards(
                board_id="b1", list_id="l1"),
            lambda: ad.list_lists("b1", cards="bogus"),
            lambda: ad.move_card("c1"),
            lambda: ad.add_member_to_board(
                "b1", "m1", type_="superadmin"),
            lambda: ad.create_label("b1", "n", color={"x": 1}),
            lambda: ad.add_card_comment("c1", {"text": "hi"}),
            lambda: ad.set_check_item_state(
                "c1", "i1", complete="false"),
            lambda: ad.add_check_item("cl1", "n", checked=1),
    ):
        with pytest.raises(ValueError):
            fn()
    assert calls == []
    # 裸字符串成员是一个 id，绝不逐字拆；approval_id 不进载荷
    ad, calls = _adapter(ret={"id": "c1", "name": "x"})
    ad.create_card("l1", "n", id_members="alice",
                   approval_id="a1")
    assert calls[0][2]["idMembers"] == "alice"
    assert "approval_id" not in calls[0][2]


def test_delete_and_attachment_no_fake():
    ad, _ = _adapter(ret={"error": "nope"})
    assert ad.delete_card("c1") is False
    ad, _ = _adapter(ret={"_value": None})
    assert ad.delete_card("c1") is True
    ad, calls = _adapter(ret={"id": "a1"})
    with pytest.raises(ValueError):
        ad.add_card_attachment(
            "c1", url="javascript:alert(1)")
    with pytest.raises(ValueError):
        ad.add_card_attachment("c1", file_content=b"data")
    with pytest.raises(ValueError):
        ad.add_card_attachment("c1")
    assert calls == []
    ad, _ = _adapter(ret=[{"id": "a1", "url": "javascript:x",
                           "api_key": "S"}])
    rows = ad.list_card_attachments("c1")
    assert rows[0]["url"] == "" and "api_key" not in rows[0]


def test_actions_webhooks_parse():
    ad, calls = _adapter(ret=[{
        "id": "a1", "type": "createCard",
        "data": {"card": {"name": "x"}, "api_key": "S"},
        "memberCreator": {"username": "u", "token": "S"}}])
    action = ad.list_actions(
        board_id="b1", filter_types="createCard")[0]
    assert "api_key" not in action.data
    assert "token" not in action.member_creator
    assert calls[0][2]["filter"] == "createCard"
    with pytest.raises(ValueError):
        ad.list_actions(board_id="b1", card_id="c1")
    with pytest.raises(ValueError):
        ad.list_actions(board_id="b1", before="garbage")
    ad, _ = _adapter(ret=[
        {"id": "w1", "description": "d",
         "callbackURL": "javascript:x", "active": "false"},
        {"id": "w2", "description": "d",
         "callbackURL": "https://example.com/hook",
         "active": True, "consecutiveFailures": {"x": 1}}])
    hooks = ad.list_webhooks()
    assert [h.id for h in hooks] == ["w2"]
    assert hooks[0].consecutive_failures == 0
    ad, calls = _adapter(ret={"id": "w1"})
    with pytest.raises(ValueError):
        ad.update_webhook("w1", callbackURL="javascript:x")
    assert calls == []


def test_transport_strict(monkeypatch):
    for body in (b'{"id":"b1","id":"evil"}', b'{"x":NaN}',
                 b'{"x":1e999}', b'{"error":"nope"}'):
        ad, _ = _real_adapter(monkeypatch, body=body)
        with pytest.raises(IntegrationError):
            ad._make_request("GET", "boards/b1", None, None)
    ad, seen = _real_adapter(monkeypatch, body=b'[{"id":"b1"}]')
    assert ad._make_request(
        "GET", "members/me/boards", None, None) == [{"id": "b1"}]
    assert "key=KEY123" in seen["url"]
    ad, seen = _real_adapter(monkeypatch)
    with pytest.raises(ValueError):
        ad._make_request(
            "GET", "boards/b1", {"key": "HACK"}, None)
    with pytest.raises(ValueError):
        ad._make_request(
            "GET", "boards/b1", {"prefs": {"api_key": "S"}}, None)
    assert seen == {}
    ad, _ = _real_adapter(
        monkeypatch, body=b"slow", status=429,
        headers={"Retry-After": "garbage"})
    with pytest.raises(RateLimitError) as exc:
        ad._make_request("GET", "boards/b1", None, None)
    assert exc.value.retry_after == 10
    # token 路径日志脱敏
    ad, _ = _real_adapter(monkeypatch, body=b"[]")
    logged = []
    ad._log_request = lambda *a, **k: logged.append(a)
    ad._log_response = lambda *a, **k: logged.append(a)
    ad._make_request("GET", "tokens/TOK456/webhooks", None, None)
    assert "TOK456" not in str(logged)


def test_webhook_signature_secret_only():
    body = '{"x":1}'
    url = "https://example.com/hook"

    def sig(secret):
        return base64.b64encode(hmac.new(
            secret.encode(), (body + url).encode(),
            hashlib.sha1).digest()).decode()

    ad, _ = _adapter()
    # api_key 冒充 webhook secret 此前照过
    assert ad.verify_webhook_signature(
        body, sig("KEY123"), url) is False
    ad, _ = _adapter(webhook_secret="app-secret")
    assert ad.verify_webhook_signature(
        body, sig("app-secret"), url) is True
    assert ad.verify_webhook_signature(
        body, sig("app-secret"), "javascript:x") is False
    assert ad.verify_webhook_signature(
        "x" * 2_000_000, sig("app-secret"), url) is False
    assert ad.verify_webhook_signature(
        body, {"x": 1}, url) is False
