"""Single-port mode: the gateway serves the console on the same origin.

What these tests protect
------------------------
The console used to be a second process on a second port, reachable only
through a Vite dev proxy. Serving it from the gateway is what makes the whole
thing deployable behind one port -- and it is exactly the kind of change that
can quietly break every API route, because a catch-all sits in the same routing
table.

Two failure modes are pinned here, both measured rather than imagined:

1. **A root mount swallows the API.** ``app.mount("/", StaticFiles(html=True))``
   on starlette 1.6.0 answers *every* request with the SPA shell, so
   ``GET /v1/does-not-exist`` returns 200 ``text/html``. An API client then
   fails with a JSON parse error instead of a clean 404, and the reserved
   prefixes below can never be honoured. ``test_unknown_api_path_is_404_json``
   fails if that regresses.
2. **A reserved prefix can be forgotten.** ``/knowledge/query`` and
   ``/knowledge/search`` are real endpoints, but ``knowledge`` was initially
   absent from the reserved set, so an unknown ``/knowledge/...`` path answered
   200 ``text/html``. ``TestReservedPrefixesCoverTheWholeApi`` derives the
   prefixes from the live OpenAPI schema, so the list cannot rot silently.
3. **Missing build output must not change API behaviour -- and must explain
   itself.** A deployment without a bundle stays API-only, but a browser
   navigation gets an explicit Chinese 404 naming the build command, never a
   500 and never a bare ``Not Found``. CI builds the bundle before pytest, so
   this branch is exercised on every run.
4. **The PWA surface is served, and typed correctly.** The console installs on
   a desktop (independent window) and on a phone (home-screen icon) through the
   same manifest + service worker. A wrong ``Content-Type`` on ``sw.js``, or an
   icon the manifest promises but the bundle does not contain, makes the app
   silently non-installable -- with no error a user would ever see.
   ``TestPwaAssetsAreServable`` pins both, and assembles its bundle from the
   *committed* sources rather than from ``dist/`` so it cannot skip in CI.
"""
from __future__ import annotations

import json
import re
import struct
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import console_static
from src.gateway.console_static import (
    UI2_DIR_ENV,
    _is_reserved,
    is_installed,
    resolve_ui2_dir,
)
from src.gateway.main import get_app


@pytest.fixture
def console_dist() -> Path:
    # 旧 console 已删：fixture 名保留，指向唯一前端 ui2-workbench。
    resolved = resolve_ui2_dir()
    if resolved is None:
        pytest.skip("ui2-workbench absent")
    return resolved


@pytest.fixture
def client(auth_headers):
    """A default gateway app.

    Deliberately does **not** require a console bundle. The "API is not
    shadowed" assertions below are exactly what must keep working in an
    API-only deployment, so hanging this fixture off the bundle would skip
    that coverage on any source checkout without a build. Console-specific
    tests ask for ``console_dist`` explicitly instead. CI now builds the
    bundle before pytest, so those tests do run there as well.
    """
    # `with` runs lifespan; the health endpoints are registered inside it.
    # `auth_headers`: the API routers now sit behind the console auth gate, and
    # the point of these tests is that a real endpoint is *reached* (JSON, not
    # the console shell) -- so the request has to be a legitimate, signed one.
    with TestClient(get_app(), headers=auth_headers) as test_client:
        yield test_client


def _api_first_segments() -> set:
    """Every first path segment the running app actually exposes.

    Read from the OpenAPI schema rather than by walking ``app.routes``: on
    fastapi 0.141 ``include_router`` keeps its routes inside an
    ``_IncludedRouter`` wrapper that has no public ``.routes``, so ``app.routes``
    lists only the docs routes and silently under-reports (measured: 5 paths
    instead of 15). The schema is the app's own public statement of which
    endpoints exist.
    """
    with TestClient(get_app()) as client:
        return {
            path.strip("/").split("/", 1)[0]
            for path in client.get("/openapi.json").json().get("paths", {})
            if path.startswith("/")
        }


class TestReservedPrefixes:
    @pytest.mark.parametrize("path", [
        "v1", "v1/health", "/v1/does-not-exist",
        "api", "api/anything", "/api/anything",
        "docs", "redoc", "openapi.json",
    ])
    def test_api_paths_are_reserved(self, path):
        assert _is_reserved(path) is True

    @pytest.mark.parametrize("path", ["", "/", "approvals", "console/v1", "v11"])
    def test_console_paths_are_not_reserved(self, path):
        # "v11" must not be mistaken for "v1": the check is on the whole
        # first segment, not a prefix of it.
        assert _is_reserved(path) is False


class TestReservedPrefixesCoverTheWholeApi:
    """The list must be derived from the app, not from memory.

    Measured defect this guards: ``knowledge`` was left out, so an unknown
    ``/knowledge/...`` path answered ``200 text/html`` -- an API client got the
    SPA shell where it expected a 404, on a prefix nobody thought to add.
    """

    def test_every_api_prefix_is_reserved(self):
        missing = sorted(
            prefix for prefix in _api_first_segments()
            if not console_static._is_reserved(prefix)
        )
        assert not missing, (
            f"API prefix(es) {missing} are absent from "
            f"{sorted(console_static.RESERVED_PREFIXES)}: an unknown path under "
            "them returns the SPA shell instead of 404 JSON"
        )

    def test_the_guard_is_not_vacuous(self):
        # Without this, an empty schema would make the test above pass for the
        # wrong reason.
        detected = _api_first_segments()
        assert {"v1"} <= detected, detected


class TestApiIsNotShadowed:
    def test_health_is_json(self, client):
        response = client.get("/v1/health")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert response.json()["status"] == "ok"

    def test_openapi_schema_is_json(self, client):
        response = client.get("/openapi.json")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert "paths" in response.json()

    def test_swagger_ui_is_served(self, client):
        assert client.get("/docs").status_code == 200

    def test_a_real_api_endpoint_is_json(self, client):
        response = client.get("/v1/dashboard/summary")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")

    def test_unknown_api_path_is_404_json(self, client):
        """The regression: this returned 200 text/html with a root mount."""
        for path in ("/v1/does-not-exist", "/api/does-not-exist",
                     "/api/does-not-exist-2"):
            response = client.get(path)
            assert response.status_code == 404, path
            assert response.headers["content-type"].startswith("application/json"), path


class TestConsoleIsServed:
    def test_root_serves_the_ui2_shell_by_default(self, client, console_dist):
        # 默认入口已切 ui2：根路径直达 2.0 工作台外壳（标题钉住身份，
        # 不只验 200/html——旧 console 外壳同样满足后两者）。
        response = client.get("/")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert "<!doctype html>" in response.text.lower()
        assert "JARVIS 贾维斯工作台" in response.text
        assert '<base href="/">' in response.text
        assert response.headers["cache-control"] == "no-store"

    def test_a_deep_link_falls_back_to_the_shell(self, client, console_dist):
        # Client-side routes must survive a reload; otherwise every shareable
        # URL 404s. 未知路径回落默认入口（ui2）外壳。
        response = client.get("/approvals")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert "JARVIS 贾维斯工作台" in response.text

    def test_the_legacy_console_prefix_is_gone(self, client, console_dist):
        # /console/* 随旧树删除诚实 404；/ui2/ 是工作台别名。
        assert client.get("/console/").status_code == 404
        alias = client.get("/ui2/")
        assert alias.status_code == 200
        assert "JARVIS 贾维斯工作台" in alias.text

    def test_built_assets_are_served(self, client, console_dist):
        response = client.get("/manifest.webmanifest")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(
            "application/manifest+json")

    def test_a_missing_asset_is_a_real_404_and_logs_a_warning(
        self, client, console_dist, caplog
    ):
        """故障 6 的回归：缺失 JS 曾被兜底成 200 text/html（白屏却日志全绿）。

        现在必须返回真 404（JSON，带 code），并留下一条 WARNING，说明缺的是
        哪个资源、下一步该做什么。
        """
        missing = "/assets/__definitely-missing__.js"
        with caplog.at_level("WARNING", logger="src.gateway.console_static"):
            response = client.get(missing)
        assert response.status_code == 404
        assert response.headers["content-type"].startswith("application/json")
        assert response.json()["detail"]["code"] == "CONSOLE_ASSET_NOT_FOUND"
        warnings = [
            record.getMessage()
            for record in caplog.records
            if record.name == "src.gateway.console_static"
        ]
        assert any("evt=console.asset.missing" in line for line in warnings), warnings
        assert any(missing in line for line in warnings), warnings

    def test_only_navigation_methods_fall_back_to_the_shell(self, client, console_dist):
        # A POST under an unknown path is an API call that missed, not a page
        # to render: it must keep its JSON 404.
        shell = client.get("/no-such-client-route")
        assert shell.status_code == 200
        assert shell.headers["content-type"].startswith("text/html")

        api_call = client.post("/no-such-client-route")
        assert api_call.status_code == 404
        assert api_call.headers["content-type"].startswith("application/json")


class TestStaticCacheControl:
    """静态资源缓存策略：带指纹的长缓存、入口 HTML 不缓存。

    "升级后界面没变"与"每次启动重新下载整包 JS"是同一对矛盾的两端：入口
    HTML 引用的哈希文件名必须每次重新拿，而哈希资源本身不可变。这组断言
    钉住这两端，避免以后有人为了"快"把 ``index.html`` 也套上 long cache。
    """

    @pytest.fixture
    def cache_client(self, tmp_path, monkeypatch):
        # 缓存分档用临时 ui2 产物测，不依赖仓库 ui2-workbench 在位。
        dist = tmp_path / "dist"
        (dist / "assets").mkdir(parents=True)
        (dist / "index.html").write_text(
            "<!doctype html><html><body>console</body></html>", encoding="utf-8"
        )
        (dist / "assets" / "index-AbCd1234.js").write_text(
            "console.log(1)", encoding="utf-8"
        )
        (dist / "assets" / "logo.svg").write_text("<svg/>", encoding="utf-8")
        (dist / "sw.js").write_text(
            "self.addEventListener('install', () => {})", encoding="utf-8"
        )
        app = FastAPI()
        console_static.mount_console(app, ui2_dir=dist)
        with TestClient(app) as client:
            yield client

    def test_hashed_assets_are_immutable_and_long_lived(self, cache_client):
        response = cache_client.get("/assets/index-AbCd1234.js")
        assert response.status_code == 200
        assert response.headers["cache-control"] == (
            "public, max-age=31536000, immutable"
        )

    def test_the_entry_html_is_never_stored(self, cache_client):
        for path in ("/", "/approvals"):
            response = cache_client.get(path)
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store", path

    def test_the_service_worker_is_revalidated(self, cache_client):
        # 强缓存 sw.js 会让浏览器继续用旧 SW 回放旧外壳。
        response = cache_client.get("/sw.js")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-cache, must-revalidate"

    def test_unhashed_assets_are_not_given_immutable(self, cache_client):
        response = cache_client.get("/assets/logo.svg")
        assert response.status_code == 200
        assert "immutable" not in response.headers["cache-control"]

    def test_cache_control_classification_is_not_vacuous(self):
        # 直接钉分类函数：正则/比较写错时上面的 HTTP 断言会一起"通过"。
        assert console_static.cache_control_for("") == "no-store"
        assert console_static.cache_control_for("/") == "no-store"
        assert console_static.cache_control_for("/index.html") == "no-store"
        assert console_static.cache_control_for("/sw.js") == (
            "no-cache, must-revalidate"
        )
        assert console_static.cache_control_for("/assets/logo.svg") == (
            "no-cache, must-revalidate"
        )
        assert console_static.cache_control_for("/assets/index-AbCd1234.js") == (
            "public, max-age=31536000, immutable"
        )
        assert console_static.cache_control_for("/favicon.svg") == (
            "no-cache, must-revalidate"
        )


class TestTheFallbackCannotShadowLaterRoutes:
    """The regression that forced the 404-handler design.

    A catch-all *route* beats anything registered after it. Measured: the policy
    suites register ``GET /_test/round73/...`` probes on the app returned by
    ``get_app()`` and started receiving the SPA shell (200 ``text/html``)
    instead of reaching their own handler -- only GET, because the catch-all
    did not claim POST. The 404 handler runs only when *no* route matched, so
    it cannot shadow anything regardless of when that route was added.
    """

    def test_a_get_route_added_after_get_app_still_wins(self, console_dist):
        app = get_app()

        @app.get("/_test/late-added-get")
        async def late_added_get():
            return {"reached": True}

        with TestClient(app) as client:
            response = client.get("/_test/late-added-get")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        assert response.json() == {"reached": True}


class TestNoBuildOutputKeepsApiOnlyBehaviour:
    def test_no_fallback_is_installed_without_a_bundle(self, monkeypatch, tmp_path):
        monkeypatch.setenv(UI2_DIR_ENV, str(tmp_path / "absent-ui2"))
        assert is_installed(get_app()) is False

    def test_the_fallback_is_installed_with_a_bundle(self, console_dist):
        # Guard the guard: the assertion above would pass for the wrong reason
        # if nothing were installed at all. CI builds the bundle before pytest,
        # so this runs there too; it only skips on a checkout with no build.
        assert is_installed(get_app()) is True

    def test_navigation_without_a_bundle_returns_a_chinese_hint(
        self, monkeypatch, tmp_path
    ):
        """没有构建产物时，浏览器导航必须拿到能照做的中文 404，而不是 500。"""
        monkeypatch.setenv(UI2_DIR_ENV, str(tmp_path / "absent-ui2"))
        with TestClient(get_app()) as client:
            response = client.get("/goals")
        assert response.status_code == 404
        assert response.headers["content-type"].startswith("application/json")
        detail = response.json()["detail"]
        assert detail["code"] == "CONSOLE_NOT_BUILT"
        assert re.search(r"[\u4e00-\u9fff]", detail["message"])
        assert "JARVIS_UI2_DIR" in detail["message"]

    def test_the_api_still_works_without_a_bundle(self, monkeypatch, tmp_path):
        monkeypatch.setenv(UI2_DIR_ENV, str(tmp_path / "absent-ui2"))
        with TestClient(get_app()) as client:
            assert client.get("/v1/health").status_code == 200
            assert client.get("/").status_code == 404

    def test_a_directory_without_index_html_is_refused(self, monkeypatch, tmp_path):
        # Mounting a directory that has no entry page would 404 on every
        # request while looking like it was configured correctly.
        empty = tmp_path / "dist"
        empty.mkdir()
        (empty / "stray.txt").write_text("no entry page", encoding="utf-8")
        assert resolve_ui2_dir(empty) is None

    def test_a_nonexistent_directory_is_refused(self, monkeypatch, tmp_path):
        assert resolve_ui2_dir(tmp_path / "nowhere") is None


class TestBuildOutputIsAValidBundle:
    def test_index_html_is_a_real_document(self, console_dist):
        html = (console_dist / "index.html").read_text(encoding="utf-8")
        assert "<!doctype html>" in html.lower()
        assert "JARVIS 贾维斯工作台" in html

    def test_the_bundle_has_no_absolute_backend_url(self, console_dist):
        # The console must call the API relatively, or it breaks as soon as it
        # is served from any host other than localhost:8080.
        # 登记例外（Hughes 2026-12-26 产品三项定版）：单文件/演示打开时
        # 未连接态的唯一「连接本机后端」入口显式连回环默认网关，地址
        # 只许出现在这三处（注释/title/api 参数各一，test_product_three
        # 守卫钉住该入口）；默认 API 调用仍相对路径。除此三处外任何
        # 绝对后端 URL 仍不合格。
        index = (console_dist / "index.html").read_text(encoding="utf-8")
        for allowed in (
            "只连回环默认网关 127.0.0.1:8080",
            "连接本机网关 127.0.0.1:8080（只连回环，保留鉴权）",
            'u.searchParams.set("api", "http://127.0.0.1:8080")',
        ):
            assert index.count(allowed) == 1, allowed
            index = index.replace(allowed, "")
        assert "127.0.0.1:8080" not in index
        assert "localhost:8080" not in index


class TestMalformedAbsoluteUriRequestTarget:
    """绝对 URI 请求行不能变成 500。

    实测：``GET http://127.0.0.1:8081/v1/health HTTP/1.1`` 命中控制台的 404
    回落，``StaticFiles`` 把 ``http://...`` 当成本地路径去 stat，Windows 上
    路径里的 ``:`` 抛 ``OSError [WinError 123]``，网关返回 500。请求行畸形是
    客户端错误，必须是 400，而不是让服务端故障日志收噪音。
    """

    def test_absolute_uri_request_target_is_400_not_500(self, pwa_client):
        # 前导 "/" 与 ASGI 里真实的 ``scope["path"]`` 形状一致（见模块内的
        # ``_ABSOLUTE_URI_RE``）；httpx 原样保留路径中的 ``http://``。
        response = pwa_client.get("/http://evil.example.com/v1/health")
        assert response.status_code == 400, response.text
        assert response.json()["detail"]["code"] == "INVALID_REQUEST_TARGET"


# ---------------------------------------------------------------------------
# PWA 表面（桌面端独立窗口 / 手机端主屏图标）
# ---------------------------------------------------------------------------

#: 正典 dist 根（仓库根 ``console/``，wb 世代，已跟踪）。PWA 文件（manifest、
#: SW、图标、启动图）与入口 ``index.html`` 都在版本库里 —— 这正是下面的夹具
#: 从它组装的原因；``assets/``（JS 分块）与 ``theme/``（主题叠加层）不在
#: PWA 断言的覆盖面内，不拷。os 世代的 ``apps/console/console/public/`` 已随
#: consoleos 线删除。
UI2_DIST = Path(__file__).resolve().parents[1] / "ui2-workbench"


@pytest.fixture
def pwa_bundle(tmp_path, monkeypatch) -> Path:
    """ui2-workbench 唯一前端的 PWA 面（旧 console 已删）。"""
    monkeypatch.setenv(UI2_DIR_ENV, str(UI2_DIST))
    return UI2_DIST


@pytest.fixture
def pwa_client(pwa_bundle):
    with TestClient(get_app()) as test_client:
        yield test_client


def _manifest(bundle: Path) -> dict:
    return json.loads((bundle / "manifest.webmanifest").read_text(encoding="utf-8"))


class TestPwaAssetsAreServable:
    def test_manifest_is_served_with_the_manifest_mime(self, pwa_client, pwa_bundle):
        response = pwa_client.get("/manifest.webmanifest")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/manifest+json")

    def test_root_service_worker_unregisters_legacy(self, pwa_client, pwa_bundle):
        # 根 /sw.js 是旧 SW 自注销脚本；ui2 SW 在 /ui2/sw.js。
        response = pwa_client.get("/sw.js")
        assert response.status_code == 200
        assert "unregister" in response.text
        ui2_sw = pwa_client.get("/ui2/sw.js")
        assert ui2_sw.status_code == 200
        assert "javascript" in ui2_sw.headers["content-type"]

    def test_every_icon_the_manifest_promises_is_served_and_the_right_size(
        self, pwa_client, pwa_bundle
    ):
        icons = _manifest(pwa_bundle).get("icons") or []
        assert icons, "manifest 没有声明任何图标"
        for icon in icons:
            src = icon["src"]
            url = src if src.startswith("/") else "/" + src
            response = pwa_client.get(url)
            assert response.status_code == 200, src
            assert response.headers["content-type"] == "image/png", src
            assert response.content[:8] == b"\x89PNG\r\n\x1a\n", src
            declared = icon["sizes"].lower().split("x")
            width, height = struct.unpack(">II", response.content[16:24])
            assert [str(width), str(height)] == declared, (src, declared)

    def test_a_maskable_icon_is_declared(self, pwa_bundle):
        purposes = {
            purpose
            for icon in _manifest(pwa_bundle)["icons"]
            for purpose in str(icon.get("purpose") or "").split()
        }
        assert "maskable" in purposes, purposes

    def test_the_manifest_launches_standalone(self, pwa_bundle):
        manifest = _manifest(pwa_bundle)
        assert manifest["display"] == "standalone"
        assert manifest["start_url"] == "/ui2/"
        assert manifest["scope"] == "/ui2/"

    def test_the_shell_declares_the_manifest(self, pwa_bundle):
        html = (pwa_bundle / "index.html").read_text(encoding="utf-8")
        assert re.search(r'rel="manifest"', html), "入口未声明 manifest"


class TestClientModesAgreeAcrossTheWire:
    def test_the_guard_is_not_vacuous(self):
        from src.gateway import auth as gateway_auth

        assert tuple(gateway_auth.CLIENT_MODES) == ("desktop", "web", "mobile")


def test_api_docs_are_closed_by_default_and_open_only_with_dev_switch(monkeypatch):
    """/docs 与 /openapi.json 默认按生产处理，只有显式开发开关才开放。"""
    monkeypatch.delenv("JARVIS_HTTP_DOCS", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    with TestClient(
        get_app(), base_url="http://127.0.0.1:8080", client=("127.0.0.1", 50000)
    ) as default_app:
        assert default_app.get("/docs").status_code == 404
        assert default_app.get("/openapi.json").status_code == 404

    monkeypatch.setenv("JARVIS_HTTP_DOCS", "1")
    with TestClient(
        get_app(), base_url="http://127.0.0.1:8080", client=("127.0.0.1", 50000)
    ) as dev_app:
        assert dev_app.get("/docs").status_code == 200
        assert dev_app.get("/openapi.json").status_code == 200

    # 显式生产仍强制关闭，即使开发开关还留在环境里。
    monkeypatch.setenv("APP_ENV", "production")
    with TestClient(
        get_app(), base_url="http://127.0.0.1:8080", client=("127.0.0.1", 50000)
    ) as prod_app:
        assert prod_app.get("/docs").status_code == 404
        assert prod_app.get("/openapi.json").status_code == 404


# ---------------------------------------------------------------------------
# 默认入口 ui2（根直达工作台 / /console/* 已删诚实 404）
# ---------------------------------------------------------------------------

def _make_bundle(root: Path, marker: str) -> Path:
    root.mkdir(parents=True)
    (root / "index.html").write_text(
        f"<!doctype html><html><head><title>{marker}</title></head>"
        f"<body>{marker}</body></html>",
        encoding="utf-8",
    )
    return root


@pytest.fixture
def entry_bundles(tmp_path):
    ui2 = _make_bundle(tmp_path / "ui2", "UI2-SHELL")
    (ui2 / "shell-asset.js").write_text("// ui2 shell asset", encoding="utf-8")
    (ui2 / "manifest.webmanifest").write_text(
        '{"name": "ui2"}', encoding="utf-8"
    )
    return ui2


def _entry_client(ui2):
    app = FastAPI()
    console_static.mount_console(app, ui2_dir=ui2)
    return app, TestClient(app)


class TestUi2DefaultEntry:
    def test_root_and_unknown_paths_serve_the_ui2_shell(self, entry_bundles):
        app, client = _entry_client(entry_bundles)
        assert app.state.default_entry == "ui2"
        for path in ("/", "/index.html", "/approvals", "/deep/unknown/route"):
            response = client.get(path)
            assert response.status_code == 200, path
            assert "UI2-SHELL" in response.text, path
            assert '<base href="/">' in response.text, path
            assert response.headers["cache-control"] == "no-store", path

    def test_ui2_static_assets_served(self, entry_bundles):
        _app, client = _entry_client(entry_bundles)
        asset = client.get("/shell-asset.js")
        assert asset.status_code == 200
        assert "ui2 shell asset" in asset.text
        manifest = client.get("/manifest.webmanifest")
        assert manifest.status_code == 200
        assert manifest.headers["content-type"].startswith(
            "application/manifest+json"
        )

    def test_console_prefix_is_honest_404(self, entry_bundles):
        _app, client = _entry_client(entry_bundles)
        for path in ("/console", "/console/", "/console/index.html",
                     "/console/some-route"):
            assert client.get(path).status_code == 404, path
        assert client.post("/console/x").status_code == 404

    def test_missing_asset_and_non_navigation_stay_json_404(self, entry_bundles):
        _app, client = _entry_client(entry_bundles)
        missing = client.get("/__missing__.js")
        assert missing.status_code == 404
        assert missing.headers["content-type"].startswith("application/json")
        assert missing.json()["detail"]["code"] == "CONSOLE_ASSET_NOT_FOUND"
        for path in ("/v1/does-not-exist", "/api/does-not-exist"):
            response = client.get(path)
            assert response.status_code == 404, path
            assert response.headers["content-type"].startswith(
                "application/json"
            ), path
        posted = client.post("/no-such-client-route")
        assert posted.status_code == 404
        assert posted.headers["content-type"].startswith("application/json")

    def test_missing_ui2_keeps_the_chinese_hint(self, tmp_path):
        app, client = _entry_client(tmp_path / "absent-ui2")
        assert app.state.default_entry is None
        assert is_installed(app) is False
        response = client.get("/")
        assert response.status_code == 404
        detail = response.json()["detail"]
        assert detail["code"] == "CONSOLE_NOT_BUILT"
        assert re.search(r"[\u4e00-\u9fff]", detail["message"])
