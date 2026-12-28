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
* **The only entry is the UI/UX 2.0 workbench.** ``/`` and unknown
  non-API ``GET``/``HEAD`` paths serve the ui2 shell/assets; ``/ui2``
  stays as the workbench alias (mounted separately). The legacy console
  tree and its ``/console/*`` prefix were removed 2026-12-24 (Hughes
  ruling): that prefix now answers an honest JSON 404, and root
  ``/sw.js`` serves a self-unregistering script so browsers holding the
  old service worker drop its caches instead of replaying the old shell.
  A missing ui2 bundle is API-only with the Chinese hint, never a
  silent swap to another UI.
"""
from __future__ import annotations

from pathlib import Path
import gzip
import hashlib
import logging
import os
import re
import threading
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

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
    """True when ``path`` addresses the API rather than a console route.

    gateway-check-e: garbage shapes read reserved (fail closed,
    never the SPA shell) and the head compares case-insensitively
    -- ``/V1/...`` is an API typo, not a client-side route.
    """
    from ..common.gateway_value import console_text

    text = console_text(path)
    if text is None:
        return True
    head = text.strip("/").split("/", 1)[0].lower()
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
    from ..common.gateway_value import console_text

    text = console_text(path)
    if text is None:
        return False
    clean = text.split("?", 1)[0].split("#", 1)[0].lower()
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
    from ..common.gateway_value import console_text

    rel = (console_text(path) or "").lstrip("/").split("?", 1)[0]
    if not rel or rel.endswith("/"):
        rel += "index.html"
    if _HASHED_ASSET_RE.match(rel):
        return f"public, max-age={_IMMUTABLE_MAX_AGE}, immutable"
    if rel.lower() == "index.html":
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
    try:
        handler = getattr(getattr(app, "state", None),
                          "console_fallback", None)
        name = getattr(handler, "__name__", "")
    except Exception:  # noqa: BLE001 - evil state reads not installed
        return False
    return callable(handler) and type(name) is str \
        and name == FALLBACK_HANDLER_NAME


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
    try:
        app = getattr(request, "app", None)
        event = getattr(app.state, "first_screen_served", None) \
            if app is not None else None
        setter = getattr(event, "set", None)
        if callable(setter):
            setter()
    except Exception:  # noqa: BLE001 - warmup signal must never 500
        pass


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
    if type(shell_path) not in (Path,) and \
            type(shell_path).__name__ not in ("PosixPath", "WindowsPath"):
        raise TypeError("shell path must be a Path")
    stat = shell_path.stat()
    if stat.st_size > 32 * 1024 * 1024:
        raise ValueError("shell file too large")
    key = (stat.st_mtime_ns, stat.st_size)
    cache_key = str(shell_path)
    entry = _shell_entries.get(cache_key)
    if entry is not None and entry.key == key:
        return entry
    with _shell_entries_lock:
        entry = _shell_entries.get(cache_key)
        if entry is not None and entry.key == key:
            return entry
        with shell_path.open("rb") as fh:
            raw_body = fh.read(32 * 1024 * 1024 + 1)
        if len(raw_body) > 32 * 1024 * 1024:
            raise ValueError("shell file too large")
        # 根变体逐字复刻旧 _serve_ui2_shell：read_text 的通用换行
        # 归一（\r\n/\r -> \n）+ base 注入 + utf-8 编码，响应字节
        # 与改前一致；/ui2/ 变体保持 StaticFiles 的文件原字节。
        try:
            decoded = raw_body.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("shell file is not utf-8") from None
        html = decoded.replace("\r\n", "\n").replace(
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
        if len(_shell_entries) >= 8:
            _shell_entries.clear()
        _shell_entries[cache_key] = entry
        return entry


def _accepts_gzip(accept_encoding: str) -> bool:
    """Accept-Encoding 是否接受 gzip（q=0 或 q 解析不出均视为不接受）。"""
    from ..common.gateway_value import console_text

    judged = console_text(accept_encoding)
    if judged is None:
        return False
    for part in judged.split(","):
        token, _, params = part.strip().partition(";")
        if token.strip().lower() != "gzip":
            continue
        for param in params.split(";"):
            name, _, value = param.strip().partition("=")
            if name.strip().lower() == "q":
                try:
                    q = float(value)
                except ValueError:
                    # q 解析不出不能假定接受 gzip：回 identity 恒可解码，
                    # 假定接受会把压缩壳发给可能解不了的客户端。
                    return False
                # q 须 [0,1] 有限值：inf/nan/>1 畸形权重同按不接受。
                if q != q or q in (float("inf"), float("-inf")) \
                        or q < 0 or q > 1:
                    return False
                return q > 0
        return True
    return False


def _if_none_match_matches(header: str, etag: str) -> bool:
    """If-None-Match 是否命中当前强 ETag（弱比较，RFC 9110）。

    只认当前标签与 ``*``：旧/过期标签不命中，调用方回 200 全量
    （L06 旧 ETag 门）。
    """
    from ..common.gateway_value import console_text

    if console_text(header) is None or console_text(etag) is None \
            or not etag:
        return False
    for part in header.split(","):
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

    def _header(name):
        try:
            value = headers.get(name)
        except Exception:  # noqa: BLE001 - evil headers read absent
            return ""
        from ..common.gateway_value import console_text

        return console_text(value) or ""

    if _if_none_match_matches(_header("if-none-match"), etag):
        response = Response(status_code=304, headers=base_headers)
        # 304 不带 Content-Length（RFC 9110：除非等于 200 时长度）。
        if "content-length" in response.headers:
            del response.headers["content-length"]
        return response
    if _accepts_gzip(_header("accept-encoding")):
        return Response(
            content=compressed,
            media_type="text/html",
            headers={**base_headers, "Content-Encoding": "gzip"},
        )
    return Response(
        content=body, media_type="text/html", headers=base_headers)


#: UI/UX 2.0 工作台目录环境覆盖（安装版可指向打包内目录）。
UI2_DIR_ENV = "JARVIS_UI2_DIR"


def resolve_ui2_dir(override: Optional[Path] = None) -> Optional[Path]:
    """返回可用的 ui2 工作台目录，无可用目录时 ``None``（不记日志）。

    顺序：显式 ``override`` 参数 → ``JARVIS_UI2_DIR`` 环境变量 → 仓库根
    ``ui2-workbench/``。显式配置
    指向坏目录时拒绝并返回 ``None``，绝不悄悄改用别处。是否记日志由
    调用方决定（``/ui2`` 挂载与默认入口回落各记各的，不重复刷屏）。
    """
    from ..common.gateway_value import console_text

    if override is not None:
        if type(override).__name__ in ("PosixPath", "WindowsPath", "Path"):
            candidate = override
        else:
            text = console_text(override, limit=4096)
            if not text or not text.strip():
                # Explicit garbage/empty config rejects; Path("") used
                # to read as cwd and could serve whatever index.html
                # happened to sit there.
                return None
            candidate = Path(text.strip())
    else:
        configured = console_text(os.environ.get(UI2_DIR_ENV) or "",
                                  limit=4096)
        if configured is None:
            return None
        configured = configured.strip()
        candidate = (
            Path(configured).expanduser()
            if configured
            else Path(__file__).resolve().parents[2] / "ui2-workbench"
        )
    try:
        return candidate if (candidate / "index.html").is_file() else None
    except (OSError, ValueError):
        return None


class _Ui2StaticFiles(StaticFiles):
    """ui2 静态服务：PWA 外壳文件不可强缓存，SW 作用域放行 ``/ui2/``。

    ``/ui2`` 挂载与根默认入口回落共用同一套头，保证两个入口拿到的
    ``sw.js`` / manifest / 外壳缓存策略一致。
    """

    async def get_response(self, path, scope):
        from ..common.gateway_value import (
            console_text, method_label, scope_or_none)

        judged_path = console_text(path)
        judged_scope = scope_or_none(scope)
        if judged_path is None or judged_scope is None:
            raise StarletteHTTPException(status_code=404)
        path = judged_path
        scope = judged_scope
        name = path.rsplit("/", 1)[-1]
        if path in ("index.html", "", ".") \
                and method_label(scope.get("method")) \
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
        name = path.rsplit("/", 1)[-1]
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


def mount_console(
    app: FastAPI,
    ui2_dir: Optional[Path] = None,
) -> Optional[str]:
    """Install the ui2 default-entry fallback on ``app``.

    Name kept for the existing call site; the legacy console it once
    also served was removed 2026-12-24. Returns the ui2 directory
    serving the root entry, or ``None`` when it is missing (API-only,
    with the Chinese hint on navigation). The fallback is a chaining
    404 exception handler (see module contract), so it cannot shadow
    any route registered before or after it.
    """
    if not hasattr(app, "exception_handlers") or not hasattr(app, "state"):
        raise TypeError("app must be a FastAPI application")
    ui2_resolved = resolve_ui2_dir(ui2_dir)
    ui2_static = (
        _Ui2StaticFiles(directory=str(ui2_resolved), html=True)
        if ui2_resolved is not None
        else None
    )
    if ui2_static is None:
        logger.warning(
            "未找到 UI/UX 2.0 工作台（已检查 %s）——网关仅提供 API；"
            "浏览器访问非 API 路径会收到中文提示。可用 %s 指向含 "
            "index.html 的目录后重启",
            ui2_dir
            or os.environ.get(UI2_DIR_ENV)
            or Path(__file__).resolve().parents[2] / "ui2-workbench",
            UI2_DIR_ENV,
        )
    _register_manifest_mime()

    def _not_built():
        """ui2 缺失时浏览器导航的中文 404。"""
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
        from ..common.gateway_value import path_echo

        shown = path_echo(path)
        logger.warning(
            'evt=console.asset.missing path=%s method=%s action="缺少'
            '构建产物：重新部署 ui2 工作台（或检查 JARVIS_UI2_DIR）"',
            shown,
            method,
        )
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "CONSOLE_ASSET_NOT_FOUND",
                    "message": f"静态资源不存在：{shown}",
                }
            },
        )

    def _serve_ui2_shell(request: Request):
        """根入口 ui2 外壳：注入 ``<base href="/">`` 后返回（预压缩缓存）。"""
        _mark_first_screen(request)
        return _shell_response(
            request.headers, ui2_resolved / "index.html", root=True)

    async def _try_serve(rel: str, request: Request, cache_path: str):
        """从 ui2 目录服务 ``rel``；缺失返回 ``None``。"""
        try:
            response = await ui2_static.get_response(rel, request.scope)
        except StarletteHTTPException as inner:
            if inner.status_code != 404:
                raise
            return None
        _mark_first_screen(request)
        return _apply_cache_control(response, cache_path)

    async def console_fallback(request: Request, exc: StarletteHTTPException):
        """仅接管"浏览器导航的 404"；其余返回 ``None`` 交给下一个处理器。

        ``/console/*`` 旧前缀已随旧树删除：返回 ``None`` 保诚实 JSON
        404，绝不拿 ui2 外壳冒充旧入口。根 ``/sw.js`` 供自注销脚本，
        让持有旧 SW（scope /）的浏览器清旧缓存并 unregister；ui2 SW
        在 ``/ui2/sw.js`` 独立注册，不受影响。
        """
        from ..common.gateway_value import (
            console_text, method_label, scope_or_none)

        scope = scope_or_none(getattr(request, "scope", None))
        if scope is None:
            return None
        path = console_text(scope.get("path"))
        if path is None:
            return None
        method = method_label(scope.get("method"))
        if exc.status_code != 404 or method not in ("GET", "HEAD") \
                or _is_reserved(path):
            return None
        if _ABSOLUTE_URI_RE.match(path):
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
        if rel == "console" or rel.startswith("console/"):
            return None
        if rel == "sw.js":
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
        if ui2_static is None:
            return _not_built()
        if rel in ("", "index.html"):
            return _serve_ui2_shell(request)
        served = await _try_serve(rel, request, path)
        if served is not None:
            return served
        if _looks_like_asset(path):
            return _asset_missing(path, method)
        return _serve_ui2_shell(request)

    previous = app.exception_handlers.get(StarletteHTTPException)

    async def console_http_error_handler(
        request: Request, exc: StarletteHTTPException
    ):
        rendered = await console_fallback(request, exc)
        if rendered is not None:
            return rendered
        if previous is None:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=getattr(exc, "headers", None),
            )
        return await previous(request, exc)

    app.add_exception_handler(StarletteHTTPException, console_http_error_handler)
    app.state.configured_default_entry = "ui2"
    app.state.default_entry = "ui2" if ui2_static is not None else None
    app.state.ui2_dir = (
        str(ui2_resolved) if ui2_resolved is not None else None
    )
    if ui2_static is not None:
        app.state.console_fallback = console_fallback
        app.state.console_static_warm_thread = _warm_static_in_thread(
            ui2_resolved / "index.html")
        logger.info(
            "default entry ui2 installed (root from %s)", ui2_resolved)
    return str(ui2_resolved) if ui2_resolved is not None else None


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
    # CB3：/ui2/ 壳与根入口共用预压缩缓存，挂载期预热（与根入口
    # 挂载的预热单飞同一条目，不重复读盘/压缩）。
    _warm_static_in_thread(candidate / "index.html")
    app.mount(
        "/ui2",
        _Ui2StaticFiles(directory=str(candidate), html=True),
        name="ui2-workbench",
    )
    logger.info("ui2 workbench mounted at /ui2 from %s", candidate)
    return str(candidate)
