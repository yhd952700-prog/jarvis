"""drive-check-b 20261227 守卫：exact/secret/无界残留。"""
import pytest

from src.common.box_value import (
    box_dict_value, box_entries, box_id_or_raise, box_kwargs_or_raise,
    box_text_or_raise, box_url_value,
)
from src.common.dropbox_value import (
    dbx_dict_value, dbx_entries, dbx_kwargs_or_raise, dbx_path_or_raise,
    dbx_text_or_raise, dbx_text_value, dbx_url_value,
)
from src.common.gdrive_value import (
    gd_file_row, gd_files, gd_page_size_or_raise, gd_query_or_raise,
    gd_status_entry, gd_token_value,
)

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return SECRET


class EvilDict(dict):
    def get(self, k, d=None):
        return SECRET

    def items(self):
        return [("evil", SECRET)]


class EvilList(list):
    def __iter__(self):
        return iter([{"id": "x1", "name": SECRET}] * 3)


class EvilInt(int):
    def __lt__(self, o):
        return False


def test_gdrive_exact_secret_unbounded():
    assert gd_token_value(EvilStr("tok")) is None
    assert gd_token_value("tok123") == "tok123"
    with pytest.raises(ValueError):
        gd_query_or_raise(EvilStr("q"))
    with pytest.raises(ValueError):
        gd_query_or_raise(SECRET)
    with pytest.raises(ValueError):
        gd_page_size_or_raise(EvilInt(10))
    assert gd_files({"files": EvilList()}) == []
    assert gd_files(EvilDict()) == []
    row = gd_file_row({"id": "x1", "name": SECRET})
    assert row["name"] == ""
    assert gd_file_row({"id": SECRET}) is None
    many = gd_files({"files": [{"id": str(i)} for i in range(5000)]})
    assert len(many) <= 1000
    status = gd_status_entry(EvilDict(), "scope1")
    assert status["status"] == "not_connected"
    big = gd_status_entry(
        {"status": "connected",
         "scopes": [f"s{i}" for i in range(5000)],
         "visible_bots": [SECRET]}, "s0")
    assert len(big["scopes"]) <= 100
    assert big["visible_bots"] == []


def test_dropbox_exact_secret_alias():
    with pytest.raises(ValueError):
        dbx_text_or_raise(EvilStr("x"), "name")
    with pytest.raises(ValueError):
        dbx_path_or_raise("/" + SECRET)
    assert dbx_text_value(SECRET) == ""
    assert dbx_url_value("https://example.com/x#" + SECRET) == ""
    row = {"id": "1", "api_key": SECRET, "name": "f"}
    out = dbx_entries({"entries": [row]})
    assert out and SECRET not in str(out)
    out[0]["id"] = "mut"
    assert row["id"] == "1"
    assert dbx_entries({"entries": EvilList()}) == []
    assert SECRET not in str(dbx_dict_value(
        {"api_key": SECRET, "nested": {"token": SECRET},
         "name": "keep"}))
    with pytest.raises(ValueError) as exc:
        dbx_kwargs_or_raise({SECRET: 1}, {"a": "bool"})
    assert SECRET not in str(exc.value)
    with pytest.raises(ValueError):
        dbx_kwargs_or_raise(EvilDict(), {"a": "bool"})


def test_box_exact_secret_alias():
    with pytest.raises(ValueError):
        box_text_or_raise(EvilStr("x"), "name")
    with pytest.raises(ValueError):
        box_id_or_raise(EvilInt(-5))
    assert box_url_value("https://example.com/x#" + SECRET) == ""
    row = {"id": "1", "api_key": SECRET}
    out = box_entries({"entries": [row]})
    assert out and SECRET not in str(out)
    out[0]["id"] = "mut"
    assert row["id"] == "1"
    assert SECRET not in str(box_dict_value({"api_key": SECRET}))
    with pytest.raises(ValueError) as exc:
        box_kwargs_or_raise({SECRET: 1}, {"a": "bool"})
    assert SECRET not in str(exc.value)


def test_json_deep_and_secret():
    deep = {}
    cur = deep
    for _ in range(200):
        cur["a"] = {}
        cur = cur["a"]
    with pytest.raises(ValueError):
        dbx_kwargs_or_raise({"x": deep}, {"x": "json"})
    with pytest.raises(ValueError):
        box_kwargs_or_raise({"x": {"api_key": SECRET}}, {"x": "json"})
    with pytest.raises(ValueError):
        dbx_kwargs_or_raise({"x": EvilDict()}, {"x": "json"})


def test_normal_still_works():
    assert gd_files({"files": [{"id": "1", "name": "a.txt"}]})[0][
        "name"] == "a.txt"
    assert dbx_path_or_raise("/folder/file.txt") == "/folder/file.txt"
    assert dbx_entries({"entries": [{"id": "1", "name": "f"}]})
    assert box_entries({"entries": [{"id": "1"}]})
    assert box_id_or_raise(0) == "0"
    assert dbx_kwargs_or_raise({"a": True}, {"a": "bool"}) == {"a": True}
