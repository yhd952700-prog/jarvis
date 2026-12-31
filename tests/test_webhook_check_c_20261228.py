"""webhook-check-c: shadow/evil residual judgement."""
from src.common import callback_value as c


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")


class EvilDict(dict):
    pass


def test_identity_shadow_and_evil():
    assert c.callback_id_or_empty(EvilStr("123")) == ""
    assert c.callback_id_or_empty("１２３") == "123"
    assert c.callback_id_or_empty("12\u202e3") == ""
    assert c.callback_id_or_empty("+85298718421") == "+85298718421"
    assert c.callback_label_or_empty("Al\u202eice") == ""
    assert c.callback_label_or_empty("\u0430dmin") == ""
    assert c.callback_label_or_empty("café") == "café"
    assert c.approval_id_or_none("ａｐｐ１") == "app1"
    assert c.approval_id_or_none("app\u202e1") is None
    assert c.telegram_secret_or_none(EvilStr("abc")) is None
    assert c.webhook_url_or_none(EvilStr("https://example.com/h")) is None


def test_text_and_dict_exact():
    assert c.callback_text_or_none(EvilStr("hi")) is None
    assert c.callback_text_or_none("hi\u202ethere") == "hithere"
    assert c.dict_or_empty(EvilDict(a=1)) == {}
    assert c.dict_or_empty({"a": 1}) == {"a": 1}


def test_payload_shadow_keys():
    assert c.webhook_payload_text_or_none(EvilDict(a=1)) is None
    assert c.webhook_payload_text_or_none({"\u202eapi_key": "x"}) is None
    assert c.webhook_payload_text_or_none({"a": 1, "ａ": 2}) is None
    assert c.webhook_payload_text_or_none({"ａ": 1}) == '{"a": 1}'


def test_form_and_hook_shadow():
    assert c.form_params_or_none([("Body", "hi"), ("Ｂｏｄｙ", "bye")]) is None
    assert c.form_params_or_none([("Bo\u202edy", "hi")]) is None
    assert c.form_params_or_none([("Ｂｏｄｙ", "hi")]) == {"Body": "hi"}
    assert c.hook_name_or_none("ｏｎ＿ｓａｖｅ", ["on_save"]) == "on_save"
    assert c.hook_name_or_none("x", [EvilStr("x")]) is None


def test_counts_secret_numeric_evil():
    assert c.delivery_counts_or_empty([("ｐｅｎｄｉｎｇ", 5)])["pending"] == 5
    assert c.delivery_secret_or_none("sec\u202eret") is None
    assert c.retry_after_or_none("５") == 5.0

    class EvilFloat(float):
        def __float__(self):
            raise RuntimeError("hook")

    class EvilInt(int):
        def __str__(self):
            raise RuntimeError("hook")

    assert c.epoch_or_zero(EvilFloat(1.0)) == 0.0
    assert c.http_status_or_none(EvilInt(200)) is None
    assert c.is_delivered_status(EvilInt(200)) is False
