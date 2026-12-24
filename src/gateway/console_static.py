"""Serve the built console from the gateway -- one process, one port.

Why this exists
---------------
The console (``console-src``) and the gateway used to be two processes
on two ports (5173 + 8080), stitched together by a Vite dev proxy. That is a
fine *development* setup and a poor *deployment* one: any environment that
hands you a single HTTP port -- a container behind a reverse proxy, the
publishing sandbox, a host that only forwards one port -- cannot reach the
second one at all.

The console already talks to the API with **relative** URLs
(``fetch('/v1/dashboard/summary')``), so serving its build output from the same
origin as the gateway needs no frontend change and no CORS. That is the whole
reason this is a small module rather than a build-system change.

Why a 404 handler, and neither ``app.mount("/", ...)`` nor a catch-all route
---------------------------------------------------------------------------
The obvious implementation is a root mount, and it is broken on
starlette 1.6.0 / fastapi 0.141.1. Measured, with a *bare* ``FastAPI()`` and
nothing but that mount:

    GET /v1/does-not-exist  ->  200  text/html   (the SPA shell)

A root mount rewrites the sub-scope path, so ``StaticFiles`` is asked for the
directory itself and its ``html=True`` branch answers every request with
``index.html``. Two consequences, both unacceptable:

* an unknown ``/v1/...`` path returns HTML with status 200 to an API client,
  which turns a routing mistake into a JSON parse error three layers away;
* any reserved prefix the routers do not handle can never 404.

The next attempt was a catch-all **route** (``/{full_path:path}``) registered
last, which fixed both -- and introduced a subtler defect: a route only loses
to the routes registered *before* it. Anything that appends a route after
``get_app()`` therefore got shadowed by the catch-all. Measured on this repo:
``tests/test_policy_enforcement_api.py`` registers ``GET /_test/round73/...``
probes on the returned app and began receiving the SPA shell (200 ``text/html``)
instead of reaching its own handler, because the catch-all already sat earlier
in the table. Only GET/HEAD were affected -- the catch-all did not claim POST --
which is exactly the kind of half-broken that hides until someone adds a route.

So the fallback is installed as the **404 exception handler**, and it **chains**:
it first offers the request to the console fallback and, when that returns
``None``, calls the handler that was already present. On the real gateway that
is ``main.py``'s sanitising handler; on a bare ``FastAPI()`` it is the framework
default. Starlette consults it only when *no* route matched, so it cannot shadow
anything, no matter when that route was added -- and because the previous
handler is preserved (not replaced), sanitisation and JSON shapes are unchanged.

Chaining is what makes ``mount_console`` self-sufficient: it used to rely on
``main.py`` to re-dispatch through ``app.state.console_fallback``. That
dependency was invisible until CI built a real bundle and the tests stopped
skipping -- a bare ``FastAPI()`` plus ``mount_console`` then served nothing at
all, because no exception handler was ever registered on it.

Contract
--------
* **No build output -> API-only, with an explicit hint.** A missing bundle is a
  log line, never a startup failure: the gateway serves the API, and a browser
  navigation to an unknown non-API path answers a Chinese 404 that names the
  build command -- not a 500, and not a bare ``Not Found`` that leaves the
  operator guessing.
* **API prefixes are never shadowed.** Every first segment the app serves an
  endpoint on -- ``/v1``, ``/api`` -- plus the docs surfaces
  (``/docs``, ``/redoc``, ``/openapi.json``) are excluded, so an unknown
  ``/v1/...`` still returns an honest 404 instead of the SPA shell.
* **Everything else stays the platform default.** A non-404 status, and a 404
  under a reserved prefix, are handed to FastAPI's own handler, so the JSON
  shape and headers are byte-for-byte what they would have been.
* **Deep links work.** Any other unknown ``GET``/``HEAD`` path serves
  ``index.html`` so client-side routes survive a page reload; a non-GET/HEAD
  request keeps its JSON 404.
* **The default entry is the UI/UX 2.0 workbench.** ``/`` and unknown
  non-API ``GET``/``HEAD`` paths resolve ui2 static files first, then the
  legacy console bundle (its hashed ``/assets/*`` stay reachable), and an
  unknown path falls back to the ui2 shell. The legacy console keeps its
  own prefix: ``/console/*`` always serves the old bundle, and ``/ui2``
  stays as the workbench alias (mounted separately). The rollback env
  ``JARVIS_DEFAULT_ENTRY`` was removed (patch-zero s1, 2026-12-21): it
  no longer rolls the root back, it is only recorded in the retirement
  observation so residual deployments stay visible. If the ui2 bundle
  is missing, the legacy bundle serves instead and a warning is logged
  -- never a silent swap, and no API route is removed or shadowed.
"""
from __future__ import annotations

from pathlib import Path
import gzip
import hashlib
import json
import logging
import os
import re
import threading
import time
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

#: Override the build-output location (useful in containers, where the bundle
#: is copied somewhere other than the source tree).
CONSOLE_DIST_ENV = "JARVIS_CONSOLE_DIST"

#: Default build output, anchored to the repository root so it does not depend
#: on the working directory: src/gateway/console_static.py -> repo root.
DEFAULT_CONSOLE_DIST = Path(__file__).resolve().parents[2] / "console"

#: First path segments that belong to the API and must never fall back to the
#: SPA shell.
#:
#: The list is not hand-maintained by memory: ``tests/
#: test_console_single_port.py`` derives every first segment from the running
#: app's OpenAPI schema and fails if one of them is absent here.
RESERVED_PREFIXES: frozenset = frozenset(
    {"v1", "api", "docs", "redoc", "openapi.json", ".well-known", "knowledge"}
)

#: Name of the installed handler. The handler is registered *for*
#: ``StarletteHTTPException``, a key FastAPI already populates with its own
#: default, so the name -- not the presence of the key -- is what tells the two
#: apart (see :func:`is_installed`).
FALLBACK_HANDLER_NAME = "console_fallback"


def _is_reserved(path: str) -> bool:
    """True when ``path`` addresses the API rather than a console route."""
    head = (path or "").strip("/").split("/", 1)[0]
    return head in RESERVED_PREFIXES


#: 绝对 URI 请求目标（代理形态 ``GET http://<host>/<path> HTTP/1.1``）。ASGI 把请求行
#: 原样（可能带一个前导 ``/``）放进 ``scope["path"]``；它不是静态路径，绝不能
#: 交给文件系统去 ``stat``。
#: 这里刻意用 ``<host>``/``<path>`` 占位而不是真实示例域名：``tests/security``
#: 的出站扫描是纯文本正则，任何 ``http://名字`` 形状都会被当成真实主机并要求登记。
_ABSOLUTE_URI_RE = re.compile(r"^/?[A-Za-z][A-Za-z0-9+.\-]*://")


#: 静态资源的扩展名。这些路径缺失时必须返回真 404，绝不能拿 ``index.html``
#: 顶上——浏览器会把 HTML 当 JS/CSS 解析失败，控制台白屏，而访问日志里仍是
#: ``200 text/html``，排障时看不出任何异常（实测就是故障 6 的形态）。
_ASSET_SUFFIXES = frozenset(
    {
        ".js", ".mjs", ".cjs", ".css", ".map", ".json",
        ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".avif",
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
        ".wasm", ".mp4", ".webm", ".txt", ".xml", ".webmanifest",
    }
)


def _looks_like_asset(path: str) -> bool:
    """True when a missing ``path`` is a static asset, not a client-side route."""
    clean = (path or "").lower()
    if clean.startswith("/assets/"):
        return True
    suffix = Path(clean).suffix
    return suffix in _ASSET_SUFFIXES


#: Vite 产物的文件名带内容哈希（``index-A1b2C3d4.js``）。只有这类文件可以
#: 长期强缓存：内容变了文件名就变，旧文件永远不会被"复用"成新代码。
_HASHED_ASSET_RE = re.compile(r"^assets/[^/]+-[A-Za-z0-9_-]{8,}\.[A-Za-z0-9]+$")

#: 一年（秒）。带指纹的资源算"永不过期"。
_IMMUTABLE_MAX_AGE = 31536000


def cache_control_for(path: str) -> str:
    """返回该静态路径应带的 ``Cache-Control`` 值。

    为什么要按路径分档，而不是"静态资源统一短缓存"：入口 ``index.html``
    里写的是**本次构建的哈希文件名**，它一旦被缓存，升级后浏览器仍会去拿
    旧哈希对应的旧 JS —— 这正是"更新了但界面没变"的来源。所以入口必须
    ``no-store``（每次都拿新的引用清单）；反过来，带哈希的 ``/assets/*``
    内容不可变，必须长缓存，否则每次启动都要重新下载整包 JS/CSS。

    ``sw.js`` 也不能强缓存：Service Worker 的更新检查依赖拿到最新的脚本，
    否则旧 SW 会继续回放旧外壳。
    """
    rel = (path or "").lstrip("/").split("?", 1)[0]
    if not rel or rel.endswith("/"):
        rel += "index.html"
    if _HASHED_ASSET_RE.match(rel):
        return f"public, max-age={_IMMUTABLE_MAX_AGE}, immutable"
    if rel == "index.html":
        return "no-store"
    return "no-cache, must-revalidate"


def _apply_cache_control(response, served_path: str):
    """给静态响应补 ``Cache-Control``；返回同一个响应对象。"""
    response.headers["Cache-Control"] = cache_control_for(served_path)
    return response


def is_installed(app: FastAPI) -> bool:
    """True when ``app`` is serving a default-entry bundle (ui2 or console).

    The source of truth is ``app.state.console_fallback``, not
    ``app.exception_handlers``: the fallback is now reached through a chaining
    exception handler (and ``main.py`` also re-dispatches to the state entry),
    so looking for a handler with a specific ``__name__`` would report "not
    installed" on a correctly mounted app -- which is exactly what happened
    when the state-based refactor landed.
    """
    handler = getattr(getattr(app, "state", None), "console_fallback", None)
    return callable(handler) and getattr(handler, "__name__", "") == FALLBACK_HANDLER_NAME


def _has_entry_page(candidate: Path) -> bool:
    """True when ``candidate`` is a directory with a usable entry page."""
    if not candidate.is_dir():
        return False
    if (candidate / "index.html").is_file():
        return True
    # A directory without an entry page would register and then 404 on
    # every request -- worse than not registering, because it looks like
    # it worked.
    logger.warning(
        "console build output at %s has no index.html -- not serving it "
        "(legacy bundle is retirement-observed; ui2 is the authority)", candidate,
    )
    return False


#: Installed-payload layout: the one-click package copies the built console
#: to ``<程序根>/console`` (see ``packaging/stage_payload.py``), which is
#: ``parents[2]`` of this file -- ``src/gateway/console_static.py`` -- when
#: the gateway runs from the installed tree.
_PAYLOAD_CONSOLE_DIRNAME = "console"


def resolve_console_dist() -> Optional[Path]:
    """Return the usable build output, or ``None`` when there is nothing to serve.

    Resolution order:

    1. ``JARVIS_CONSOLE_DIST`` when set -- explicit configuration wins, and
       a bad explicit value is refused (never silently overridden).
    2. The source-tree default, ``console/`` -- the tracked canonical dist
       (legacy bundle, retirement-observed; ui2 is the authority).
    3. The installed-payload layout, ``<程序根>/console`` -- v10 走查 V10-F1:
       the desktop service's ``-c`` bootstrap (and any launcher that does not
       set the env var) must still find the console instead of serving the
       API only and answering ``/`` with a 404. The launchers normally set
       the env var, so this only fires when they do not.
    """
    configured = (os.environ.get(CONSOLE_DIST_ENV) or "").strip()
    if configured:
        candidate = Path(configured).expanduser()
        return candidate if _has_entry_page(candidate) else None
    if _has_entry_page(DEFAULT_CONSOLE_DIST):
        return DEFAULT_CONSOLE_DIST
    payload = Path(__file__).resolve().parents[2] / _PAYLOAD_CONSOLE_DIRNAME
    if _has_entry_page(payload):
        return payload
    return None


def _warm_mimetypes() -> None:
    """把"第一次猜 MIME 类型"的一次性成本挪到挂载期（端口绑定之前）。

    ``StaticFiles`` 用 ``mimetypes.guess_type`` 决定 ``Content-Type``；Windows
    上第一次查询要读注册表（``HKEY_CLASSES_ROOT\\.html`` 等）。实测同一份
    dist、同一进程：首次 ``get_response`` 316.7ms，第二次 5.5ms，而文件本身
    的冷读只要 0.4ms——差的就是这笔一次性初始化。它必定落在浏览器拿到的
    第一个静态资源上，所以在挂载期（``get_app()`` 里，uvicorn 绑定端口之前）
    先做一次。
    """
    try:
        import mimetypes

        mimetypes.init()
        for name in ("index.html", "app.js", "app.css", "logo.svg", "font.woff2"):
            mimetypes.guess_type(name)
    except Exception:  # noqa: BLE001 - 预热失败绝不能阻断挂载
        logger.warning("mimetypes 预热失败（首屏首请求会承担一次性成本）", exc_info=True)


def _mark_first_screen(request: Request) -> None:
    """通知网关：首屏已经开始发出去，后台预热可以开始了。

    ``main.py`` 的对话链预热线程等这个事件（最多等 ``JARVIS_WARMUP_GRACE_S``
    秒）。用事件而不是固定延时，是因为"浏览器什么时候真的来拿首屏"只有这里
    知道；固定延时要么白等、要么正好撞上首屏渲染抢 GIL。
    """
    app = getattr(request, "app", None)
    event = getattr(app.state, "first_screen_served", None) if app is not None else None
    if event is not None:
        event.set()


def _warm_static_in_thread(
        shell_path: Optional[Path] = None) -> threading.Thread:
    """并行预热静态首屏（挂载期开线程，不占启动主链）。

    mimetypes 首次查询读 Windows 注册表是 I/O，可以和后面的路由注册重叠。
    线程句柄挂在 ``app.state.console_static_warm_thread`` 上，lifespan 在
    就绪前做一次有界 join，既并行又不把"预热没完成"带进首屏。

    根壳预读+预压缩（CB3）也在这里：原生窗口就绪瞬间根路径请求若现读
    1.8MB 壳+正则注入+每请求 gzip，全压在事件循环上与 health/ready
    轮询、托盘、免密登录同窗爆发。挂载期在预热线程把 identity/gzip
    两份字节与 ETag 都备好，首请求起只剩内存命中。
    """

    def _run() -> None:
        _warm_mimetypes()
        if shell_path is not None:
            try:
                _shell_entry(shell_path)
            except Exception:  # noqa: BLE001 - 预热失败首请求再建
                logger.warning(
                    "根壳预读/预压缩失败（首请求时再建）", exc_info=True)

    thread = threading.Thread(target=_run, name="console-static-warm", daemon=True)
    thread.start()
    return thread


# ---------------------------------------------------------------------------
# 根壳缓存（CB3）：预读 + 预压缩 + ETag/304
# ---------------------------------------------------------------------------
# 此前根壳文本虽按 (mtime_ns, size) 缓存，但 HTMLResponse 每请求仍在
# 事件循环上编码 1.8MB，外层 GZipMiddleware 再每请求现压一遍；/ui2/
# 别名走 StaticFiles 同样每请求现压。就绪瞬间原生窗口+浏览器+托盘
# 并发拿壳，压缩在循环上串行叠加（CA 审计点火者之一）。
#
# 现在：壳文件按 (mtime_ns, size) 失效，identity 与 gzip 两份字节、
# 强 ETag 一次备好（挂载期预热线程或首次请求），之后请求只做内存
# 命中与头判定。响应字节不变：根变体仍是旧口径（read_text 换行归一
# + <base href="/"> 注入后 utf-8 编码），/ui2/ 变体仍是文件原字节；
# gzip 只是同一字节的预压缩形态（mtime=0 确定性输出），带
# Content-Encoding 时外层 GZipMiddleware 不再二次压缩。
# ETag/304：强标签取内容 sha256；If-None-Match 命中当前标签才 304，
# 旧/过期标签（L06 门）一律 200 全量。Cache-Control 保持 no-store。
class _ShellEntry:
    __slots__ = ("key", "root_body", "root_gzip", "root_etag",
                 "raw_body", "raw_gzip", "raw_etag")

    def __init__(self, key, root_body: bytes, raw_body: bytes):
        self.key = key
        self.root_body = root_body
        self.root_gzip = gzip.compress(root_body, compresslevel=9, mtime=0)
        self.root_etag = '"' + hashlib.sha256(root_body).hexdigest() + '"'
        self.raw_body = raw_body
        self.raw_gzip = gzip.compress(raw_body, compresslevel=9, mtime=0)
        self.raw_etag = '"' + hashlib.sha256(raw_body).hexdigest() + '"'


_shell_entries: dict = {}
_shell_entries_lock = threading.Lock()


def _shell_entry(shell_path: Path) -> _ShellEntry:
    """取壳缓存条目；文件 (mtime_ns, size) 变了自动重建。

    构建在锁内单飞：预热线程与首请求并发时只建一次。stat 是唯一
    每请求文件系统动作（微秒级），读盘/正则/压缩只在变更时发生。
    """
    stat = shell_path.stat()
    key = (stat.st_mtime_ns, stat.st_size)
    cache_key = str(shell_path)
    entry = _shell_entries.get(cache_key)
    if entry is not None and entry.key == key:
        return entry
    with _shell_entries_lock:
        entry = _shell_entries.get(cache_key)
        if entry is not None and entry.key == key:
            return entry
        raw_body = shell_path.read_bytes()
        # 根变体逐字复刻旧 _serve_ui2_shell：read_text 的通用换行
        # 归一（\r\n/\r -> \n）+ base 注入 + utf-8 编码，响应字节
        # 与改前一致；/ui2/ 变体保持 StaticFiles 的文件原字节。
        html = raw_body.decode("utf-8").replace("\r\n", "\n").replace(
            "\r", "\n")
        if "<base " not in html:
            html = re.sub(
                r"(<head[^>]*>)",
                r'\1<base href="/">',
                html,
                count=1,
                flags=re.IGNORECASE,
            )
        entry = _ShellEntry(key, html.encode("utf-8"), raw_body)
        _shell_entries[cache_key] = entry
        return entry


def _accepts_gzip(accept_encoding: str) -> bool:
    """Accept-Encoding 是否接受 gzip（q=0 或 q 解析不出均视为不接受）。"""
    for part in (accept_encoding or "").split(","):
        token, _, params = part.strip().partition(";")
        if token.strip().lower() != "gzip":
            continue
        for param in params.split(";"):
            name, _, value = param.strip().partition("=")
            if name.strip().lower() == "q":
                try:
                    return float(value) > 0
                except ValueError:
                    # q 解析不出不能假定接受 gzip：回 identity 恒可解码，
                    # 假定接受会把压缩壳发给可能解不了的客户端。
                    return False
        return True
    return False


def _if_none_match_matches(header: str, etag: str) -> bool:
    """If-None-Match 是否命中当前强 ETag（弱比较，RFC 9110）。

    只认当前标签与 ``*``：旧/过期标签不命中，调用方回 200 全量
    （L06 旧 ETag 门）。
    """
    for part in (header or "").split(","):
        candidate = part.strip()
        if candidate.startswith("W/"):
            candidate = candidate[2:].strip()
        if candidate == "*" or candidate == etag:
            return True
    return False


def _shell_response(headers, shell_path: Path, *, root: bool):
    """从预压缩缓存回壳响应：304 / gzip / identity 三路。

    ``headers`` 是大小写不敏感的映射（Request.headers 或
    starlette Headers(scope=...)）。Cache-Control 恒 no-store
    （与改前一致），Vary: Accept-Encoding 标明变体维度。
    """
    entry = _shell_entry(shell_path)
    if root:
        body, compressed, etag = (
            entry.root_body, entry.root_gzip, entry.root_etag)
    else:
        body, compressed, etag = (
            entry.raw_body, entry.raw_gzip, entry.raw_etag)
    base_headers = {
        "Cache-Control": "no-store",
        "ETag": etag,
        "Vary": "Accept-Encoding",
    }
    if _if_none_match_matches(headers.get("if-none-match") or "", etag):
        response = Response(status_code=304, headers=base_headers)
        # 304 不带 Content-Length（RFC 9110：除非等于 200 时长度）。
        if "content-length" in response.headers:
            del response.headers["content-length"]
        return response
    if _accepts_gzip(headers.get("accept-encoding") or ""):
        return Response(
            content=compressed,
            media_type="text/html",
            headers={**base_headers, "Content-Encoding": "gzip"},
        )
    return Response(
        content=body, media_type="text/html", headers=base_headers)


#: UI/UX 2.0 工作台目录环境覆盖（安装版可指向打包内目录）。
UI2_DIR_ENV = "JARVIS_UI2_DIR"

#: 已移除的回滚 env 名。只保留名字供观察核销残留部署，绝不生效：
#: 根入口恒为 ui2（ui2 缺失时的旧包兜底是缺失回落，不是回滚开关）。
DEFAULT_ENTRY_ENV = "JARVIS_DEFAULT_ENTRY"


def rollback_env_configured() -> bool:
    """残留部署是否仍设回滚 env（只记录，不生效）。"""
    return (os.environ.get(DEFAULT_ENTRY_ENV) or "").strip().lower() == "console"


def resolve_default_entry() -> str:
    """返回默认入口，恒 ``"ui2"``（回滚 env 已移除）。

    残留 ``JARVIS_DEFAULT_ENTRY=console`` 不静默吞掉：记警告并按
    ui2 处理，观察读数 ``rollback_env_configured`` 同步可见，删除批
    据此核销仍在设该 env 的部署。无法识别的值同理警告。
    """
    raw = (os.environ.get(DEFAULT_ENTRY_ENV) or "").strip().lower()
    if raw == "console":
        logger.warning(
            "%s=console 回滚开关已移除——根入口保持 ui2，"
            "请从部署配置删除该 env",
            DEFAULT_ENTRY_ENV,
        )
    elif raw not in ("", "ui2"):
        logger.warning(
            "%s=%r 无法识别（回滚开关已移除）——默认入口按 ui2 处理",
            DEFAULT_ENTRY_ENV,
            raw,
        )
    return "ui2"


def resolve_ui2_dir(override: Optional[Path] = None) -> Optional[Path]:
    """返回可用的 ui2 工作台目录，无可用目录时 ``None``（不记日志）。

    顺序：显式 ``override`` 参数 → ``JARVIS_UI2_DIR`` 环境变量 → 仓库根
    ``ui2-workbench/``。与 :func:`resolve_console_dist` 同规矩：显式配置
    指向坏目录时拒绝并返回 ``None``，绝不悄悄改用别处。是否记日志由
    调用方决定（``/ui2`` 挂载与默认入口回落各记各的，不重复刷屏）。
    """
    if override is not None:
        candidate = Path(override)
    else:
        configured = (os.environ.get(UI2_DIR_ENV) or "").strip()
        candidate = (
            Path(configured).expanduser()
            if configured
            else Path(__file__).resolve().parents[2] / "ui2-workbench"
        )
    return candidate if (candidate / "index.html").is_file() else None


class _Ui2StaticFiles(StaticFiles):
    """ui2 静态服务：PWA 外壳文件不可强缓存，SW 作用域放行 ``/ui2/``。

    ``/ui2`` 挂载与根默认入口回落共用同一套头，保证两个入口拿到的
    ``sw.js`` / manifest / 外壳缓存策略一致。
    """

    async def get_response(self, path, scope):
        name = str(path or "").rsplit("/", 1)[-1]
        if str(path or "") in ("index.html", "", ".") \
                and str(scope.get("method") or "").upper() \
                in ("GET", "HEAD"):
            # 壳本体走预压缩缓存（CB3）：与根入口同 ETag/304 口径，
            # 不再每请求读盘+外层现压；其余静态文件仍走 StaticFiles。
            from starlette.datastructures import Headers

            directory = getattr(self, "directory", None)
            if directory is not None:
                return _shell_response(
                    Headers(scope=scope),
                    Path(directory) / "index.html",
                    root=False,
                )
        response = await super().get_response(path, scope)
        name = str(path or "").rsplit("/", 1)[-1]
        if name in ("index.html", "", "."):
            # 入口外壳与根入口同口径 no-store：升级后绝不回放旧资产清单
            # （cache_control_for 对 index.html 亦为 no-store）。
            response.headers["Cache-Control"] = "no-store"
        elif name in ("sw.js", "manifest.webmanifest", "rig-engine.js"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        if name == "sw.js":
            response.headers["Service-Worker-Allowed"] = "/ui2/"
        return response


def _register_manifest_mime() -> None:
    """manifest 须 ``application/manifest+json``，否则浏览器直接忽略。"""
    import mimetypes

    mimetypes.add_type("application/manifest+json", ".webmanifest")


#: 删除门最短观察窗（秒）：满窗 + 旧包在位 + 双归零才 ready。
#: 离线未知不算零——旧包缺席/未挂载时零命中只是没在观察，
#: 绝不构成可删证据（patch-zero s1 步1 落定方案）。
LEGACY_OBSERVATION_MIN_WINDOW_S = 30 * 24 * 3600

#: 观察账本持久化（B5 分片C，2026-12-23）：此前计数与观察窗只活在
#: 进程内存，重启即清零重计——30 天窗永远攒不满、重启前命中被遗忘，
#: 双归零证据结构性不可达。账本落盘后跨重启续计；显式文件 env 优先，
#: 否则 JARVIS_DATA_DIR 下固定名；两者皆无则仅内存，删除门如实
#: 报 observation_not_persisted，绝不以内存零命中冒充可删证据。
OBSERVATION_FILE_ENV = "JARVIS_LEGACY_CONSOLE_OBSERVATION_FILE"
_OBSERVATION_LEDGER_NAME = "legacy-console-observation.json"
_ledger_lock = threading.Lock()


def _observation_ledger_path() -> Optional[Path]:
    explicit = (os.environ.get(OBSERVATION_FILE_ENV) or "").strip()
    if explicit:
        return Path(explicit).expanduser()
    data_dir = (os.environ.get("JARVIS_DATA_DIR") or "").strip()
    if data_dir:
        return Path(data_dir).expanduser() / _OBSERVATION_LEDGER_NAME
    return None


def _load_observation_ledger(path: Path):
    """读账本：返回 (dict|None, error|None)。缺席=(None,None)；
    损坏/形态不对=(None, 原因)，调用方 fail-closed 不读作零。"""
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, None
    except OSError as exc:
        return None, f"unreadable:{exc.__class__.__name__}"
    try:
        data = json.loads(raw)
    except ValueError:
        return None, "unreadable:invalid_json"
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        return None, "unreadable:schema"
    for key in ("prefix_hits", "root_fallback_hits",
                "internal_hits", "external_hits"):
        if not isinstance(data.get(key), int) or data[key] < 0:
            return None, "unreadable:counters"
    if not isinstance(data.get("observation_started_at"), (int, float)):
        return None, "unreadable:started_at"
    if not isinstance(data.get("client_versions", {}), dict):
        return None, "unreadable:client_versions"
    return data, None


def _save_observation_ledger(app: FastAPI) -> None:
    """原子落账：写前重读合并（计数取大、起点取早）防多进程互覆
    丢命中；写失败记 ledger_error，删除门 fail-closed。"""
    state = app.state
    path = getattr(state, "legacy_console_observation_file", None)
    if not path:
        return
    path = Path(path)
    with _ledger_lock:
        existing, error = _load_observation_ledger(path)
        if error is not None:
            state.legacy_console_ledger_error = error
            return
        existing = existing or {}
        buckets = dict(existing.get("client_versions") or {})
        for version, count in dict(
                getattr(state, "legacy_console_client_versions", {})
                or {}).items():
            buckets[version] = max(int(buckets.get(version, 0) or 0),
                                   int(count or 0))
        started_candidates = [
            float(v) for v in (
                existing.get("observation_started_at"),
                getattr(state, "legacy_console_observation_started_at",
                        None))
            if isinstance(v, (int, float))]
        last_at = getattr(state, "legacy_console_last_hit_at", None)
        if not isinstance(last_at, (int, float)) or (
                isinstance(existing.get("last_hit_at"), (int, float))
                and existing["last_hit_at"] > last_at):
            last = {k: existing.get(k) for k in (
                "last_hit_at", "last_hit_surface", "last_hit_method",
                "last_hit_path", "last_client_version")}
        else:
            last = {
                "last_hit_at": last_at,
                "last_hit_surface": getattr(
                    state, "legacy_console_last_hit_surface", None),
                "last_hit_method": getattr(
                    state, "legacy_console_last_hit_method", None),
                "last_hit_path": getattr(
                    state, "legacy_console_last_hit_path", None),
                "last_client_version": getattr(
                    state, "legacy_console_last_client_version", None),
            }
        payload = {
            "schema_version": 1,
            "observation_started_at": (
                min(started_candidates) if started_candidates
                else time.time()),
            "prefix_hits": max(
                int(existing.get("prefix_hits", 0) or 0),
                int(getattr(state, "legacy_console_hits", 0) or 0)),
            "root_fallback_hits": max(
                int(existing.get("root_fallback_hits", 0) or 0),
                int(getattr(state, "legacy_console_root_hits", 0) or 0)),
            "internal_hits": max(
                int(existing.get("internal_hits", 0) or 0),
                int(getattr(state, "legacy_console_internal_hits", 0)
                    or 0)),
            "external_hits": max(
                int(existing.get("external_hits", 0) or 0),
                int(getattr(state, "legacy_console_external_hits", 0)
                    or 0)),
            "client_versions": buckets,
            **last,
        }
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + f".tmp{os.getpid()}")
            tmp.write_text(json.dumps(payload, ensure_ascii=False),
                           encoding="utf-8")
            os.replace(tmp, path)
        except OSError as exc:
            state.legacy_console_ledger_error = (
                f"unwritable:{exc.__class__.__name__}")
            logger.warning("旧入口观察账本落盘失败（删除门 fail-closed）",
                           exc_info=True)
            return
        state.legacy_console_ledger_error = None


_CLIENT_VERSION_RE = re.compile(r"(?:Jarvis|jarvis)[ /]([0-9]+(?:\.[0-9]+){1,3})")
_VERSION_VALUE_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){1,3}$")
_MAX_CLIENT_VERSION_BUCKETS = 32
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


def _client_version(request: Request) -> str:
    """客户端版本分桶：显式头优先，其次 UA 中的 Jarvis/x.y，余 unknown。"""
    for header in ("x-jarvis-client-version", "x-client-version"):
        raw = (request.headers.get(header) or "").strip()
        if _VERSION_VALUE_RE.match(raw):
            return raw
    match = _CLIENT_VERSION_RE.search(request.headers.get("user-agent") or "")
    return match.group(1) if match else "unknown"


def _is_internal_hit(request: Request) -> bool:
    """内部引用判定：回环客户端、内部头、或同源旧面 referer。

    外部客户端直达旧入口与内部页面/脚本引用旧入口处置不同
    （前者等客户端升级，后者改内部引用），观察必须分开计数。
    """
    if (request.headers.get("x-jarvis-internal") or "").strip() == "1":
        return True
    host = getattr(getattr(request, "client", None), "host", "") or ""
    if host in _LOOPBACK_HOSTS:
        return True
    referer = request.headers.get("referer") or ""
    return "/console" in referer or referer.rstrip("/").endswith("/ui2")


def legacy_console_observation(app: FastAPI) -> dict:
    """console 退役观察核销读数（步2 删除门唯一读法，全路径）。

    调用次数：``prefix_hits``（``/console/*``，含非 GET）+
    ``root_fallback_hits``（根路径旧资产供数）= ``total_hits``；
    内部/外部引用分计 ``internal_hits``/``external_hits``；
    ``client_versions`` 按客户端版本分桶；最后调用落
    ``last_hit_at``/``last_hit_surface``/``last_hit_method``/
    ``last_hit_path``/``last_client_version``。
    ``configured_entry`` 恒 ui2（回滚 env 已移除），残留部署看
    ``rollback_env_configured``；``default_entry`` 是实际生效入口
    （ui2 缺失回落旧包时为 console，与回滚开关无关）。
    ``legacy_bundle_present`` 区分「旧包在位无人访问」与「旧包
    缺席、根回落不可能发生」；后者 ``offline_unknown=True``，
    双归零不证明无人依赖旧入口。``console_dist_configured`` 记录
    挂载时 ``JARVIS_CONSOLE_DIST`` 是否显式配置（只记布尔）。
    ``observation_started_at`` 是本进程观察窗起点（首次挂载落定、
    重挂载不重置）；``deletion_gate`` 综合判定：未挂载/旧包缺席
    = ``unknown_offline``（离线未知不算零）、有命中 =
    ``blocked_hits``、观察窗不足 = ``blocked_window``、满窗在位
    双归零才 ``ready``。Hughes 裁定不等归零是门外裁量，不在此
    读数内冒充 ready。
    """
    state = getattr(app, "state", None)
    prefix_hits = int(getattr(state, "legacy_console_hits", 0) or 0)
    root_hits = int(getattr(state, "legacy_console_root_hits", 0) or 0)
    total_hits = prefix_hits + root_hits
    bundle_present = bool(getattr(state, "legacy_bundle_present", False))
    started_at = getattr(
        state, "legacy_console_observation_started_at", None)
    # 整秒：双读者（startup/api-usage）同源读数须可逐字相等核销，
    # 浮点抖动会让同一真相读出两个值。
    window_s = (
        int(max(0.0, time.time() - float(started_at)))
        if started_at is not None else None
    )
    ledger_file = getattr(state, "legacy_console_observation_file", None)
    ledger_error = getattr(state, "legacy_console_ledger_error", None)
    persisted = bool(
        ledger_file and not ledger_error
        and Path(str(ledger_file)).is_file())
    offline_unknown = started_at is None or not bundle_present
    reasons: list = []
    if started_at is None:
        status = "unknown_offline"
        reasons.append("observation_not_mounted")
    elif not bundle_present:
        status = "unknown_offline"
        reasons.append("legacy_bundle_absent_offline_unknown_not_zero")
    elif ledger_error:
        # 账本损坏/不可写：历史命中不可知，绝不读作零。
        status = "unknown_offline"
        reasons.append("observation_ledger_unreadable")
        reasons.append(str(ledger_error))
    elif total_hits > 0:
        status = "blocked_hits"
        reasons.append(f"legacy_hits={total_hits}")
    elif window_s is None or window_s < LEGACY_OBSERVATION_MIN_WINDOW_S:
        status = "blocked_window"
        reasons.append("observation_window_below_minimum")
    elif not persisted:
        # 内存零命中不是持久证据：重启即遗忘命中。
        status = "blocked_unpersisted"
        reasons.append("observation_not_persisted")
    else:
        status = "ready"
    if not persisted and not ledger_error \
            and status not in ("blocked_unpersisted",):
        reasons.append("observation_not_persisted")
    if bool(getattr(state, "rollback_env_configured", False)):
        reasons.append("rollback_env_still_configured_ignored")
    return {
        "prefix_hits": prefix_hits,
        "root_fallback_hits": root_hits,
        "total_hits": total_hits,
        "internal_hits": int(
            getattr(state, "legacy_console_internal_hits", 0) or 0),
        "external_hits": int(
            getattr(state, "legacy_console_external_hits", 0) or 0),
        "client_versions": dict(
            getattr(state, "legacy_console_client_versions", {}) or {}),
        "last_hit_at": getattr(state, "legacy_console_last_hit_at", None),
        "last_hit_surface": getattr(
            state, "legacy_console_last_hit_surface", None),
        "last_hit_method": getattr(
            state, "legacy_console_last_hit_method", None),
        "last_hit_path": getattr(
            state, "legacy_console_last_hit_path", None),
        "last_client_version": getattr(
            state, "legacy_console_last_client_version", None),
        "default_entry": getattr(state, "default_entry", None),
        "configured_entry": getattr(
            state, "configured_default_entry", None),
        "rollback_env_configured": bool(
            getattr(state, "rollback_env_configured", False)),
        "legacy_bundle_present": bundle_present,
        "console_dist_configured": bool(
            getattr(state, "console_dist_configured", False)),
        "observation_started_at": started_at,
        "observation_window_s": window_s,
        "observation_persisted": persisted,
        "observation_ledger_error": ledger_error,
        "offline_unknown": offline_unknown,
        "deletion_gate": {
            "ready": status == "ready",
            "status": status,
            "reasons": reasons,
            "min_window_s": LEGACY_OBSERVATION_MIN_WINDOW_S,
        },
    }


def mount_console(
    app: FastAPI,
    dist: Optional[Path] = None,
    ui2_dir: Optional[Path] = None,
) -> Optional[str]:
    """Install the default-entry fallback on ``app``.

    Returns the directory serving the root entry, or ``None`` when neither
    bundle exists (API-only, with the Chinese hint on navigation).

    Self-sufficient by design: the fallback is registered on ``app`` here, and it
    chains to whatever ``StarletteHTTPException`` handler was already present
    (``main.py``'s sanitiser on the real gateway, FastAPI's default on a bare
    ``FastAPI()``). Callers no longer have to remember to re-dispatch through
    ``app.state.console_fallback`` -- that hidden requirement is what made a
    directly-mounted app serve nothing.

    Unlike a catch-all route this needs no ordering guarantee, so it is safe to
    call before other routers are added.

    Default entry (see module contract): ui2 first, legacy console assets
    second, unknown paths to the ui2 shell; ``/console/*`` always the legacy
    bundle. The rollback env was removed and never rolls the root back.
    A missing ui2 bundle falls back to the legacy bundle with a warning
    -- the swap is logged, never silent.
    """
    entry = resolve_default_entry()
    if dist is not None:
        # 显式 dist 同样校验：指向不存在/无入口页的目录时拒绝并走回落，
        # 而不是让 StaticFiles 构造期抛错拖垮启动。
        resolved = dist if _has_entry_page(dist) else None
        if resolved is None:
            logger.warning(
                "显式 console 目录 %s 不可用（不存在或无 index.html）——"
                "按旧 console 缺失处理",
                dist,
            )
    else:
        resolved = resolve_console_dist()
    console_static = (
        StaticFiles(directory=str(resolved), html=True)
        if resolved is not None
        else None
    )
    # 根入口恒 ui2（回滚 env 已移除）；ui2 缺失时旧 console 兜底
    # 根路径并计数（缺失回落，不是回滚开关），保证仍有界面。
    ui2_resolved = resolve_ui2_dir(ui2_dir)
    ui2_static = (
        _Ui2StaticFiles(directory=str(ui2_resolved), html=True)
        if ui2_resolved is not None
        else None
    )
    if entry == "ui2" and ui2_static is None and console_static is not None:
        logger.warning(
            "默认入口为 ui2 但未找到 UI/UX 2.0 工作台（已检查 %s）——"
            "诚实回落旧 console 服务根路径；可用 %s 指向含 index.html "
            "的目录后重启",
            ui2_dir
            or os.environ.get(UI2_DIR_ENV)
            or Path(__file__).resolve().parents[2] / "ui2-workbench",
            UI2_DIR_ENV,
        )
    if console_static is None and ui2_static is None:
        logger.warning(
            "未找到旧 console 构建产物（已检查 %s）且未找到 ui2 工作台——"
            "网关仅提供 API；浏览器访问非 API 路径会收到中文提示。"
            "可用 %s / %s 指向含 index.html 的目录后重启",
            os.environ.get(CONSOLE_DIST_ENV) or DEFAULT_CONSOLE_DIST,
            CONSOLE_DIST_ENV,
            UI2_DIR_ENV,
        )
    _register_manifest_mime()

    # 根/未知路径候选顺序恒 ui2 优先、旧 console 资产其次（计数），
    # 外壳取第一个可用候选；无回滚模式。
    root_candidates = [
        ("ui2", ui2_static, ui2_resolved),
        ("console", console_static, resolved),
    ]
    root_candidates = [c for c in root_candidates if c[1] is not None]
    root_dir = root_candidates[0][2] if root_candidates else None

    def _not_built():
        """两套界面都缺失（或显式 /console/ 而旧包缺失）时的中文 404。"""
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "CONSOLE_NOT_BUILT",
                    "message": (
                        "界面构建产物不存在：请用 JARVIS_UI2_DIR 指向含 "
                        "index.html 的 ui2 工作台目录后重启网关。"
                    ),
                }
            },
        )

    def _asset_missing(path: str, method: str):
        """缺失静态资源真 404：绝不用外壳顶上（白屏而日志全绿的故障 6）。"""
        logger.warning(
            'evt=console.asset.missing path=%s method=%s action="缺少'
            '构建产物：重新部署 ui2 工作台（或检查 JARVIS_UI2_DIR）"',
            path,
            method,
        )
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "CONSOLE_ASSET_NOT_FOUND",
                    "message": f"静态资源不存在：{path}",
                }
            },
        )

    def _serve_ui2_shell(request: Request):
        """根入口的 ui2 外壳：注入 ``<base href="/">`` 后返回。

        ui2 外壳用相对引用（``rig/rig-engine.js``、
        ``rig/assets/...``），在 ``/ui2/`` 下靠挂载前缀解析；搬到根
        入口后，单段未知路径（如 ``/approvals``）相对解析仍落根，
        但深层未知路径（``/a/b``）会解析到 ``/a/rig/...`` 而断。
        服务端注入 base 把相对引用钉回根，不改 ``index.html`` 本体
        （``/ui2`` 别名与单文件版不受影响）。外壳一律 ``no-store``：
        升级后必须拿到新外壳，旧外壳会引用旧资产清单。

        CB3：走模块级预压缩缓存（挂载期预热线程已备好 identity/
        gzip/ETag），请求路径只剩 stat 失效检查与内存命中，不再
        在事件循环上读盘、正则、编码、现压 1.8MB 壳。
        """
        _mark_first_screen(request)
        return _shell_response(
            request.headers, ui2_resolved / "index.html", root=True)

    async def _try_serve(static, rel: str, request: Request, cache_path: str):
        """从一个候选目录服务 ``rel``；缺失返回 ``None`` 交给下一候选。"""
        try:
            response = await static.get_response(rel, request.scope)
        except StarletteHTTPException as inner:
            if inner.status_code != 404:
                raise
            return None
        _mark_first_screen(request)
        return _apply_cache_control(response, cache_path)

    def _record_legacy_hit(surface: str, request: Request) -> None:
        """旧入口命中唯一计数点（退役观察全路径）。

        分面计数（prefix/root_fallback）+ 内部/外部引用 + 客户端
        版本分桶 + 最后调用，全部在此落账，三条命中路径（旧前缀
        GET、旧前缀非 GET、根回落）无一绕过；进程内只警告一次。
        """
        state = app.state
        if surface == "prefix":
            state.legacy_console_hits = int(
                getattr(state, "legacy_console_hits", 0) or 0) + 1
        else:
            state.legacy_console_root_hits = int(
                getattr(state, "legacy_console_root_hits", 0) or 0) + 1
        if _is_internal_hit(request):
            state.legacy_console_internal_hits = int(
                getattr(state, "legacy_console_internal_hits", 0) or 0) + 1
        else:
            state.legacy_console_external_hits = int(
                getattr(state, "legacy_console_external_hits", 0) or 0) + 1
        version = _client_version(request)
        buckets = dict(
            getattr(state, "legacy_console_client_versions", {}) or {})
        if version not in buckets and len(buckets) >= _MAX_CLIENT_VERSION_BUCKETS:
            version = "other"
        buckets[version] = int(buckets.get(version, 0) or 0) + 1
        state.legacy_console_client_versions = buckets
        state.legacy_console_last_hit_at = time.time()
        state.legacy_console_last_hit_surface = surface
        state.legacy_console_last_hit_method = str(
            request.scope.get("method") or "").upper()
        state.legacy_console_last_hit_path = str(
            request.scope.get("path") or "")
        state.legacy_console_last_client_version = version
        total = int(getattr(state, "legacy_console_hits", 0) or 0) + int(
            getattr(state, "legacy_console_root_hits", 0) or 0)
        _save_observation_ledger(app)
        if total == 1:
            logger.warning(
                "旧 console 入口被访问（退役观察计数开始，surface=%s）；"
                "ui2 是唯一前端权威，默认入口在根路径",
                surface,
            )

    async def console_fallback(request: Request, exc: StarletteHTTPException):
        """仅接管"浏览器导航的 404"；其余返回 ``None`` 交给下一个处理器。

        没有构建产物时返回一条明确的**中文** 404（``CONSOLE_NOT_BUILT`` 与构建
        命令），而不是让浏览器只看到一句 ``Not Found``。有产物时按默认入口
        候选顺序解析静态文件（ui2 优先、旧 console 资产其次；``/console/*``
        恒为旧包），未知路径回落默认入口外壳；缺失的静态资源仍返回真 404，
        绝不用外壳顶上（否则浏览器把 HTML 当 JS 解析，白屏而日志仍是 200）。
        """
        path = str(request.scope.get("path") or "")
        method = str(request.scope.get("method") or "").upper()
        # 动态路由观察盲区（patch3 分片1）：非 GET/HEAD 命中旧前缀
        # 同样证明仍有客户端指着旧入口，删除门双归零不得漏计；
        # 计数后仍返回 None 保 JSON 404，不拿外壳顶 API 写请求。
        _rel_early = path.lstrip("/")
        if exc.status_code == 404 and method not in ("GET", "HEAD") \
                and (_rel_early == "console"
                     or _rel_early.startswith("console/")):
            _record_legacy_hit("prefix", request)
            return None
        # Only a browser navigation is a client-side route. A non-GET/HEAD
        # request under an unknown path is an API call that missed, and must
        # keep its JSON 404 -- handing it an HTML page would be the same class
        # of bug as the root mount.
        if exc.status_code != 404 or method not in ("GET", "HEAD") \
                or _is_reserved(path):
            return None
        if _ABSOLUTE_URI_RE.match(path):
            # 畸形请求行不是控制台路由：``StaticFiles`` 会把 ``http://...`` 当成
            # 本地路径去 stat，Windows 上路径里的 ``:`` 直接抛
            # ``OSError [WinError 123]``，最终变成 500 噪音。明确 400，既不进
            # 文件系统查找，也不把客户端错误记成服务端故障。
            return JSONResponse(
                status_code=400,
                content={
                    "detail": {
                        "code": "INVALID_REQUEST_TARGET",
                        "message": "不接受的绝对 URI 请求目标：请求行必须是相对路径。",
                    }
                },
            )
        rel = path.lstrip("/")
        # /console/* 永远是旧驾驶舱（默认入口切 ui2 后它的保留前缀）。
        # 显式点名旧包而旧包缺失时诚实 404 提示，不拿 ui2 外壳冒充。
        # 退役观察（docs/console-retirement-20261219.md）：旧前缀命中计数
        # 落 app.state.legacy_console_hits，进程内只警告一次——删除批以
        # 观察归零为门，不靠猜测无人再用旧入口。
        if rel == "console" or rel.startswith("console/"):
            _record_legacy_hit("prefix", request)
            if console_static is None:
                return _not_built()
            sub = rel[len("console"):].lstrip("/") or "index.html"
            served = await _try_serve(console_static, sub, request, sub)
            if served is not None:
                return served
            if _looks_like_asset(path):
                return _asset_missing(path, method)
            # 旧 console 的客户端路由（hash 路由为主，深链兜底同根入口）。
            return await _try_serve(
                console_static, "index.html", request, "index.html"
            )
        # 根 SW 注销策略（十查·Worker 定版）：旧 console 包缺失
        # （删树批状态）时，根 /sw.js 供自注销脚本——旧注册（scope /）
        # 更新检查拿到它即清 jarvis-shell-/jarvis-asset- 旧缓存并
        # unregister，不再回放旧外壳；ui2 SW 在 /ui2/sw.js（scope
        # /ui2/）独立注册，不受影响。旧包在位时行为不变。
        if rel == "sw.js" and console_static is None:
            return Response(
                content=(
                    "self.addEventListener('install',function(e){"
                    "self.skipWaiting();});"
                    "self.addEventListener('activate',function(e){"
                    "e.waitUntil(caches.keys().then(function(keys){"
                    "return Promise.all(keys.filter(function(k){"
                    "return k.indexOf('jarvis-shell-')===0||"
                    "k.indexOf('jarvis-asset-')===0;})"
                    ".map(function(k){return caches.delete(k);}));})"
                    ".then(function(){return self.registration"
                    ".unregister();}));});"
                ),
                media_type="application/javascript",
                headers={"Cache-Control": "no-cache, must-revalidate"},
            )
        if not root_candidates:
            return _not_built()
        # 根外壳本身：ui2 注入 base 后返回（见 _serve_ui2_shell）；
        # ui2 缺失回落时走旧 console 静态文件。
        if rel in ("", "index.html") and root_candidates[0][0] == "ui2":
            return _serve_ui2_shell(request)
        # 先 ui2 静态、再旧 console 资产（根回落计数）。
        for _name, static, _dir in root_candidates:
            served = await _try_serve(static, rel, request, path)
            if served is not None:
                if _name == "console":
                    _record_legacy_hit("root_fallback", request)
                return served
        # A missing static asset is NOT a client-side route. Returning the
        # shell here is what turned "build output incomplete" into a白屏
        # that looked like a healthy 200 in every access log.
        if _looks_like_asset(path):
            return _asset_missing(path, method)
        # Client-side route (e.g. /approvals): hand over the default-entry
        # shell and let the router resolve it. 入口 HTML 一律 no-store，
        # 保证升级后拿到的是新的资产引用清单。
        if root_candidates[0][0] == "ui2":
            return _serve_ui2_shell(request)
        # ui2 缺失回落深链外壳同样是旧包在根路径供数：
        # 此前这条路径不计数，观察双归零会漏掉深链流量（退役步2）。
        served = await _try_serve(
            root_candidates[0][1], "index.html", request, "index.html"
        )
        if served is not None:
            _record_legacy_hit("root_fallback", request)
        return served

    # 链住原有处理器：真实网关这里是 main.py 的结构化／脱敏处理器，裸 FastAPI
    # 这里是框架默认处理器。只“问一句”而不替换，脱敏与 JSON 形状因此完全不变。
    previous = app.exception_handlers.get(StarletteHTTPException)

    async def console_http_error_handler(
        request: Request, exc: StarletteHTTPException
    ):
        rendered = await console_fallback(request, exc)
        if rendered is not None:
            return rendered
        if previous is None:  # 理论上 FastAPI 总会提供默认处理器，这里只兜底
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=getattr(exc, "headers", None),
            )
        return await previous(request, exc)

    app.add_exception_handler(StarletteHTTPException, console_http_error_handler)

    # 退役观察计数核销面（步2）：计数进程内单调递增，删除门以
    # legacy_console_observation() 的 deletion_gate 为准（离线未知
    # 不算零）。双包都缺失时也必须初始化——否则「未挂载观察」与
    # 「观察归零」读数无从区分，/console/* 命中诚实 404 的计数也
    # 无处落。configured_entry 恒 ui2（回滚 env 已移除，残留看
    # rollback_env_configured），default_entry 为实际生效入口。
    app.state.legacy_console_hits = int(
        getattr(app.state, "legacy_console_hits", 0) or 0
    )
    app.state.legacy_console_root_hits = int(
        getattr(app.state, "legacy_console_root_hits", 0) or 0
    )
    app.state.legacy_console_internal_hits = int(
        getattr(app.state, "legacy_console_internal_hits", 0) or 0
    )
    app.state.legacy_console_external_hits = int(
        getattr(app.state, "legacy_console_external_hits", 0) or 0
    )
    if not isinstance(
        getattr(app.state, "legacy_console_client_versions", None), dict
    ):
        app.state.legacy_console_client_versions = {}
    app.state.rollback_env_configured = rollback_env_configured()
    # 观察窗起点与两计数同寿命：首次挂载落定，重挂载保留原起点，
    # 否则重挂载会把已观察时长清零、双归零证据被人为缩短。
    if getattr(app.state, "legacy_console_observation_started_at", None) is None:
        app.state.legacy_console_observation_started_at = time.time()
    # 持久账本续计（B5 分片C）：重启后计数/窗起点/分桶/最后命中
    # 从账本恢复（取大/取早合并）；账本损坏记 error、删除门
    # fail-closed，绝不把不可读读成零。无账本路径时仅内存。
    ledger_path = _observation_ledger_path()
    app.state.legacy_console_observation_file = (
        str(ledger_path) if ledger_path is not None else None)
    app.state.legacy_console_ledger_error = None
    if ledger_path is not None:
        ledger, ledger_error = _load_observation_ledger(ledger_path)
        if ledger_error is not None:
            app.state.legacy_console_ledger_error = ledger_error
            logger.warning(
                "旧入口观察账本不可读（%s），删除门 fail-closed",
                ledger_error)
        elif ledger is not None:
            app.state.legacy_console_hits = max(
                app.state.legacy_console_hits, ledger["prefix_hits"])
            app.state.legacy_console_root_hits = max(
                app.state.legacy_console_root_hits,
                ledger["root_fallback_hits"])
            app.state.legacy_console_internal_hits = max(
                app.state.legacy_console_internal_hits,
                ledger["internal_hits"])
            app.state.legacy_console_external_hits = max(
                app.state.legacy_console_external_hits,
                ledger["external_hits"])
            buckets = dict(ledger.get("client_versions") or {})
            for version, count in app.state.legacy_console_client_versions.items():
                buckets[version] = max(int(buckets.get(version, 0) or 0),
                                       int(count or 0))
            app.state.legacy_console_client_versions = buckets
            app.state.legacy_console_observation_started_at = min(
                float(app.state.legacy_console_observation_started_at),
                float(ledger["observation_started_at"]))
            if getattr(app.state, "legacy_console_last_hit_at", None) is None:
                app.state.legacy_console_last_hit_at = ledger.get(
                    "last_hit_at")
                app.state.legacy_console_last_hit_surface = ledger.get(
                    "last_hit_surface")
                app.state.legacy_console_last_hit_method = ledger.get(
                    "last_hit_method")
                app.state.legacy_console_last_hit_path = ledger.get(
                    "last_hit_path")
                app.state.legacy_console_last_client_version = ledger.get(
                    "last_client_version")
        if app.state.legacy_console_ledger_error is None:
            _save_observation_ledger(app)
    app.state.configured_default_entry = entry
    app.state.default_entry = (
        root_candidates[0][0] if root_candidates else None
    )
    app.state.legacy_bundle_present = resolved is not None
    app.state.console_dist_configured = bool(
        (os.environ.get(CONSOLE_DIST_ENV) or "").strip()
    )
    # 观察核销读法注册到 app.state（同 console_fallback 先例）：消费方
    # （startup 回环面）经 provider 读同一唯一读法，不必 import 本模块
    # ——否则退役观察面本身反增树外引用文件（第十二批片B 实测 +1）。
    app.state.legacy_console_observation_provider = (
        lambda: legacy_console_observation(app)
    )
    app.state.console_dist = str(resolved) if resolved is not None else None
    app.state.ui2_dir = (
        str(ui2_resolved) if ui2_resolved is not None else None
    )
    if root_candidates:
        app.state.console_fallback = console_fallback
        app.state.console_static_warm_thread = _warm_static_in_thread(
            (ui2_resolved / "index.html") if ui2_resolved is not None
            else None)
        # 诊断面：实际生效的默认入口与两套目录（回落时与配置意图不同，
        # 排障时以这里为准，不靠猜环境变量）。
        logger.info(
            "default entry %s installed (root from %s, legacy console at "
            "/console/ from %s)",
            root_candidates[0][0],
            root_dir,
            resolved,
        )
    return str(root_dir) if root_dir is not None else None


def mount_ui2_workbench(app: FastAPI) -> Optional[str]:
    """把 UI/UX 2.0 工作台（``ui2-workbench/``）同源挂到 ``/ui2``。

    W3 真联调实查：零账号本地会话（local-session）要求 Origin 端口与
    Host 端口一致，工作台跨端口静态托管必然 403
    LOCAL_SESSION_LOCAL_ONLY——工作台必须与网关同源。挂载只占
    ``/ui2`` 前缀，不遮蔽任何 API 路由；目录不存在时跳过（API-only
    部署行为不变），只记日志不拖垮启动。默认入口切 ui2 后 ``/ui2``
    仍是同一工作台的别名，行为不变。
    """
    candidate = resolve_ui2_dir()
    if candidate is None:
        logger.warning(
            "未找到 UI/UX 2.0 工作台（已检查 %s）——/ui2 不挂载；"
            "可用 %s 指向含 index.html 的目录后重启",
            os.environ.get(UI2_DIR_ENV)
            or Path(__file__).resolve().parents[2] / "ui2-workbench",
            UI2_DIR_ENV,
        )
        return None
    _register_manifest_mime()
    # CB3：/ui2/ 壳与根入口共用预压缩缓存，挂载期预热（与
    # mount_console 的预热单飞同一条目，不重复读盘/压缩）。
    _warm_static_in_thread(candidate / "index.html")
    app.mount(
        "/ui2",
        _Ui2StaticFiles(directory=str(candidate), html=True),
        name="ui2-workbench",
    )
    logger.info("ui2 workbench mounted at /ui2 from %s", candidate)
    return str(candidate)
