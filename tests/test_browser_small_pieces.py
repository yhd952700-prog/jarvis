"""OpenMausBot browser 小件负测：secret-hold / sensitive / evidence。

假 locator/page 注入，不拉真浏览器：敏感填入永不回显、证据包无值、
元素快照标注 sensitive 且脱敏 held secret、提交未批仍拒绝并入证据。
"""
from __future__ import annotations

import pytest

from src.ai.tools.browser_tools import (
    BrowserSession,
    browser_evidence,
    browser_fill,
    browser_submit,
    classify_sensitive_field,
)

SECRET = "s3cr3t-value-123"


class _FakeLocator:
    def __init__(self, meta, page):
        self._meta = meta
        self._page = page
        self.value = ""

    def wait_for(self, **kw):
        return None

    def evaluate(self, js):
        return dict(self._meta)

    def fill(self, value, timeout=None):
        self.value = value
        self._page.filled = value

    def input_value(self, timeout=None):
        return self.value


class _FakePage:
    url = "https://example.test/login"

    def __init__(self, meta):
        self._meta = meta
        self.filled = None
        self.locator_obj = _FakeLocator(meta, self)

    def title(self):
        return "登录"

    def locator(self, selector):
        page = self

        class _Wrap:
            first = page.locator_obj

            def count(self):
                return 1

        return _Wrap()


def _session(meta):
    sess = BrowserSession()
    page = _FakePage(meta)
    sess._ensure = lambda: page  # noqa: SLF001 - 测试注入
    return sess, page


@pytest.mark.parametrize(("meta", "kind"), [
    ({"type": "password"}, "password"),
    ({"type": "text", "autocomplete": "one-time-code"}, "otp"),
    ({"type": "text", "autocomplete": "cc-number"}, "payment_card"),
    ({"type": "text", "name": "api_key"}, "secret_token"),
    ({"type": "text", "placeholder": "请输入验证码"}, "otp"),
    ({"type": "text", "name": "q", "placeholder": "搜索"}, ""),
    ({}, ""),
])
def test_classify_sensitive_field(meta, kind):
    verdict = classify_sensitive_field(meta)
    assert verdict["kind"] == kind
    assert verdict["sensitive"] is bool(kind)


def test_sensitive_fill_never_echoes_and_evidence_has_no_value():
    sess, page = _session({"type": "password", "name": "pw"})
    result = browser_fill("#pw", SECRET, session=sess)
    assert result["success"] is True
    assert page.filled == SECRET  # 真填进去了
    assert SECRET not in str(result)  # 但不回模型上下文
    assert result["value"] == "[redacted]"
    assert result["sensitive_kind"] == "password"
    pack = browser_evidence(session=sess)
    assert SECRET not in str(pack)
    assert pack["held_secrets"] == 1
    fill_entries = [a for a in pack["actions"] if a["action"] == "fill"]
    assert fill_entries
    assert fill_entries[0]["value_length"] == len(SECRET)


def test_plain_fill_echoes_but_held_secret_stays_redacted():
    sess, _ = _session({"type": "password"})
    browser_fill("#pw", SECRET, session=sess)
    sess2_page = _FakePage({"type": "text", "name": "q"})
    sess._ensure = lambda: sess2_page  # noqa: SLF001
    result = browser_fill("#q", "hello", session=sess)
    assert result["value"] == "hello"
    assert result["redacted"] is False
    # 普通字段误填同一 secret 也不回显
    result2 = browser_fill("#q", SECRET, session=sess)
    assert SECRET not in str(result2)


def test_elements_annotate_sensitive_and_redact_held():
    sess, page = _session({"type": "password"})
    browser_fill("#pw", SECRET, session=sess)

    class _ElPage:
        url = "https://example.test/login"

        def evaluate(self, js, limit):
            return [
                {"index": 0, "tag": "input", "type": "password",
                 "text": SECRET, "label": "密码", "name": "密码",
                 "placeholder": "", "selector": "#pw", "submit": False,
                 "disabled": False, "autocomplete": "current-password",
                 "name_attr": "pw", "id_attr": "pw", "href": "",
                 "role": "textbox"},
                {"index": 1, "tag": "input", "type": "text",
                 "text": "", "label": "搜索", "name": "搜索",
                 "placeholder": "", "selector": "#q", "submit": False,
                 "disabled": False, "autocomplete": "",
                 "name_attr": "q", "id_attr": "q", "href": "",
                 "role": "textbox"},
            ]

    elements = sess._elements_locked(_ElPage())  # noqa: SLF001
    assert elements[0]["sensitive"] is True
    assert elements[0]["sensitive_kind"] == "password"
    assert SECRET not in str(elements)
    assert elements[1]["sensitive"] is False


def test_submit_without_approval_still_refused_and_recorded():
    sess, _ = _session({"type": "password"})
    result = browser_submit(approval_id="", session=sess)
    assert result["success"] is False
    pack = sess.evidence()
    submits = [a for a in pack["actions"] if a["action"] == "submit"]
    assert submits
    assert submits[0]["ok"] is False
