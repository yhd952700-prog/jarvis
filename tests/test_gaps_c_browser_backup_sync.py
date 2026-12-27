"""分片C：强浏览器自动化 + 备份加密同步。

传输信封/令牌包装/备份 AAD 用真 cryptography；浏览器逻辑用假页面
单测 + 真 Playwright 页（本机无浏览器二进制时诚实 skip，不假绿）。
负测：明文 Bearer 拒、明文令牌不落盘、明文 cookie 会话拒载、
跨 owner bundle 拒、selector 多义拒、信封篡改拒。
"""
from __future__ import annotations

import io
import json
import os
import time

import pytest

# ----------------------------------------------------------------------
# 同步传输信封
# ----------------------------------------------------------------------
from src.sync.transport import (
    ClientSession, ServerHandshake, TransportError, seal_request,
    seal_response, token_hash, verify_proof,
)

TOKEN = "pairing-token-for-test-0123456789"


def test_transport_pull_roundtrip_and_tamper():
    client = ClientSession(TOKEN)
    # 明文标记须长且带连字符：短标记 "o1" 会随机出现在 base64
    # 密文/pub 里（CI 实证 'o1' in ct），那不是明文泄漏。长标记
    # 若以明文上网必逐字出现，base64 字母表无连字符故永不误报。
    marker = "owner-plaintext-marker-o1-do-not-send"
    envelope = seal_response(
        client.pub_b64, "GET", "/v1/sync/peer/bundle",
        {"bundle": {"owner": marker, "entities": [1, 2]}})
    assert marker not in json.dumps(envelope)  # 明文不上网
    opened = client.open_response("GET", "/v1/sync/peer/bundle", envelope)
    assert opened["bundle"]["owner"] == marker
    bad = dict(envelope)
    raw = bytearray(__import__("base64").b64decode(bad["ct"]))
    raw[-1] ^= 1
    bad["ct"] = __import__("base64").b64encode(bytes(raw)).decode()
    with pytest.raises(TransportError):
        client.open_response("GET", "/v1/sync/peer/bundle", bad)
    # 串方向/串路径解封失败（AAD 绑定）
    with pytest.raises(TransportError):
        client.open_response("POST", "/v1/sync/peer/bundle", envelope)


def test_transport_push_roundtrip():
    client = ClientSession(TOKEN)
    handshake = ServerHandshake()
    envelope = seal_request(
        client, handshake.pub_b64, "POST", "/v1/sync/peer/bundle",
        {"bundle": {"owner": "o1"}})
    assert handshake.open_request(
        "POST", "/v1/sync/peer/bundle", envelope)["bundle"]["owner"] == "o1"
    response = handshake.seal_response(
        client.pub_b64, "POST", "/v1/sync/peer/bundle",
        {"report": {"applied": 3}})
    assert client.open_response(
        "POST", "/v1/sync/peer/bundle", response)["report"]["applied"] == 3


def test_proof_verifies_without_token_on_wire():
    client = ClientSession(TOKEN)
    headers = client.proof_headers("GET", "/v1/sync/peer/bundle")
    assert TOKEN not in json.dumps(headers)
    verify_proof(
        [token_hash(TOKEN)], "GET", "/v1/sync/peer/bundle",
        headers["X-Jarvis-Sync-Ts"], headers["X-Jarvis-Sync-Nonce"],
        headers["X-Jarvis-Sync-Pub"], headers["X-Jarvis-Sync-Proof"])
    with pytest.raises(TransportError):  # 错令牌
        verify_proof(
            [token_hash("other")], "GET", "/v1/sync/peer/bundle",
            headers["X-Jarvis-Sync-Ts"], headers["X-Jarvis-Sync-Nonce"],
            headers["X-Jarvis-Sync-Pub"], headers["X-Jarvis-Sync-Proof"])
    with pytest.raises(TransportError):  # 过期证明
        verify_proof(
            [token_hash(TOKEN)], "GET", "/v1/sync/peer/bundle",
            headers["X-Jarvis-Sync-Ts"], headers["X-Jarvis-Sync-Nonce"],
            headers["X-Jarvis-Sync-Pub"], headers["X-Jarvis-Sync-Proof"],
            now=time.time() + 10_000)


# ----------------------------------------------------------------------
# 对端令牌落盘包装 + 旧明文迁移
# ----------------------------------------------------------------------
@pytest.fixture()
def sync_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    return tmp_path


def test_peer_token_wrapped_at_rest(sync_dir):
    from src.sync import state as sync_state

    sync_state.add_peer("peer-a", "http://192.168.1.9:8000", TOKEN)
    raw = (sync_dir / "sync" / "state.json").read_text(encoding="utf-8")
    assert TOKEN not in raw
    peer = sync_state.get_peer("peer-a")
    assert "token" not in peer and peer["token_wrapped"]
    assert sync_state.peer_token(peer) == TOKEN


def test_legacy_plaintext_peer_token_migrates(sync_dir):
    from src.sync import state as sync_state

    state = sync_state.load_state()
    state["peers"] = [{"name": "old", "base_url": "http://127.0.0.1:9",
                       "token": TOKEN, "last_sync_at": "", "watermark": ""}]
    sync_state.save_state(state)
    raw = (sync_dir / "sync" / "state.json").read_text(encoding="utf-8")
    assert TOKEN not in raw
    assert sync_state.peer_token(sync_state.get_peer("old")) == TOKEN


def test_tampered_wrapped_peer_token_fails_closed(sync_dir):
    from src.sync import state as sync_state

    sync_state.add_peer("peer-a", "http://127.0.0.1:9", TOKEN)
    peer = dict(sync_state.get_peer("peer-a"))
    peer["token_wrapped"] = "JARVIS-DPAPI-1:AAAA"  # 本机解不开的包装
    with pytest.raises(ValueError):
        sync_state.peer_token(peer)


def test_cross_owner_bundle_rejected():
    from src.sync.service import apply_remote_bundle

    with pytest.raises(ValueError, match="归属"):
        apply_remote_bundle(
            {"owner": "other-space", "entities": []}, "my-space",
            adapter=object())


def test_gateway_rejects_plaintext_bearer(sync_dir):
    pytest.importorskip("fastapi")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.sync import peer_router
    from src.sync import state as sync_state

    token = sync_state.create_pairing_token("owner-1")
    sync_state.set_enabled(True)
    app = FastAPI()
    app.include_router(peer_router)
    client = TestClient(app, raise_server_exceptions=False)
    # 明文 Bearer（旧协议）一律拒绝
    resp = client.get(
        "/v1/sync/peer/bundle",
        headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    # 信封协议拉取成功且响应无明文 owner
    session = ClientSession(token)
    resp = client.get(
        "/v1/sync/peer/bundle",
        headers=session.proof_headers("GET", "/v1/sync/peer/bundle"))
    assert resp.status_code == 200, resp.text
    assert "owner-1" not in resp.text
    opened = session.open_response(
        "GET", "/v1/sync/peer/bundle", resp.json())
    assert opened["bundle"]["owner"] == "owner-1"


# ----------------------------------------------------------------------
# 备份 age 新格式 + LHBAK 旧格式只读
# ----------------------------------------------------------------------
def test_backup_v2_aad_and_legacy_read():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    from src.backup.backup_manager import (
        decrypt_backup_bytes, encrypt_backup_bytes, encrypt_backup_stream,
    )

    key = os.urandom(32)
    blob = encrypt_backup_bytes(b"hello-backup", key)
    assert blob[:6] == b"LHAGE1"
    assert decrypt_backup_bytes(blob, key) == b"hello-backup"
    # 换头冒充旧格式：AAD 不符，拒绝
    with pytest.raises(ValueError):
        decrypt_backup_bytes(b"LHBAK1" + blob[6:], key)
    with pytest.raises(ValueError):  # 错钥
        decrypt_backup_bytes(blob, os.urandom(32))
    # 流式同格式互通
    buf = io.BytesIO()
    encrypt_backup_stream(io.BytesIO(b"stream-data"), key, buf)
    assert buf.getvalue()[:6] == b"LHAGE1"
    assert decrypt_backup_bytes(buf.getvalue(), key) == b"stream-data"
    # 旧 LHBAK1（无 AAD）/ LHBAK2（AAD=magic）只读兼容，永不新写
    nonce = os.urandom(12)
    legacy = b"LHBAK1" + nonce + AESGCM(key).encrypt(nonce, b"old", None)
    assert decrypt_backup_bytes(legacy, key) == b"old"
    legacy2 = b"LHBAK2" + nonce + AESGCM(key).encrypt(nonce, b"old2", b"LHBAK2")
    assert decrypt_backup_bytes(legacy2, key) == b"old2"
    with pytest.raises(ValueError):  # LHBAK2 换头冒充 LHBAK1：AAD 不符
        decrypt_backup_bytes(b"LHBAK1" + legacy2[6:], key)


# ----------------------------------------------------------------------
# 浏览器逻辑（假页面）
# ----------------------------------------------------------------------
from src.ai.tools.browser_tools import BrowserError, BrowserSession


class FakeLocator:
    def __init__(self, count=1, identity=None):
        self._count = count
        self._identity = identity or {"tag": "button", "text": "点我"}
        self.first = self

    def count(self):
        return self._count

    def evaluate(self, _js):
        return self._identity


class FakePage:
    def __init__(self, url="http://127.0.0.1/", title="t"):
        self.url = url
        self._title = title
        self.closed = False

    def title(self):
        return self._title

    def close(self):
        self.closed = True

    def bring_to_front(self):
        pass


def test_strict_locator_ambiguity_rejected():
    page = FakePage()
    page.locator = lambda sel: FakeLocator(count=3)
    with pytest.raises(BrowserError, match="不唯一"):
        BrowserSession()._strict_locator(page, "button")
    page.locator = lambda sel: FakeLocator(count=0)
    with pytest.raises(BrowserError, match="找不到"):
        BrowserSession()._strict_locator(page, "#nope")


def test_index_self_healing_semantic_fallback():
    sess = BrowserSession()
    page = FakePage()
    item = {"index": 0, "tag": "button", "text": "点我", "label": "",
            "role": "button", "name": "点我", "placeholder": "",
            "selector": "body > div > button"}
    sess._snapshot = {"url": page.url, "elements": [item]}
    page.locator = lambda sel: FakeLocator(count=0)  # cssPath 已断裂
    healed_locator = FakeLocator(count=1)
    page.get_by_role = lambda role, name, exact: healed_locator
    locator, healed = sess._resolve_index_locked(page, 0)
    assert healed is True and locator is healed_locator
    # 语义匹配多义绝不猜
    page.get_by_role = lambda role, name, exact: FakeLocator(count=2)
    page.get_by_text = lambda text, exact: FakeLocator(count=2)
    with pytest.raises(BrowserError, match="自愈"):
        sess._resolve_index_locked(page, 0)


def test_tabs_switch_close():
    sess = BrowserSession()
    a, b = FakePage("http://127.0.0.1/a", "A"), FakePage("http://127.0.0.1/b", "B")
    sess._pages = [a, b]
    sess._page = a
    assert sess.tabs()["count"] == 2
    assert sess.switch_tab(1)["title"] == "B"
    assert sess.close_tab(1)["tabs"] == 1 and b.closed
    with pytest.raises(BrowserError, match="只剩一个"):
        sess.close_tab(0)


def test_download_sanitizes_filename(tmp_path):
    sess = BrowserSession(download_dir=tmp_path / "dl")

    class FakeDownload:
        suggested_filename = "../../evil.sh"
        url = "http://127.0.0.1/evil.sh"

        def save_as(self, path):
            with open(path, "wb") as fh:
                fh.write(b"x")

        def failure(self):
            return None

    sess._on_download(FakeDownload())
    record = sess.downloads()["downloads"][0]
    assert record["saved"] is True
    assert record["filename"] == "evil.sh"
    assert str(tmp_path) in record["path"]


def test_plaintext_storage_state_refused(tmp_path):
    path = tmp_path / "session.state"
    path.write_text(json.dumps({"cookies": [{"name": "sid", "value": "x"}]}),
                    encoding="utf-8")
    sess = BrowserSession(storage_state_path=path)
    with pytest.raises(BrowserError, match="明文"):
        sess._load_storage_state()


def test_navigate_wait_until_and_wait_validation():
    sess = BrowserSession()
    with pytest.raises(BrowserError, match="wait_until"):
        sess.navigate("http://127.0.0.1/", wait_until="forever")
    with pytest.raises(BrowserError, match="state"):
        sess.wait_for(selector="#x", state="gone")


def test_new_tools_registered_and_playwright_runtime_dep():
    from src.ai.tools import plugin_tools
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES

    names = {e["name"] for e in plugin_tools.PLUGIN_TOOL_CATALOG}
    built = {t.name for t in plugin_tools.build_plugin_tools()}
    for name in ("browser_wait", "browser_tabs", "browser_select"):
        assert name in names and name in built
        assert CHAT_TOOL_GRADES[f"jarvis.browser.{name[8:]}"]["default_enabled"]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pyproject = open(os.path.join(root, "pyproject.toml"),
                     encoding="utf-8").read()
    runtime = pyproject.split("[project.optional-dependencies]")[0]
    assert '"playwright>=1.44"' in runtime
    registry = open(os.path.join(root, "oss-registry.yaml"),
                    encoding="utf-8").read()
    assert "name: playwright" in registry and "Apache-2.0" in registry


# ----------------------------------------------------------------------
# 真浏览器（无二进制诚实 skip）
# ----------------------------------------------------------------------
def test_real_browser_tabs_download_select_wait_heal(tmp_path):
    pytest.importorskip("playwright")
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    pages = {
        "/": """<html><head><title>home</title></head><body>
          <a id="pop" href="/pop" target="_blank">弹窗</a>
          <a id="dl" href="/file" download="report.txt">下载</a>
          <select id="city"><option value="sz">深圳</option>
          <option value="gz">广州</option></select>
          <div id="wrap"><button id="go" type="button"
            onclick="document.getElementById('msg').textContent='ok'">点我</button></div>
          <p id="msg"></p>
          <script>setTimeout(()=>{const d=document.createElement('div');
            d.id='late';d.textContent='迟到';document.body.appendChild(d)},300)
          </script></body></html>""",
        "/pop": "<html><head><title>pop</title></head><body>弹窗页</body></html>",
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/file":
                body = b"report-body"
                self.send_response(200)
                self.send_header("Content-Disposition",
                                 'attachment; filename="report.txt"')
            else:
                body = pages.get(self.path, "404").encode()
                self.send_response(200 if self.path in pages else 404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    sess = BrowserSession(download_dir=tmp_path / "dl",
                          storage_state_path=tmp_path / "s.state")
    try:
        try:
            opened = sess.navigate(base + "/", wait_until="load")
        except BrowserError as exc:
            pytest.skip(f"本机无可用浏览器二进制：{exc}")
        assert opened["title"] == "home"
        assert sess.wait_for(text="迟到", timeout_ms=5000)["state"] == "visible"
        assert sess.select_option("#city", "gz")["selected"] == ["gz"]
        # 编号快照后重构 DOM 使 cssPath 断裂，语义自愈仍点中。
        # cssPath 对有 id 的元素是 '#go'，只搬 DOM 不断裂（healed
        # 正确为 False）；须同时改 id（框架重渲染换 id 的形态）
        # 才真断裂，语义自愈按 role/name 找回同一按钮。
        elements = sess.elements()["elements"]
        go = next(e for e in elements if e["text"] == "点我")
        assert go["selector"] == "#go"
        sess._page.evaluate(
            "() => { const b=document.getElementById('go');"
            " b.id='go-rerendered';"
            " const w=document.createElement('section');"
            " document.body.appendChild(w); w.appendChild(b);"
            " document.getElementById('wrap').remove(); }")
        clicked = sess.click(index=go["index"])
        assert clicked["healed"] is True
        assert sess.read("#msg")["text"].strip() == "ok"
        # 下载捕获落盘。ci-51892158702 shard6:固定 500ms 等待在 CI
        # 负载下下载事件未及登记即断言空列表——改有界轮询等事件
        # 落地(断言强度不变,只是等满真实完成而非猜时长)。
        import time as _time

        sess.click("#dl")
        deadline = _time.monotonic() + 15
        downloads = sess.downloads()["downloads"]
        while not downloads and _time.monotonic() < deadline:
            sess._page.wait_for_timeout(100)
            downloads = sess.downloads()["downloads"]
        assert downloads and downloads[-1]["saved"] is True
        assert open(downloads[-1]["path"], "rb").read() == b"report-body"
        # 弹窗多标签(同理有界轮询,不猜固定时长)
        sess.click("#pop")
        deadline = _time.monotonic() + 15
        tabs = sess.tabs()
        while tabs["count"] != 2 and _time.monotonic() < deadline:
            sess._page.wait_for_timeout(100)
            tabs = sess.tabs()
        assert tabs["count"] == 2
        assert sess.switch_tab(0)["title"] == "home"
        # 会话持久：保存为包装形态（非明文 JSON）
        saved = sess.save_storage_state()
        assert saved["saved"] is True
        raw = (tmp_path / "s.state").read_bytes()
        assert raw.startswith((b"JARVIS-DPAPI-1:", b"JARVIS-RAW-1:"))
    finally:
        sess.close()
        httpd.shutdown()
