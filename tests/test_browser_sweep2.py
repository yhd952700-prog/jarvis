"""Browser sweep2 负测：审批作用域 + secret-hold 出口完整性。

此前 browser_submit 给定 selector 时点任意元素（删除按钮等非提交
控件也点，审批只绑 operation 不绑控件形状）；secret-hold 只脱敏
read 正文/elements 三字段，URL/title/links/href/downloads/evidence
流水里出现同一 secret 仍回模型上下文（GET 表单提交后 URL 带值）。
"""
from __future__ import annotations

import time

from src.ai.tools.browser_tools import (
    BrowserSession,
    browser_click,
    browser_submit,
)

SECRET = "example-placeholder-secret-9f3a"


class _Locator:
    def __init__(self, page, *, is_submit=False, href=""):
        self._page = page
        self._is_submit = is_submit
        self._href = href

    def wait_for(self, **kw):
        return None

    def count(self):
        return 1

    @property
    def first(self):
        return self

    def evaluate(self, js):
        if "e.form" in js:
            return self._is_submit
        if "href" in js:
            return self._href
        return {}

    def click(self, timeout=None):
        self._page.clicks += 1


class _Page:
    def __init__(self, locator):
        self.url = f"https://example.test/form?token={SECRET}"
        self.clicks = 0
        self._locator = locator

    def title(self):
        return f"表单 {SECRET}"

    def wait_for_load_state(self, *a, **kw):
        return None

    def locator(self, selector):
        return self._locator


class _Store:
    def __init__(self):
        self.record = {
            "status": "approved", "operation": "browser.submit",
            "def_id": "d", "owner_account_id": "o",
            "submitted_by": "t", "expires_at": time.time() + 3600,
            "decided_at": time.time(),
        }
        self.consumed = 0

    def get_approval(self, approval_id):
        return self.record

    def consume_approval(self, approval_id, **kw):
        if self.record["status"] != "approved":
            return False
        self.record["status"] = "executed"
        self.consumed += 1
        return True


def _session(locator):
    sess = BrowserSession()
    page = _Page(locator)
    sess._ensure = lambda: page  # noqa: SLF001
    sess._page = page  # noqa: SLF001
    sess._pages = [page]  # noqa: SLF001
    sess._hold_secret(SECRET)  # noqa: SLF001
    return sess, page


def test_submit_selector_non_submit_refused_not_consumed():
    sess, page = _session(_Locator(None, is_submit=False))
    sess._page._locator._page = page  # noqa: SLF001
    store = _Store()
    result = browser_submit("ap-1", selector="#delete", session=sess,
                            store=store)
    assert result["success"] is False
    assert result["status"] == "not_submit_control"
    assert page.clicks == 0
    assert store.consumed == 0  # 拒绝不消费，换真提交控件仍可用
    assert store.record["status"] == "approved"


def test_submit_selector_true_submit_still_works_and_redacts():
    sess, page = _session(_Locator(None, is_submit=True))
    sess._page._locator._page = page  # noqa: SLF001
    store = _Store()
    result = browser_submit("ap-1", selector="#go", session=sess,
                            store=store)
    assert result["success"] is True
    assert page.clicks == 1
    assert SECRET not in str(result)
    assert SECRET not in str(sess.evidence())


def test_click_javascript_href_refused():
    sess, page = _session(_Locator(None, href="javascript:submitForm()"))
    sess._page._locator._page = page  # noqa: SLF001
    result = browser_click("#x", session=sess)
    assert result["success"] is False
    assert page.clicks == 0


def test_state_tabs_downloads_evidence_redact_held_secret():
    sess, page = _session(_Locator(None))
    sess._downloads.append({  # noqa: SLF001
        "filename": f"{SECRET}.pdf",
        "url": f"https://example.test/dl?k={SECRET}",
        "saved": False, "path": "", "size_bytes": None, "failure": ""})
    sess._record("navigate", True, {"url": page.url})  # noqa: SLF001
    for out in (sess.state(), sess.tabs(), sess.downloads(),
                sess.evidence()):
        assert SECRET not in str(out), out


def test_elements_redact_all_string_fields():
    sess, _ = _session(_Locator(None))

    class _ElPage:
        url = "https://example.test/"

        def evaluate(self, js, limit):
            return [{"index": 0, "tag": "a", "type": "",
                     "text": SECRET, "label": SECRET, "name": SECRET,
                     "placeholder": SECRET,
                     "selector": f"#{SECRET}", "submit": False,
                     "disabled": False, "autocomplete": SECRET,
                     "name_attr": SECRET, "id_attr": SECRET,
                     "href": f"https://example.test/?k={SECRET}",
                     "role": "link"}]

    elements = sess._elements_locked(_ElPage())  # noqa: SLF001
    assert SECRET not in str(elements)
