"""zendesk-check 20261226 守卫：Zendesk 适配器本体判定。

登记 docs/ZENDESK-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.zendesk_adapter import TicketStatus, ZendeskAdapter


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "zendesk"),
        base_url=cfg.pop("base_url", "https://x.zendesk.com/api/v2/"),
        auth_type=AuthType.BASIC_AUTH, username="a@b.co",
        api_key="tok", **cfg)
    ad = ZendeskAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []
    ad._api_call = lambda m, p, **k: calls.append((m, p, k)) or (
        ret if ret is not None else {})
    return ad, calls


def test_config_garbage_normalized_or_refused():
    # adapter-check 配套：垃圾 name 构造即拒绝（integration
    # 唯一权威），timeout 垃圾仍归一默认。
    with pytest.raises(ValueError):
        _adapter(name=["zendesk"])
    ad, _ = _adapter(timeout=float("nan"))
    assert ad.config.name == "zendesk"
    assert ad.config.timeout == 30
    for bad in (["x"], "javascript:alert(1)", "not a url",
                "https://u:p@x.zendesk.com/api/v2/", ""):
        with pytest.raises(ValueError):
            _adapter(base_url=bad)
    ad2, _ = _adapter(timeout=-5)
    assert 0 < ad2.config.timeout <= 600


def test_create_ticket_shapes_and_no_kwargs_override():
    ad, calls = _adapter({"ticket": {"id": 1, "subject": "S"}})
    ad.create_ticket("S", tags="urgent",
                     custom_fields=[{"id": 9, "value": "v"}],
                     approval_id="appr-1")
    ticket = calls[-1][2]["json_body"]["ticket"]
    assert ticket["tags"] == ["urgent"]
    assert ticket["custom_fields"] == [{"id": 9, "value": "v"}]
    assert "approval_id" not in ticket  # 审批单不漏进工单载荷
    for kw in (dict(comment={"body": "HACK", "public": True}),
               dict(requester={"name": "x", "email": "x@y.co"}),
               dict(priority="bogus"), dict(status="bogus"),
               dict(ticket_type="bogus"), dict(tags=["a b"]),
               dict(custom_fields="x"),
               dict(custom_fields=[{"id": ["9"], "value": 1}]),
               dict(custom_fields=[{"id": 9, "value": float("nan")}]),
               dict(requester_email="bad"), dict(assignee_id=["1"])):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.create_ticket("S", **kw)
        assert len(calls) == before  # 零调用拒绝
    with pytest.raises(ValueError):
        ad.create_ticket(["S"])


def test_comment_privacy_false_string_never_public():
    ad, calls = _adapter({"ticket": {"id": 1}})
    for fn in (lambda: ad.update_ticket(
               1, comment_body="secret", comment_public="false"),
               lambda: ad.add_comment(1, "secret", public="false"),
               lambda: ad.solve_ticket(1, comment_body="x",
                                       comment_public="false")):
        with pytest.raises(ValueError):
            fn()
    assert calls == []
    out = ad.add_comment(1, "secret", public=False, uploads="tok1")
    assert out.public is False
    comment = calls[-1][2]["json_body"]["ticket"]["comment"]
    assert comment == {"body": "secret", "public": False,
                       "uploads": ["tok1"]}


def test_list_search_shapes_and_bad_rows():
    ad, calls = _adapter({"tickets": ["junk",
                                      {"id": 5, "subject": "求助"}],
                          "count": "7"})
    tickets, count, pages = ad.list_tickets(status=TicketStatus.NEW)
    assert [t.id for t in tickets] == [5]
    assert count == 7 and pages == 1
    tickets, _, _ = ad.list_tickets(status="open")
    assert calls[-1][2]["params"]["status"] == "open"
    for kw in (dict(status="bogus"), dict(priority=["high"]),
               dict(page_size="x"), dict(page_size=0),
               dict(page_size=101), dict(sort_by="bogus"),
               dict(assignee_id=["1"])):
        with pytest.raises(ValueError):
            ad.list_tickets(**kw)
    with pytest.raises(ValueError):
        ad.get_ticket(["1"])
    ad2, _ = _adapter({"results": ["junk", {"id": 1}], "count": "3",
                       "next_page": ["x"]})
    result = ad2.search("q")
    assert result.results == [{"id": 1}]
    assert result.total == 3 and result.next_page is None
    for args, kw in (([["q"]], {}), ("q", dict(search_type="bogus")),
                     ("q", dict(page_size=-5))):
        with pytest.raises(ValueError):
            ad2.search(*args, **kw)
    with pytest.raises(ValueError):
        ad2.list_satisfaction_ratings(score="bogus")
    with pytest.raises(ValueError):
        ad2.list_satisfaction_ratings(start_time="garbage")


def test_user_org_field_write_shapes():
    ad, calls = _adapter({"user": {"id": 1}})
    for kw in (dict(email="bad"), dict(role="bogus"),
               dict(verified="false"), dict(tags=["a b"])):
        with pytest.raises(ValueError):
            ad.create_user("N", **kw)
    assert calls == []
    ad.create_user("N", email="n@x.co", tags="vip")
    assert calls[-1][2]["json_body"]["user"]["tags"] == ["vip"]
    with pytest.raises(ValueError):
        ad.create_organization("O", shared_tickets="false")
    with pytest.raises(ValueError):
        ad.create_ticket_field("T", required="false")
    with pytest.raises(ValueError):
        ad.create_ticket_field("T", type_="bogus")
    with pytest.raises(ValueError):
        ad.upload_attachment("a&token=evil", b"x")
    with pytest.raises(ValueError):
        ad.upload_attachment("../a.txt", b"x")
    with pytest.raises(ValueError):
        ad.upload_attachment("a.txt", "notbytes")
    with pytest.raises(ValueError):
        ad.upload_attachment("a.txt", b"x", content_type="bogus")


def test_parse_garbage_safe_and_no_alias():
    ad, _ = _adapter()
    data = {"id": ["5"], "subject": ["S"], "tags": "urgent",
            "custom_fields": ["junk", {"id": 9, "value": "v"}],
            "satisfaction_rating": ["x"], "url": "javascript:alert(1)"}
    ticket = ad._parse_ticket(data)
    assert ticket.id == 0 and ticket.subject == ""
    assert ticket.tags == ["urgent"]
    assert ticket.custom_fields == [{"id": 9, "value": "v"}]
    assert ticket.satisfaction_rating == {} and ticket.url == ""
    ticket.extra["subject"] = "HACK"
    assert data["subject"] == ["S"]
    user = ad._parse_user({"id": "9", "name": ["N"], "active": "false",
                           "verified": "false", "tags": "vip",
                           "user_fields": ["x"]})
    assert user.id == 9 and user.name == ""
    assert user.active is False and user.verified is False
    assert user.tags == ["vip"] and user.user_fields == {}
    org = ad._parse_organization({"shared_tickets": "false",
                                  "shared_comments": True})
    assert org.shared_tickets is False and org.shared_comments is True
    comment = ad._parse_comment({"public": "false", "body": ["x"]})
    assert comment.public is False and comment.body == ""
    form = ad._parse_ticket_form({"ticket_field_ids": [1, "2", "x", True],
                                  "active": "false"})
    assert form.ticket_field_ids == [1, 2] and form.active is False
    assert ad._parse_ticket(["junk"]).id == 0
