"""envelope-check: page/protocol envelope shadow/evil shapes."""
from src.common.page_value import page_envelope, stripe_page_params
from src.common.protocol_value import clean_json_value, jsonrpc_envelope_or_none
import pytest

class EvilDict(dict):
    def get(self, k, d=None): raise AssertionError("hook")
    def items(self): raise AssertionError("hook")
class EvilList(list):
    def __iter__(self): raise AssertionError("hook")
class EvilStr(str):
    def strip(self, *a): raise AssertionError("hook")
    def __len__(self): raise AssertionError("hook")

def test_page_envelope_evil_hooks_never_run():
    assert page_envelope(EvilDict(data=[{"a":1}])) == ([], False, "")
    rows, hm, url = page_envelope({"data": EvilList([{"a":1}]), "has_more": True, "url": EvilStr("/v1/x")})
    assert rows == [] and hm is True and url == ""
    assert page_envelope({"data": [EvilDict(a=1), {"b":2}]})[0] == [{"b":2}]

def test_page_envelope_shadow_fields_one_identity():
    rows, hm, url = page_envelope({"ｄａｔａ":[{"a":1}],"ｈａｓ＿ｍｏｒｅ":True,"ｕｒｌ":"/v1/customers"})
    assert rows == [{"a":1}] and hm is True and url == "/v1/customers"
    # exact+shadow conflict never fakes a next page / rows
    rows, hm, url = page_envelope({"data":[],"ｄａｔａ":[{"a":1}],"has_more":False,"ｈａｓ＿ｍｏｒｅ":True})
    assert rows == [] and hm is False

def test_page_envelope_url_and_rows_bounded_clean():
    for bad in ("https://x.example/\u202eevil", "https://user:pass@x.example/",
                "http://127.0.0.1/admin", "https://x.example/\u200b", "/v1/\ud800"):
        assert page_envelope({"data":[],"url":bad})[2] == "", bad
    assert page_envelope({"data":[],"url":"/v1/customers"})[2] == "/v1/customers"
    assert len(page_envelope({"data":[{"a":i} for i in range(5000)]})[0]) <= 1000

def test_stripe_params_shadow_and_evil():
    assert stripe_page_params(10, {"ｓｔａｒｔｉｎｇ＿ａｆｔｅｒ":"cus_1"}) == {"limit":10,"starting_after":"cus_1"}
    with pytest.raises(ValueError):
        stripe_page_params(10, {"starting_after":"a","ｓｔａｒｔｉｎｇ＿ａｆｔｅｒ":"b"})
    with pytest.raises(ValueError):
        stripe_page_params(10, EvilDict(starting_after="a"))

def test_protocol_envelope_evil_bidi_giant():
    assert jsonrpc_envelope_or_none(EvilDict(jsonrpc="2.0",method="ping",id=1)) is None
    assert jsonrpc_envelope_or_none({"jsonrpc":"2.0","method":EvilStr("ping"),"id":1}) is None
    assert jsonrpc_envelope_or_none({"jsonrpc":"2.0","method":"pi\u202eng","id":1}) is None
    assert jsonrpc_envelope_or_none({"jsonrpc":"2.0","method":"ping","id":10**5000}) is None
    assert jsonrpc_envelope_or_none({"jsonrpc":"2.0","id":1,"error":{"code":-1,"message":"x\u202ey"}}) is None
    assert clean_json_value({"x":-0.0}) == {"x":0.0}
    assert str(clean_json_value({"x":-0.0})["x"]) == "0.0"
    ok = jsonrpc_envelope_or_none({"jsonrpc":"2.0","method":"ping","id":1,"params":{"café":"★"}})
    assert ok["method"] == "ping"
