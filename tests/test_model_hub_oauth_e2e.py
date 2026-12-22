"""OAuth 全流程可测闭环：loopback fake provider 真 HTTP 端到端。

authorize（PKCE/state）→ 302 callback → token 交换 → models 发现
→ 绑定 → resolve → 聊天 provider 构造。全部假 token、无真实账号、
无外网；fake provider 只监听 127.0.0.1 随机端口。
"""
from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import model_hub_api
from src.model_hub import oauth as oauth_mod
from src.model_hub.service import ModelHubService
from src.security.secret_store import InMemorySecretStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore
from _ui2_adapter import adapter_text as _adapter_text

ACCESS_1 = "at-FAKE-access-1"
ACCESS_2 = "at-FAKE-access-2"
REFRESH_1 = "rt-FAKE-refresh-1"
REFRESH_2 = "rt-FAKE-refresh-2"


class FakeProviderState:
    def __init__(self):
        self.challenge = None
        self.code = "auth-code-FAKE-1"
        self.token_fail = False
        self.issuer_override = None
        self.pkce_methods = ["S256"]
        self.seen_auth_headers = []
        self.grants = []



def _page_code(index):
    """清理版 adapter 内嵌同一文件：剥内嵌 adapter 段与注释后查页面代码。

    单接缝口径不变（页面零后端路径）；唯一例外是 Service Worker
    注册脚本地址（必须给 URL、无法走 adapter fetch），逐字枚举。
    """
    import re
    start = index.index("/* adapter.js 内嵌")
    seg_start = index.rindex("<script>", 0, start)
    seg_end = index.index("</script>", start) + len("</script>")
    adapter_seg = index[seg_start:seg_end]
    assert "/v1/" in adapter_seg  # 剥的确实是 adapter 段，非整页
    rest = index[:seg_start] + index[seg_end:]
    return re.sub(r"/\*.*?\*/", "", rest, flags=re.S)


def _handler(state: FakeProviderState, base_holder):
    class Handler(BaseHTTPRequestHandler):
        def _json(self, status, payload):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/oauth/authorize":
                assert qs["response_type"] == ["code"]
                assert qs["code_challenge_method"] == ["S256"]
                assert qs["client_id"] == ["fake-client"]
                state.challenge = qs["code_challenge"][0]
                redirect = qs["redirect_uri"][0]
                sep = "&" if "?" in redirect else "?"
                location = (redirect + sep + urllib.parse.urlencode(
                    {"code": state.code, "state": qs["state"][0]}))
                self.send_response(302)
                self.send_header("Location", location)
                self.end_headers()
            elif parsed.path == "/.well-known/openid-configuration":
                base = base_holder["base"]
                self._json(200, {
                    "issuer": state.issuer_override or base,
                    "authorization_endpoint": base + "/oauth/authorize",
                    "token_endpoint": base + "/oauth/token",
                    "response_types_supported": ["code"],
                    "code_challenge_methods_supported": state.pkce_methods,
                    "scopes_supported": ["openid", "profile", "offline_access"],
                })
            elif parsed.path == "/v1/models":
                auth = self.headers.get("Authorization") or ""
                state.seen_auth_headers.append(auth)
                if auth not in (f"Bearer {ACCESS_1}", f"Bearer {ACCESS_2}"):
                    self._json(401, {"error": "invalid_token"})
                    return
                self._json(200, {"data": [
                    {"id": "fake-model-1"}, {"id": "fake-model-2"}]})
            else:
                self._json(404, {"error": "not_found"})

        def do_POST(self):
            parsed = urllib.parse.urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            form = urllib.parse.parse_qs(self.rfile.read(length).decode())
            flat = {k: v[0] for k, v in form.items()}
            if parsed.path != "/oauth/token":
                self._json(404, {"error": "not_found"})
                return
            state.grants.append(flat.get("grant_type"))
            if state.token_fail:
                self._json(400, {"error": "invalid_grant"})
                return
            if flat.get("grant_type") == "authorization_code":
                verifier = flat.get("code_verifier") or ""
                digest = hashlib.sha256(verifier.encode()).digest()
                challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
                if flat.get("code") != state.code or challenge != state.challenge:
                    self._json(400, {"error": "invalid_grant"})
                    return
                self._json(200, {
                    "access_token": ACCESS_1, "refresh_token": REFRESH_1,
                    "token_type": "Bearer", "expires_in": 3600,
                    "scope": "openid profile"})
            elif flat.get("grant_type") == "refresh_token":
                if flat.get("refresh_token") not in (REFRESH_1, REFRESH_2):
                    self._json(400, {"error": "invalid_grant"})
                    return
                self._json(200, {
                    "access_token": ACCESS_2, "refresh_token": REFRESH_2,
                    "token_type": "Bearer", "expires_in": 3600,
                    "scope": "openid profile"})
            else:
                self._json(400, {"error": "unsupported_grant_type"})

        def log_message(self, *args):
            pass

    return Handler


@pytest.fixture()
def fake_provider():
    state = FakeProviderState()
    holder = {}
    server = HTTPServer(("127.0.0.1", 0), _handler(state, holder))
    base = f"http://127.0.0.1:{server.server_address[1]}"
    holder["base"] = base
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield base, state
    server.shutdown()


@pytest.fixture()
def client(tmp_path):
    wb_db = str(tmp_path / "workbench.db")
    WorkbenchStore(wb_db).create_bot(
        "alice", {"id": "agent-1", "name": "agent-1"})
    svc = ModelHubService(
        db_path=str(tmp_path / "mh.db"),
        secret_store=InMemorySecretStore(),
        agent_exists=WorkbenchAgentRegistry(wb_db).exists)
    model_hub_api._service = svc
    model_hub_api._pending_oauth.clear()
    app = FastAPI()
    app.include_router(model_hub_api.router)
    from src.gateway.account_context import (AccountContext,
                                             _standalone_node,
                                             require_account_principal)
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    yield TestClient(app), svc
    model_hub_api._service = None
    model_hub_api._pending_oauth.clear()
    svc.close()


def _start(client, base):
    r = client.post("/api/v2/model-hub/oauth/start", json={
        "custom": {
            "name": "Fake 订阅",
            "authorization_url": base + "/oauth/authorize",
            "token_url": base + "/oauth/token",
            "client_id": "fake-client",
            "scopes": ["openid", "profile"],
            "redirect_uri": "http://127.0.0.1:8765/callback?live=1",
        },
        "client_id": "fake-client",
        "redirect_uri": "http://127.0.0.1:8765/callback?live=1",
        "display_name": "Fake 订阅",
        "base_url": base + "/v1",
        "protocol": "openai_chat",
    })
    assert r.status_code == 200, r.text
    return r.json()


def _authorize_redirect(authorization_url):
    """模拟浏览器打开官方授权页：不跟随 302，取 Location 里的 code/state。"""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(authorization_url, timeout=5)
        raise AssertionError("authorize 应返回 302")
    except urllib.error.HTTPError as exc:
        assert exc.code == 302
        location = exc.headers["Location"]
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)
    return qs["code"][0], qs["state"][0]


def _connect(client, base):
    started = _start(client, base)
    code, state = _authorize_redirect(started["authorization_url"])
    assert state == started["state"]
    r = client.post("/api/v2/model-hub/oauth/callback",
                    json={"code": code, "state": state})
    assert r.status_code == 200, r.text
    return r


def test_loopback_fake_provider_full_loop(client, fake_provider):
    http, svc = client
    base, state = fake_provider
    r = _connect(http, base)
    body = r.json()
    provider = body["provider"]
    # token 不回显；拿到 token 不等于已连接（诚实态）。
    assert ACCESS_1 not in r.text and REFRESH_1 not in r.text
    assert body["token"]["has_refresh_token"] is True
    assert body["token"]["expires_at"] > time.time()
    assert provider["status"] == "not_connected"
    assert provider["auth_kind"] == "subscription_oauth"
    assert provider["base_url"] == base + "/v1"
    assert provider["credential"]["present"] is True
    pid = provider["provider_id"]

    # models 发现：Bearer 必须是 access_token 本体，不是 token 束 JSON。
    r = http.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert r.json()["error"] is None, r.text
    assert len(r.json()["persisted"]) == 2
    assert state.seen_auth_headers[-1] == f"Bearer {ACCESS_1}"
    assert http.get(f"/api/v2/model-hub/providers/{pid}").json()["status"] == "connected"
    models = http.get("/api/v2/model-hub/models").json()["models"]
    assert {m["source"] for m in models} == {"subscription"}
    pk = models[0]["model_pk"]

    # 绑定 → resolve → 聊天 provider 构造拿到真 access_token。
    http.put("/api/v2/model-hub/global-default", json={"model_pk": pk})
    r = http.put("/api/v2/agents/agent-1/model-binding", json={
        "mode": "independent", "default_model_pk": pk})
    assert r.status_code == 200, r.text
    r = http.get("/api/v2/agents/agent-1/model-resolve")
    assert r.json()["resolved"] is True and r.json()["model_pk"] == pk
    assert r.json()["source_label"].startswith("订阅·")
    from src.model_hub.runtime import provider_for_agent
    built = provider_for_agent("agent-1", service=svc)
    assert built.api_key == ACCESS_1
    assert built.model == models[0]["upstream_model_id"]


def test_state_replay_mismatch_and_expired(client, fake_provider):
    http, svc = client
    base, _state = fake_provider
    # 重放：同一 state 第二次 callback 拒绝。
    started = _start(http, base)
    code, state = _authorize_redirect(started["authorization_url"])
    ok = http.post("/api/v2/model-hub/oauth/callback",
                   json={"code": code, "state": state})
    assert ok.status_code == 200, ok.text
    replay = http.post("/api/v2/model-hub/oauth/callback",
                       json={"code": code, "state": state})
    assert replay.status_code == 400
    assert replay.json()["detail"]["error"]["code"] == "invalid_state"

    # 配置不一致：state 不能挪用到别的 client。
    started = _start(http, base)
    code, state = _authorize_redirect(started["authorization_url"])
    bad = http.post("/api/v2/model-hub/oauth/callback", json={
        "code": code, "state": state, "client_id": "other-client"})
    assert bad.status_code == 400
    assert bad.json()["detail"]["error"]["code"] == "state_mismatch"

    # 过期：pending 超过 TTL。
    started = _start(http, base)
    code, state = _authorize_redirect(started["authorization_url"])
    model_hub_api._pending_oauth[state]["created_at"] -= 601
    expired = http.post("/api/v2/model-hub/oauth/callback",
                        json={"code": code, "state": state})
    assert expired.status_code == 400
    assert expired.json()["detail"]["error"]["code"] == "state_expired"
    # 三次失败都没有多建 provider（只有第一次成功的 1 个）。
    assert len(http.get("/api/v2/model-hub/providers").json()["providers"]) == 1


def test_error_callback_and_exchange_failure_leave_no_orphan(client, fake_provider):
    http, svc = client
    base, state = fake_provider
    # 用户在官方页拒绝。
    started = _start(http, base)
    r = http.post("/api/v2/model-hub/oauth/callback", json={
        "state": started["state"], "error": "access_denied"})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "oauth_denied"
    assert http.get("/api/v2/model-hub/providers").json()["providers"] == []

    # token 兑换失败：零孤儿 provider、staging secret 已清理。
    state.token_fail = True
    started = _start(http, base)
    code, st = _authorize_redirect(started["authorization_url"])
    r = http.post("/api/v2/model-hub/oauth/callback",
                  json={"code": code, "state": st})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "token_exchange_failed"
    assert http.get("/api/v2/model-hub/providers").json()["providers"] == []
    assert not any("staging" in k for k in svc.secret_store._store)


def _expire_bundle(svc, provider, *, keep_refresh=True):
    account = provider["accounts"][0]
    ref = svc.credential_ref(account["account_id"])
    bundle = json.loads(svc.secret_store.get(ref))
    bundle["expires_at"] = int(time.time()) - 10
    if not keep_refresh:
        bundle["refresh_token"] = None
    svc.secret_store.set(ref, json.dumps(bundle))


def test_expired_token_auto_refresh_and_honest_failure(client, fake_provider):
    http, svc = client
    base, state = fake_provider
    provider = _connect(http, base).json()["provider"]
    pid = provider["provider_id"]

    # 过期 + 有 refresh：发现自动刷新并用新 token 成功。
    _expire_bundle(svc, provider, keep_refresh=True)
    r = http.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert r.json()["error"] is None, r.text
    assert "refresh_token" in state.grants
    assert state.seen_auth_headers[-1] == f"Bearer {ACCESS_2}"

    # 显式刷新端点。
    r = http.post(f"/api/v2/model-hub/providers/{pid}/oauth/refresh")
    assert r.status_code == 200 and r.json()["ok"] is True
    assert ACCESS_2 not in r.text

    # 过期 + 无 refresh：诚实 token_expired，不发过期 token。
    _expire_bundle(svc, provider, keep_refresh=False)
    before = len(state.seen_auth_headers)
    r = http.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert r.json()["error"]["code"] == "token_expired"
    assert len(state.seen_auth_headers) == before
    assert http.get(f"/api/v2/model-hub/providers/{pid}").json()["status"] == "failed"


def test_oidc_discover_endpoint(client, fake_provider):
    http, _svc = client
    base, state = fake_provider
    r = http.post("/api/v2/model-hub/oauth/oidc-discover",
                  json={"issuer_url": base})
    assert r.status_code == 200, r.text
    assert r.json()["authorization_url"] == base + "/oauth/authorize"
    assert r.json()["token_url"] == base + "/oauth/token"
    assert r.json()["pkce_s256"] is True

    # issuer 张冠李戴拒绝。
    state.issuer_override = "https://evil.example.com"
    r = http.post("/api/v2/model-hub/oauth/oidc-discover",
                  json={"issuer_url": base})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "oidc_issuer_mismatch"
    state.issuer_override = None

    # 明示不支持 S256 拒绝（不降级无 PKCE）。
    state.pkce_methods = ["plain"]
    r = http.post("/api/v2/model-hub/oauth/oidc-discover",
                  json={"issuer_url": base})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "oidc_unsupported"

    # 非 https 非 loopback issuer 拒绝。
    r = http.post("/api/v2/model-hub/oauth/oidc-discover",
                  json={"issuer_url": "http://idp.example.com"})
    assert r.status_code == 400


def test_custom_validation_and_preset_defaults(client):
    http, _svc = client
    presets = {p["id"]: p for p in
               http.get("/api/v2/model-hub/subscription-presets").json()["presets"]}
    assert presets["chatgpt"]["protocol"] == "openai_chat"
    assert presets["chatgpt"]["default_base_url"] == "https://api.openai.com/v1"
    assert presets["claude"]["protocol"] == "anthropic_messages"
    assert presets["gemini"]["protocol"] == "gemini_generate"

    def cfg(**over):
        base = dict(
            name="X", authorization_url="https://idp.example.com/authorize",
            token_url="https://idp.example.com/token", client_id="cid",
            scopes=["openid"], redirect_uri="http://127.0.0.1:8765/cb")
        base.update(over)
        return oauth_mod.CustomOAuthConfig(**base)

    # loopback http 端点允许（本地 IdP）；私网 http 拒绝。
    oauth_mod.validate_custom_oauth_config(cfg(
        authorization_url="http://127.0.0.1:9000/authorize",
        token_url="http://127.0.0.1:9000/token"))
    for over in (
        {"token_url": "http://192.168.1.10/token"},
        {"extra_authorize_params": {"state": "fixed"}},
        {"extra_authorize_params": {"code_challenge": "x"}},
        {"scopes": ["openid", "openid"]},
        {"client_secret_ref": "my secret value"},
        {"client_id": "has space"},
    ):
        with pytest.raises(oauth_mod.OAuthError):
            oauth_mod.validate_custom_oauth_config(cfg(**over))


def test_frontend_oauth_contract_static():
    root = Path(__file__).resolve().parent.parent / "ui2-workbench"
    adapter = _adapter_text()  # index 内嵌段（F-02）
    index = (root / "index.html").read_text(encoding="utf-8")
    for needle in ("oidcDiscover", "refreshOAuth", "base_url", "protocol"):
        assert needle in adapter
    # access_denied 文案改由后端 oauth_denied 诚实码呈现（页内完成轮）。
    # ci-i: OIDC fill is host onOidcFill + connect-island form
    # state (csBase/csIssuer host vars retired).
    for needle in ("onOidcFill", "liveRefreshOAuth", "liveOAuthReturn",
                   "pending.state"):
        assert needle in index, needle


def test_error_callback_consumes_pending_state_not_reusable(client, fake_provider):
    """页内完成：拒绝回调通知后端消费 pending，state 不能再拿去兑换。"""
    http, _svc = client
    base, _state = fake_provider
    started = _start(http, base)
    code, state = _authorize_redirect(started["authorization_url"])
    r = http.post("/api/v2/model-hub/oauth/callback", json={
        "state": state, "error": "access_denied",
        "error_description": "user refused"})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "oauth_denied"
    # 同一 state+code 事后兑换：pending 已消费，拒绝且不建 provider。
    replay = http.post("/api/v2/model-hub/oauth/callback",
                       json={"code": code, "state": state})
    assert replay.status_code == 400
    assert replay.json()["detail"]["error"]["code"] == "invalid_state"
    assert http.get("/api/v2/model-hub/providers").json()["providers"] == []

    # 上游未知错误码诚实呈现为 oauth_error，不回显任意注入文本。
    started = _start(http, base)
    r = http.post("/api/v2/model-hub/oauth/callback", json={
        "state": started["state"], "error": "server_error"})
    assert r.json()["detail"]["error"]["code"] == "oauth_error"


def test_callback_missing_state_or_code_honest_and_consumed(client, fake_provider):
    http, _svc = client
    base, _state = fake_provider
    # 缺 state：无效状态，不建 provider。
    r = http.post("/api/v2/model-hub/oauth/callback",
                  json={"code": "whatever", "state": ""})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "invalid_state"
    # 有 state 缺 code：missing_code 且 pending 一次性消费。
    started = _start(http, base)
    r = http.post("/api/v2/model-hub/oauth/callback",
                  json={"state": started["state"]})
    assert r.status_code == 400
    assert r.json()["detail"]["error"]["code"] == "missing_code"
    replay = http.post("/api/v2/model-hub/oauth/callback",
                       json={"code": "x", "state": started["state"]})
    assert replay.json()["detail"]["error"]["code"] == "invalid_state"
    assert http.get("/api/v2/model-hub/providers").json()["providers"] == []


def test_callback_only_code_state_completes_without_frontend_pending(
        client, fake_provider):
    """前端 sessionStorage pending 丢失时，仅 code+state 凭后端 pending
    绑定配置完成兑换+发现（页内完成不依赖前端发起记录）。"""
    http, _svc = client
    base, state = fake_provider
    started = _start(http, base)
    code, st = _authorize_redirect(started["authorization_url"])
    r = http.post("/api/v2/model-hub/oauth/callback",
                  json={"code": code, "state": st})
    assert r.status_code == 200, r.text
    pid = r.json()["provider"]["provider_id"]
    d = http.post(f"/api/v2/model-hub/providers/{pid}/discover-models")
    assert d.json()["error"] is None, d.text
    assert len(d.json()["persisted"]) == 2
    assert http.get(
        f"/api/v2/model-hub/providers/{pid}").json()["status"] == "connected"


def test_frontend_oauth_callback_in_page_contract_static():
    """回跳页内完成契约：同页跳转、scrub、常驻提示、落模型页、自动发现。"""
    root = Path(__file__).resolve().parent.parent / "ui2-workbench"
    adapter = _adapter_text()  # index 内嵌段（F-02）
    index = (root / "index.html").read_text(encoding="utf-8")
    # 同页跳转官方授权，不再新窗口打开授权页。
    assert "location.assign(r.authorizationUrl)" in index
    assert 'window.open(r.authorizationUrl' not in index
    # 捕获即 scrub 地址栏（connect 前）、重入守卫、常驻 notice、落模型页。
    for needle in ("liveOAuthCapture", "history.replaceState",
                   "liveOAuthProcessing", "liveOAuthNotice",
                   'phShow("models")', 'show("models")',
                   "discoverModels(p.providerId,(pending&&pending.spaceId)||\"\")",
                       "errorDescription",
                   "缺少 state", "state 与发起记录不一致"):
        assert needle in index, needle
    connect = (Path(__file__).resolve().parent.parent
               / "frontend/src/workbench/connect-island.tsx").read_text(
                   encoding="utf-8")
    assert "data-oauth-notice" in connect  # ci-i notice in island
    # adapter 单接缝：error 透传后端消费 pending；回跳形状自动进 live；
    # index 内零后端路径。
    assert "error_description" in adapter
    assert "oauthReturn" in adapter
    _code = _page_code(index)
    assert _code.count("/v1/") == _code.count(
        'serviceWorker.register("/v1/push/sw.js"') >= 1
