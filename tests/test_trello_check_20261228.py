"""trello-check 20261228 守卫：Trello 残留新形状判定。

登记 docs/TRELLO-CHECK-20261228.md。adapter-check-c 已判定面
不重做；离线 stub，不发真请求。
"""
import pytest

from tests.test_adapter_check_c_20261228 import _adapter, _real_adapter
from src.common.trello_value import (
    trello_extra_clean, trello_id_or_raise, trello_rows,
    trello_url_value,
)
from src.integrations.base_adapter import IntegrationError

SECRET = "sk-" + "1234567890abcdefghij"


def test_identity_second_spellings_refused():
    for bad in ("%61lice", "&#97;lice", "alice:ads.txt", "(alice)",
                ".alice", "-alice", "alice.", "human:alice",
                "ａｌｉｃｅ", "alice​", "a..b", "(null)",
                "alice,bob", "alice?x=1", "alice#x", "alice%2fbob"):
        with pytest.raises(ValueError):
            trello_id_or_raise(bad)
    assert trello_id_or_raise("me") == "me"
    assert trello_id_or_raise("5f4c45809abc") == "5f4c45809abc"
    ad, calls = _adapter(ret={"id": "c1"})
    with pytest.raises(ValueError):
        ad.create_card("l1", "n", id_members=["alice", "%61lice"])
    with pytest.raises(ValueError):
        ad.list_boards(fields=["name", "Name"])
    assert calls == []


def test_secret_text_never_rides():
    ad, calls = _adapter(ret={"id": "b1"})
    for fn in (
            lambda: ad.create_board(SECRET),
            lambda: ad.create_board("n", description="s,k-" + SECRET[3:]),
            lambda: ad.create_board("n", note=SECRET),
            lambda: ad.add_card_comment("c1", SECRET),
            lambda: ad.add_card_attachment(
                "c1", url="https://example.com/x?token=" + SECRET),
            lambda: ad.create_board("name"),
    ):
        with pytest.raises(ValueError):
            fn()
    assert calls == []
    cleaned = trello_extra_clean({
        "nested": {"x": "s,k-" + SECRET[3:]},
        "link": "javascript:alert(1)", "pua": "x"})
    assert SECRET[3:] not in str(cleaned)
    assert "javascript" not in str(cleaned)
    assert "" not in str(cleaned)
    assert trello_url_value(
        "http://169.254.169.254/latest?token=abc") == ""
    ad, _ = _adapter(ret={"id": "b1", "name": SECRET,
                          "labelNames": {"green": SECRET}})
    board = ad.get_board("b1")
    assert board.name == "" and board.label_names["green"] == ""


def test_shadow_update_keys_refused():
    ad, calls = _adapter(ret={"id": "b1"})
    for kwargs in ({"Closed": False}, {"id_board": "b2"},
                   {"idBoard": "b2", "id_board": "b3"},
                   {"approvalId": "x", "name": "y"},
                   {"desc": "a", "description": "b"}):
        with pytest.raises(ValueError):
            ad.update_board("b1", **kwargs)
    with pytest.raises(ValueError):
        ad.create_board("n", Name="z")
    assert calls == []
    # exact 拼写仍通，approval_id 仍不进载荷
    ad.update_board("b1", closed=False, approval_id="a1")
    assert calls[0][2] == {"closed": "false"}


def test_bool_and_empty_dict_no_fake():
    for ret in ({"ok": "false"}, {"success": "false"}, 0, [],
                {"Error": "nope"}, {"errors": ["nope"]},
                {"error": 123}):
        ad, _ = _adapter(ret=ret)
        assert ad.delete_card("c1") is False, ret
    ad, _ = _adapter(ret={"_value": None})
    assert ad.delete_card("c1") is True
    ad, _ = _adapter(ret={})
    with pytest.raises(IntegrationError):
        ad.update_check_item("c1", "i1", state="complete")
    with pytest.raises(IntegrationError):
        ad.add_member_to_board("b1", "m1")


def test_garbage_prefix_and_dates():
    rows = trello_rows([1] * 5000 + [{"id": "b1"}])
    assert rows == [{"id": "b1"}]
    cleaned = trello_extra_clean(
        {f"k{i}": i for i in range(2000)} | {"id": "abc"})
    assert cleaned.get("id") == "abc"
    ad, _ = _adapter(ret={
        "id": "c1", "dateLastActivity": "garbage",
        "dateLastView": "9999-99-99"})
    card = ad.get_card("c1")
    assert card.date_last_activity == ""
    assert card.date_last_viewed == ""
    ad, _ = _adapter(ret={"id": "a1", "type": "createCard",
                          "date": "not-a-date"})
    assert ad.get_action("a1").date == ""
    ad, calls = _adapter(ret={"id": "c1"})
    with pytest.raises(ValueError):
        ad.create_card("l1", "n", due="2027-01-01 00:00:00")
    assert calls == []


def test_path_query_and_evil_numeric(monkeypatch):
    ad, seen = _real_adapter(monkeypatch)
    for path in ("boards?key=evil", "/boards", "boards//b1",
                 "boards/b1;foo"):
        with pytest.raises((ValueError, IntegrationError)):
            ad._make_request("GET", path, None, None)
    assert seen == {}

    class EvilFloat(float):
        def __float__(self):
            raise AssertionError("hook ran")

    class EvilInt(int):
        pass

    ad, calls = _adapter(ret={"id": "c1"})
    with pytest.raises(ValueError):
        ad.create_card("l1", "n", pos=EvilFloat(5))
    with pytest.raises(ValueError):
        ad.list_cards(board_id="b1", limit=EvilInt(5))
    assert calls == []
