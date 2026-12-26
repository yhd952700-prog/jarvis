"""browser_submit 审批绑定负测：无关审批不可借用、批准只消费一次。

此前 verify 只查 status=approved：任何已批单（计划/shell 等）都能
拿来提交任意表单，且同一单在过期前可无限重放。现要求 operation
绑定 browser.submit，提交前原子消费（approved->executed），
畸形 expires_at fail-closed 不抛错。
"""
from __future__ import annotations

import time

from src.ai.tools.browser_tools import (
    BrowserSession,
    browser_submit,
    verify_browser_approval,
)


class _FakeLocator:
    def __init__(self, page):
        self._page = page

    def wait_for(self, **kw):
        return None

    def count(self):
        return 1

    def evaluate(self, js):
        return True  # 真提交控件形状（sweep2 起 submit 先验形状）

    def click(self, timeout=None):
        self._page.clicks += 1


class _FakePage:
    url = "https://example.test/form"

    def __init__(self):
        self.clicks = 0
        self.locator_obj = _FakeLocator(self)

    def title(self):
        return "表单"

    def wait_for_load_state(self, *a, **kw):
        return None

    def locator(self, selector):
        page = self

        class _Wrap:
            first = page.locator_obj

            def count(self):
                return 1

        return _Wrap()


def _session():
    sess = BrowserSession()
    page = _FakePage()
    sess._ensure = lambda: page  # noqa: SLF001 - 测试注入
    return sess, page


class _Store:
    """真 store 消费语义的最小替身：consume 只成功一次。"""

    def __init__(self, record):
        self.record = record
        self.consumed = 0

    def get_approval(self, approval_id):
        return self.record

    def consume_approval(self, approval_id, *, operation, def_id,
                         owner_account_id, submitted_by, decided_after):
        rec = self.record
        if (rec.get("status") != "approved"
                or rec.get("operation") != operation
                or rec.get("def_id") != def_id
                or rec.get("owner_account_id") != owner_account_id
                or rec.get("submitted_by") != submitted_by):
            return False
        rec["status"] = "executed"
        self.consumed += 1
        return True


def _record(**over):
    rec = {
        "status": "approved",
        "operation": "browser.submit",
        "def_id": "test-def",
        "owner_account_id": "owner",
        "submitted_by": "test",
        "expires_at": time.time() + 3600,
        "decided_at": time.time(),
    }
    rec.update(over)
    return rec


def test_unrelated_approved_approval_cannot_submit():
    sess, page = _session()
    store = _Store(_record(operation="plan"))
    result = browser_submit("ap-1", session=sess, store=store)
    assert result["success"] is False
    assert result["status"] == "approval_binding_mismatch"
    assert page.clicks == 0
    assert store.consumed == 0


def test_approved_submit_consumes_once_replay_refused():
    sess, page = _session()
    store = _Store(_record())
    first = browser_submit("ap-1", session=sess, store=store)
    assert first["success"] is True
    assert page.clicks == 1
    assert store.record["status"] == "executed"
    second = browser_submit("ap-1", session=sess, store=store)
    assert second["success"] is False
    assert page.clicks == 1  # 重放绝不第二次点击


def test_malformed_expires_at_fail_closed_not_raise():
    ok, status, _ = verify_browser_approval(
        "ap-1", store=_Store(_record(expires_at="not-a-time")))
    assert ok is False
    # expiry 权威口径：畸形 expires_at 一律按已过期 fail-closed
    assert status == "approval_expired"


def test_verify_requires_browser_submit_operation():
    ok, status, _ = verify_browser_approval(
        "ap-1", store=_Store(_record(operation="")))
    assert ok is False
    assert status == "approval_binding_mismatch"
