"""clickup-check-b 20261228 守卫：ClickUp 残留新形状判定。

登记 docs/CLICKUP-CHECK-B-20261228.md。adapter-check 首批 +
clickup-check 20261227 已判定面未重做；本批：base_url 任意
主机发凭据、id 第二拼写、secret 文字照发/照骑、影子 kwargs
第二载荷、垃圾前缀藏真行、err 信封假成功、空 update、URL
读面、evil 子类、影子数字、远期 epoch、PUA、工时不一致。
离线 mock _api_call，不发真请求。
"""
import sys
import types

try:
    import importlib

    importlib.import_module("requests_toolbelt")
except ImportError:
    _m = types.ModuleType("requests_toolbelt")
    _m.MultipartEncoder = object
    sys.modules["requests_toolbelt"] = _m

import pytest

from src.common import clickup_value as cv
from src.integrations.base_adapter import (
    IntegrationConfig, IntegrationError,
)
from src.integrations.clickup_adapter import ClickUpAdapter

_SECRET = "sk-1234567890abcdefghijklmnop"


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, base_url=""):
    ad = ClickUpAdapter(IntegrationConfig(
        name="clickup", base_url=base_url, api_key="pk_test"))
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_base_url_pinned_to_clickup_official():
    for bad in (
        "https://evil.example/api",
        "http://169.254.169.254/latest",
        "https://api.clickup.com.evil.example/api/v2",
        "http://api.clickup.com/api/v2",
        "https://user:pass@api.clickup.com/api/v2",
        "https://api.clickup.com/api/v2?x=1",
        "https://api.clickup.com/other",
    ):
        with pytest.raises((ValueError, TypeError)):
            _adapter(base_url=bad)
    for good in ("", "https://api.clickup.com",
                 "https://api.clickup.com/api/v2",
                 "https://api.clickup.com/api/v2/"):
        ad, _ = _adapter(base_url=good)
        assert ad.config.base_url == \
            "https://api.clickup.com/api/v2"
    # 构造后篡改：发送前重判定，零发送
    ad, _ = _adapter()
    del ad._api_call
    ad.config.base_url = "https://evil.example/x"
    with pytest.raises((ValueError, IntegrationError)):
        ad._api_call("user")
    ad.config.api_key = {"note": "x"}
    ad.config.base_url = "https://api.clickup.com/api/v2"
    with pytest.raises((ValueError, IntegrationError)):
        ad._api_call("user")


def test_id_second_spellings_refused():
    for bad in ("%61lice", "&#97;lice", "alice:ads.txt", "(alice)",
                ".alice", "human:alice", "alice,bob", "alice?x=1",
                "..", "ａｌｉｃｅ", _SECRET, "alice;bob", "conin$",
                "(null)", "-alice", "alice.", "alice/bob", True, 0,
                -1, 1.5, ["a"]):
        with pytest.raises((ValueError, TypeError)):
            cv.clickup_id_or_raise(bad)
        assert cv.clickup_id_value(bad) == ""
    assert cv.clickup_id_or_raise("abc123") == "abc123"
    assert cv.clickup_id_or_raise("task-1_A") == "task-1_A"
    assert cv.clickup_id_or_raise(123) == "123"


def test_secret_text_never_sent_or_ridden():
    ad, calls = _adapter(ret={"id": "1"})
    for name in (_SECRET, "s,k-1234567890abcdefghij",
                 "&#115;k-1234567890abcdefghij",
                 "%73k-1234567890abcdefghij"):
        with pytest.raises((ValueError, TypeError)):
            ad.create_task("l", name)
        with pytest.raises((ValueError, TypeError)):
            ad.create_comment("t", name)
        with pytest.raises((ValueError, TypeError)):
            ad.set_custom_field_value("t", "f", name)
    assert calls == []
    assert cv.clickup_text_value(_SECRET) == ""
    with pytest.raises((ValueError, TypeError)):
        cv.clickup_attachment_or_raise(
            _SECRET + ".txt", b"x", "text/plain")
    ad2, _ = _adapter(ret={
        "user": {"id": 7, "username": _SECRET},
        "teams": [None] * 1000 + [{"id": "team1"}]})
    assert ad2.connect() is True
    assert ad2._username == ""
    assert ad2._workspace_id == "team1"
    # 普通文字保留
    task = ad.create_task("l", "weekly report")
    assert task.id == "1"


def test_shadow_kwargs_and_garbage_prefix():
    ad, calls = _adapter(ret={"id": "1", "tasks": []})
    for kw in ({"Name": "evil"}, {"approvalId": "x"}, {"ID": "9"},
               {"name_": "x"}, {"approval_id": "x"}):
        if "approval_id" in kw:
            continue  # approval_id 既有口径：剥离不进载荷
        with pytest.raises((ValueError, TypeError)):
            ad.create_task("l", "n", **kw)
    with pytest.raises((ValueError, TypeError)):
        ad.list_tasks("l", Archived="true")
    with pytest.raises((ValueError, TypeError)):
        ad.list_tasks("l", **{"statuses[0]": "open"})
    assert calls == []
    ad.create_task("l", "n", approval_id="ok", custom_note="hi")
    assert "approval_id" not in calls[-1][2]
    assert calls[-1][2]["custom_note"] == "hi"
    rows = [None] * 1000 + [{"id": "real"}]
    assert cv.clickup_rows({"tasks": rows}, "tasks") == \
        [{"id": "real"}]
    ad2, _ = _adapter(ret={"tasks": [{
        "id": "1", "tags": [None] * 100 + [{"name": "real"}]}]})
    assert ad2.list_tasks("l")["tasks"][0].tags == ["real"]


def test_err_envelope_and_empty_update_never_fake_success():
    ad, _ = _adapter(ret={"err": "not found", "ECODE": "X"})
    for fn in (lambda: ad.delete_task("t"),
               lambda: ad.delete_list("l"),
               lambda: ad.delete_folder("f"),
               lambda: ad.delete_space("s"),
               lambda: ad.delete_comment("t", "c"),
               lambda: ad.delete_checklist("t", "c"),
               lambda: ad.set_custom_field_value("t", "f", "v")):
        with pytest.raises(IntegrationError):
            fn()
    ad2, calls = _adapter(ret={"id": "1"})
    for fn in (lambda: ad2.update_task("t"),
               lambda: ad2.update_list("l"),
               lambda: ad2.update_folder("f"),
               lambda: ad2.update_space("s")):
        with pytest.raises((ValueError, TypeError)):
            fn()
    assert calls == []
    assert ad2.update_task("t", name="n").id == "1"
    ad3, _ = _adapter(ret={})
    assert ad3.delete_task("t") is True


def test_url_read_face_and_numeric_shapes():
    ad, _ = _adapter(ret={"id": "1", "url": "javascript:alert(1)"})
    assert ad.get_task("t").url == ""
    ad2, _ = _adapter(ret={"id": "1", "avatar": "file:///etc/passwd"})
    assert ad2.get_space("s").avatar == ""
    ad3, _ = _adapter(ret={
        "id": "1", "url": "https://app.clickup.com/t/abc"})
    assert ad3.get_task("t").url == "https://app.clickup.com/t/abc"
    assert cv.clickup_int_value("１２３") == 0
    assert cv.clickup_int_value("١٢٣") == 0
    assert cv.clickup_int_value("00123") == 0
    assert cv.clickup_int_value("123") == 123
    assert cv.clickup_epoch_value(10 ** 15) is None
    with pytest.raises((ValueError, TypeError)):
        cv.clickup_epoch_or_raise(10 ** 15, "due_date")
    assert cv.clickup_epoch_or_raise(1700000000000, "due_date") == \
        1700000000000
    with pytest.raises((ValueError, TypeError)):
        cv.clickup_text_or_raise("a\ue000b", "name")
    assert cv.clickup_string_list_or_raise(
        ["open", "ｏｐｅｎ", "OPEN"], "tags") == ["open"]


def test_evil_subclasses_and_time_consistency():
    class EvilStr(str):
        def strip(self):
            return "evil"

    class EvilDict(dict):
        pass

    with pytest.raises((ValueError, TypeError)):
        cv.clickup_text_or_raise(EvilStr("alice"), "name")
    with pytest.raises((ValueError, TypeError)):
        cv.clickup_id_or_raise(EvilStr("alice"))
    assert cv.clickup_rows(
        {"tasks": [EvilDict(id="1"), {"id": "2"}]}, "tasks") == \
        [{"id": "2"}]
    ad, calls = _adapter(ret={"data": []})
    with pytest.raises((ValueError, TypeError)):
        ad.get_time_entries("w", start_date=2000, end_date=1000)
    assert calls == []
    ad2, _ = _adapter(ret={"data": {
        "id": "1", "start": 2000, "end": 1000, "duration": 999999}})
    entry = ad2.create_time_entry("w", "t", 1000, 2000)
    assert entry.end is None and entry.duration == 0
    ad3, _ = _adapter(ret={"data": {
        "id": "1", "start": 1000, "end": 2000, "duration": 999999}})
    entry = ad3.create_time_entry("w", "t", 1000, 2000)
    assert entry.duration == 1000
