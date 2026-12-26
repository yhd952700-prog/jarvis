"""浏览器自动化（宪章决定 ④ 第二项）的测试。

本地 HTTP 服务器当测试页（不碰外网、确定性强），覆盖：
打开 → 读文/链接 → 点链接 → 填表 → 提交三态（无批/假批/真批），
以及接线（build_plugin_tools / 分档表）与注册表执行路径。
"""

from __future__ import annotations

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict

import pytest

# playwright 在 deploy-closure extra，不在 tests extra；缺包环境如实
# skip（产品侧缺包时浏览器工具报不可用，另有诚实面断言覆盖）。
pytest.importorskip("playwright")

from src.ai.tools.browser_tools import (
    BrowserSession,
    browser_click,
    browser_fill,
    browser_navigate,
    browser_read,
    browser_submit,
    verify_browser_approval,
)

INDEX_HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>测试站</title></head>
<body>
<h1>欢迎来到测试站</h1>
<p>这是一段正文。</p>
<a href="/page2">去第二页</a>
<button id="hello" type="button"
  onclick="document.getElementById('msg').textContent='点了'">点我</button>
<p id="msg"></p>
<form action="/submit" method="post">
  <input name="q" id="q" type="text">
  <input type="submit" value="提交">
</form>
</body></html>"""

PAGE2_HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>第二页</title></head>
<body><h1>这是第二页。</h1></body></html>"""


class _Handler(BaseHTTPRequestHandler):
    posts: list = []

    def log_message(self, *args: Any) -> None:  # 安静
        pass

    def do_GET(self) -> None:  # noqa: N802 - http.server 命名
        if self.path == "/page2":
            body = PAGE2_HTML.encode("utf-8")
        else:
            body = INDEX_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802 - http.server 命名
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8")
        type(self).posts.append(raw)
        body = f"已提交：{raw}".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture(scope="module")
def server():
    """本地测试站（整个模块共用一个端口，posts 每测清空）。"""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture(autouse=True)
def _clear_posts():
    _Handler.posts.clear()
    yield
    _Handler.posts.clear()


@pytest.fixture()
def session():
    """每测一个新的浏览器会话，测完关掉。"""
    sess = BrowserSession()
    yield sess
    sess.close()


@pytest.fixture()
def store(tmp_path):
    """隔离的工作流 store（审批单落临时库，不碰仓库 data/）。"""
    from src.workflow.store import get_workflow_store

    return get_workflow_store(str(tmp_path / "wf.db"))


def _make_approval(store, **overrides: Any) -> Dict[str, Any]:
    """建一张待批单（默认值全给齐，调用方只改要改的）"""
    kwargs: Dict[str, Any] = {
        "run_id": "test-run",
        "step_id": "test-step",
        "node_id": "test-node",
        "def_id": "test-def",
        "title": "提交表单",
        "operation": "browser.submit",
        "reason": "测试提交",
        "approvers": ["owner"],
        "submitted_by": "test",
        "owner_account_id": "owner",
        "timeout_seconds": 3600,
    }
    kwargs.update(overrides)
    return store.create_approval(**kwargs)


def _approved_approval(store) -> str:
    """建单 + 当场批掉，返回可用的 approval_id。"""
    approval = _make_approval(store)
    approval_id = str(approval["approval_id"])
    store.decide_approval(
        approval_id, decision="approved", decided_by="owner"
    )
    return approval_id


# ----------------------------------------------------------------------
# 读动作：打开 / 读文 / 点链接 / 填表
# ----------------------------------------------------------------------
def test_navigate_returns_title_and_url(server, session):
    result = browser_navigate(server + "/", session=session)
    assert result["success"] is True
    assert result["title"] == "测试站"
    assert result["url"] == server + "/"


def test_read_returns_text_and_links(server, session):
    browser_navigate(server + "/", session=session)
    result = browser_read(session=session)
    assert result["success"] is True
    assert "欢迎来到测试站" in result["text"]
    assert "这是一段正文" in result["text"]
    assert any(
        link["href"] == server + "/page2" for link in result["links"]
    )


def test_full_chain_open_read_click(server, session):
    """烟测主链：打开 → 读文 → 点链接 → 读第二页。"""
    opened = browser_navigate(server + "/", session=session)
    assert opened["success"] is True
    first = browser_read(session=session)
    assert "欢迎来到测试站" in first["text"]
    clicked = browser_click("a[href='/page2']", session=session)
    assert clicked["success"] is True
    assert clicked["url"] == server + "/page2"
    second = browser_read(session=session)
    assert second["success"] is True
    assert "这是第二页" in second["text"]


def test_click_plain_button_toggles_local_state(server, session):
    browser_navigate(server + "/", session=session)
    clicked = browser_click("#hello", session=session)
    assert clicked["success"] is True
    msg = browser_read("#msg", session=session)
    assert msg["text"].strip() == "点了"


def test_fill_sets_value(server, session, store):
    """填表本身不提交；值确实进了框（靠随后真批提交时服务端收到来证）。"""
    browser_navigate(server + "/", session=session)
    filled = browser_fill("#q", "hello", session=session)
    assert filled["success"] is True
    assert filled["filled"] is True
    approval_id = _approved_approval(store)
    submitted = browser_submit(approval_id, session=session, store=store)
    assert submitted["success"] is True
    assert _Handler.posts == ["q=hello"]


def test_read_elements_index_click_and_fill(server, session):
    """页面理解原语：read 返回编号元素，click/fill 按 index 动作，
    提交控件在快照里标 submit 且 index 点击仍被审批闸拒绝。"""
    browser_navigate(server + "/", session=session)
    result = browser_read(session=session)
    elements = result["elements"]
    by_text = {e["text"]: e for e in elements}
    assert by_text["去第二页"]["tag"] == "a"
    assert by_text["点我"]["submit"] is False
    assert by_text["提交"]["submit"] is True
    q = next(e for e in elements if e["selector"] == "#q")
    filled = browser_fill(value="by-index", index=q["index"],
                          session=session)
    assert filled["success"] is True and filled["filled"] is True
    refused = browser_click(index=by_text["提交"]["index"],
                            session=session)
    assert refused["success"] is False
    assert refused["status"] == "approval_required"
    assert _Handler.posts == []
    clicked = browser_click(index=by_text["点我"]["index"],
                            session=session)
    assert clicked["success"] is True
    assert browser_read("#msg", session=session)["text"].strip() == "点了"


def test_element_index_stale_after_navigation(server, session):
    browser_navigate(server + "/", session=session)
    elements = browser_read(session=session)["elements"]
    link = next(e for e in elements if e["text"] == "去第二页")
    clicked = browser_click(index=link["index"], session=session)
    assert clicked["success"] is True
    assert clicked["url"] == server + "/page2"
    # 旧快照 index 在新页面必须拒绝，绝不误点
    stale = browser_click(index=link["index"], session=session)
    assert stale["success"] is False
    assert "过期" in stale["error"] or "重新编号" in stale["error"]


def test_navigate_rejects_non_http_scheme(session):
    for bad in ("ftp://example.com/x", "file:///etc/passwd", "javascript:alert(1)", ""):
        result = browser_navigate(bad, session=session)
        assert result["success"] is False
        assert result["status"] == "failed"


def test_read_before_navigate_fails_honestly(session):
    result = browser_read(session=session)
    assert result["success"] is False
    assert "还没有打开页面" in result["error"]


# ----------------------------------------------------------------------
# 提交三态：无批 / 假批 / 真批
# ----------------------------------------------------------------------
def test_click_submit_without_approval_is_refused(server, session):
    browser_navigate(server + "/", session=session)
    browser_fill("#q", "hello", session=session)
    result = browser_click("input[type=submit]", session=session)
    assert result["success"] is False
    assert result["status"] == "approval_required"
    assert _Handler.posts == []


def test_submit_with_bogus_approval_is_refused(server, session, store):
    browser_navigate(server + "/", session=session)
    browser_fill("#q", "hello", session=session)
    result = browser_submit("ap-does-not-exist", session=session, store=store)
    assert result["success"] is False
    assert result["status"] == "approval_not_found"
    assert _Handler.posts == []


def test_submit_with_pending_approval_is_refused(server, session, store):
    browser_navigate(server + "/", session=session)
    browser_fill("#q", "hello", session=session)
    pending = _make_approval(store)
    result = browser_submit(
        str(pending["approval_id"]), session=session, store=store
    )
    assert result["success"] is False
    assert result["status"] == "approval_required"
    assert _Handler.posts == []


def test_submit_with_rejected_approval_is_refused(server, session, store):
    browser_navigate(server + "/", session=session)
    browser_fill("#q", "hello", session=session)
    approval = _make_approval(store)
    approval_id = str(approval["approval_id"])
    store.decide_approval(
        approval_id, decision="rejected", decided_by="owner"
    )
    result = browser_submit(approval_id, session=session, store=store)
    assert result["success"] is False
    assert result["status"] == "approval_required"
    assert _Handler.posts == []


def test_submit_with_approved_approval_posts(server, session, store):
    browser_navigate(server + "/", session=session)
    browser_fill("#q", "hello", session=session)
    approval_id = _approved_approval(store)
    result = browser_submit(approval_id, session=session, store=store)
    assert result["success"] is True
    assert result["submitted"] is True
    assert result["approval_id"] == approval_id
    assert _Handler.posts == ["q=hello"]


# ----------------------------------------------------------------------
# 审批验证单元（stub store，不碰数据库）
# ----------------------------------------------------------------------
class _StubStore:
    def __init__(self, record):
        self._record = record

    def get_approval(self, approval_id):
        return self._record


def test_verify_approval_empty_id():
    ok, status, _ = verify_browser_approval("")
    assert ok is False
    assert status == "approval_required"


def test_verify_approval_not_found():
    ok, status, _ = verify_browser_approval(
        "ap-nope", store=_StubStore(None)
    )
    assert ok is False
    assert status == "approval_not_found"


def test_verify_approval_pending_is_not_approved():
    ok, status, _ = verify_browser_approval(
        "ap-1", store=_StubStore({"status": "pending", "expires_at": None})
    )
    assert ok is False
    assert status == "approval_required"


def test_verify_approval_expired_is_refused():
    ok, status, _ = verify_browser_approval(
        "ap-1",
        store=_StubStore(
            {"status": "approved", "operation": "browser.submit",
             "expires_at": time.time() - 10}
        ),
    )
    assert ok is False
    assert status == "approval_expired"


def test_verify_approval_approved_passes():
    ok, status, _ = verify_browser_approval(
        "ap-1", store=_StubStore({"status": "approved",
                                  "operation": "browser.submit",
                                  "expires_at": None})
    )
    assert ok is True
    assert status == "approved"


# ----------------------------------------------------------------------
# 接线：插件工具表 / 分档表 / 注册表执行路径
# ----------------------------------------------------------------------
def test_build_plugin_tools_exposes_browser_tools():
    from src.ai.tools import plugin_tools

    names = {entry["name"] for entry in plugin_tools.PLUGIN_TOOL_CATALOG}
    for name in (
        "browser_navigate",
        "browser_read",
        "browser_click",
        "browser_fill",
        "browser_submit",
    ):
        assert name in names
    built = {tool.name for tool in plugin_tools.build_plugin_tools()}
    for name in (
        "browser_navigate",
        "browser_read",
        "browser_click",
        "browser_fill",
        "browser_submit",
    ):
        assert name in built


def test_chat_grades_cover_browser_tools():
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES

    for tool_id in (
        "jarvis.browser.navigate",
        "jarvis.browser.read",
        "jarvis.browser.click",
        "jarvis.browser.fill",
        "jarvis.browser.submit",
    ):
        assert tool_id in CHAT_TOOL_GRADES
    # 验收 D4：只读浏览默认给模型；提交仍 C 档默认关 + 正式确认。
    for tool_id in (
        "jarvis.browser.navigate",
        "jarvis.browser.read",
        "jarvis.browser.click",
        "jarvis.browser.fill",
    ):
        assert CHAT_TOOL_GRADES[tool_id]["default_enabled"] is True
    assert CHAT_TOOL_GRADES["jarvis.browser.submit"]["default_enabled"] is False
    assert CHAT_TOOL_GRADES["jarvis.browser.submit"]["grade"] == "C"
    assert CHAT_TOOL_GRADES["jarvis.browser.submit"]["confirm"] == "formal"


def test_registry_execute_browser_navigate(server, monkeypatch):
    """注册表全路径：注册 → 校验 → 批 → 激活 → 执行（聊天开关打补丁放行）。"""
    from src.ai.tool_registry import ToolRegistry
    from src.ai.tools.plugin_tools import build_plugin_tools
    from src.gateway import chat_tool_settings

    monkeypatch.setattr(
        chat_tool_settings, "is_chat_tool_enabled", lambda tool_id, **kw: True
    )
    registry = ToolRegistry()
    tools = {
        tool.tool_id: tool for tool in build_plugin_tools()
    }
    tool = tools["jarvis.browser.navigate"]
    registry.register(tool)
    assert registry.validate(tool.tool_id) is True
    assert registry.approve(tool.tool_id) is True
    assert registry.activate(tool.tool_id) is True
    # 注册表执行用默认会话；finally 里关掉，避免浏览器进程泄漏到别的测试。
    from src.ai.tools import browser_tools

    try:
        result = registry.execute(
            tool.tool_id,
            {"url": server + "/"},
            principal_id="test",
        )
        assert result.success is True
        assert result.output["title"] == "测试站"
    finally:
        browser_tools.close_default_session()
