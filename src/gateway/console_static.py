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
  endpoint on -- ``/v1``, ``/api``, ``/knowledge`` -- plus the docs surfaces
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
  stays as the workbench alias (mounted separately). Setting
  ``JARVIS_DEFAULT_ENTRY=console`` rolls the root entry back to the legacy
  console exactly as before. If the preferred bundle is missing, the other
  one serves instead and a warning is logged -- never a silent swap, and
  no API route is removed or shadowed either way.
"""
from __future__ import annotations

from pathlib import Path
import logging
import os
import re
import threading
import time
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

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
#: ``knowledge`` was missing here at first, and the omission was measurable:
#: ``/knowledge/query`` and ``/knowledge/search`` are real endpoints, yet an
#: unknown ``/knowledge/...`` path answered ``200 text/html`` -- the exact
#: failure this module exists to prevent, just on a prefix nobody thought of.
#: The list is therefore not hand-maintained by memory: ``tests/
#: test_console_single_port.py`` derives every first segment from the running
#: app's OpenAPI schema and fails if one of them is absent here.
RESERVED_PREFIXES: frozenset = frozenset(
    {"v1", "api", "knowledge", "docs", "redoc", "openapi.json"}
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
        "(build it with `node console-src/scripts/stage.mjs`)", candidate,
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
       (built from ``console-src/`` via ``node console-src/scripts/stage.mjs``).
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


def _warm_static_in_thread() -> threading.Thread:
    """并行预热静态首屏（挂载期开线程，不占启动主链）。

    mimetypes 首次查询读 Windows 注册表是 I/O，可以和后面的路由注册重叠。
    线程句柄挂在 ``app.state.console_static_warm_thread`` 上，lifespan 在
    就绪前做一次有界 join，既并行又不把"预热没完成"带进首屏。
    """

    def _run() -> None:
        _warm_mimetypes()

    thread = threading.Thread(target=_run, name="console-static-warm", daemon=True)
    thread.start()
    return thread


#: UI/UX 2.0 工作台目录环境覆盖（安装版可指向打包内目录）。
UI2_DIR_ENV = "JARVIS_UI2_DIR"

#: 默认入口开关：``ui2``（默认，根路径直达 2.0 工作台）或 ``console``
#: （回滚：根路径恢复旧驾驶舱，行为与切换前一致）。
DEFAULT_ENTRY_ENV = "JARVIS_DEFAULT_ENTRY"


def resolve_default_entry() -> str:
    """返回默认入口 ``"ui2"`` 或 ``"console"``。

    未设置或 ``ui2`` → 2.0 工作台；``console`` → 回滚旧驾驶舱。无法识别
    的值不静默吞掉：记警告并按默认 ``ui2`` 处理，避免一个拼写错误把
    入口悄悄切到谁都没预期的那一侧还无日志可查。
    """
    raw = (os.environ.get(DEFAULT_ENTRY_ENV) or "").strip().lower()
    if raw in ("", "ui2"):
        return "ui2"
    if raw == "console":
        return "console"
    logger.warning(
        "%s=%r 无法识别（只认 ui2 / console）——默认入口按 ui2 处理",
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


def legacy_console_observation(app: FastAPI) -> dict:
    """console 退役观察核销读数（步2 删除门唯一读法）。

    ``prefix_hits`` = ``/console/*`` 旧前缀命中；``root_fallback_hits``
    = 根路径实际由旧 console 资产供数的次数（含回滚模式深链外壳）。
    删除门 = 两者双归零（观察期全程）或 Hughes 裁定不等归零；只看
    前缀会漏根回落。``configured_entry`` 是挂载时
    ``JARVIS_DEFAULT_ENTRY`` 的配置意图，``default_entry`` 是实际生效
    入口（包缺失回落时两者不同）；步2 的回滚开关使用面清零看前者，
    只看后者会把「配了 console 但包缺失」误读成无人使用回滚开关。
    ``legacy_bundle_present`` 区分「旧包在位但无人访问」与「旧包缺失、
    根回落根本不可能发生」——后者的双归零不证明无人依赖旧入口。
    ``console_dist_configured`` 记录挂载时 ``JARVIS_CONSOLE_DIST``
    是否被显式配置（只记布尔不记路径），删除批清配置面时据此核销
    部署仍在显式指向旧包的实例。``observation_started_at`` 是本进程
    观察窗起点（epoch 秒，首次挂载落定、重挂载不重置）：两计数进程内
    重置，双归零只有配上观察窗长度才构成删除门证据——刚重启一分钟
    的归零与观察一整月的归零不可同读。未挂载时为 ``None``。
    """
    state = getattr(app, "state", None)
    return {
        "prefix_hits": int(getattr(state, "legacy_console_hits", 0) or 0),
        "root_fallback_hits": int(
            getattr(state, "legacy_console_root_hits", 0) or 0
        ),
        "default_entry": getattr(state, "default_entry", None),
        "configured_entry": getattr(
            state, "configured_default_entry", None
        ),
        "legacy_bundle_present": bool(
            getattr(state, "legacy_bundle_present", False)
        ),
        "console_dist_configured": bool(
            getattr(state, "console_dist_configured", False)
        ),
        "observation_started_at": getattr(
            state, "legacy_console_observation_started_at", None
        ),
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
    bundle; ``JARVIS_DEFAULT_ENTRY=console`` rolls the root back to the
    legacy console only. A missing preferred bundle falls back to the other
    one with a warning -- the swap is logged, never silent.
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
    # ui2 只在默认入口需要它时解析：回滚模式（console）下根路径行为与
    # 切换前逐字一致，ui2 资产不进根回落（/ui2 别名由 mount_ui2_workbench
    # 独立挂载，不受影响）；仅当旧 console 本体缺失时才拿 ui2 兜底，
    # 保证「回滚开关 + 旧包没打」时仍有界面而不是中文 404。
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
    if entry == "console" and console_static is None and ui2_static is not None:
        logger.warning(
            "默认入口已回滚为 console 但未找到旧 console 构建产物（已检查 "
            "%s）——回落 ui2 工作台服务根路径；构建方式：执行 node "
            "console-src/scripts/stage.mjs，或用 %s 指向含 index.html "
            "的目录后重启",
            os.environ.get(CONSOLE_DIST_ENV) or DEFAULT_CONSOLE_DIST,
            CONSOLE_DIST_ENV,
        )
    if console_static is None and ui2_static is None:
        logger.warning(
            "未找到控制台构建产物（已检查 %s）且未找到 ui2 工作台——网关仅"
            "提供 API；浏览器访问非 API 路径会收到中文提示。构建方式：执行 "
            "node console-src/scripts/stage.mjs 构建，或用 %s / %s 指向含 "
            "index.html 的目录后重启",
            os.environ.get(CONSOLE_DIST_ENV) or DEFAULT_CONSOLE_DIST,
            CONSOLE_DIST_ENV,
            UI2_DIR_ENV,
        )
    _register_manifest_mime()

    # 根/未知路径的候选顺序。回滚模式只认旧 console（本体缺失时才 ui2
    # 兜底，见上）；ui2 模式 ui2 优先、旧 console 资产其次，外壳取
    # 第一个可用候选。
    if entry == "ui2":
        root_candidates = [
            ("ui2", ui2_static, ui2_resolved),
            ("console", console_static, resolved),
        ]
    elif console_static is not None:
        root_candidates = [("console", console_static, resolved)]
    else:
        root_candidates = [("ui2", ui2_static, ui2_resolved)]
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
                        "控制台构建产物不存在：请执行 node console-src/scripts/stage.mjs "
                        "构建（或用 JARVIS_CONSOLE_DIST / JARVIS_UI2_DIR 指向含 "
                        "index.html 的目录）后重启网关。"
                    ),
                }
            },
        )

    def _asset_missing(path: str, method: str):
        """缺失静态资源真 404：绝不用外壳顶上（白屏而日志全绿的故障 6）。"""
        logger.warning(
            'evt=console.asset.missing path=%s method=%s action="缺少'
            '构建产物：执行 node console-src/scripts/stage.mjs 构建后'
            '重新部署（或检查 JARVIS_CONSOLE_DIST / JARVIS_UI2_DIR）"',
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

    _shell_cache: dict = {}

    def _serve_ui2_shell(request: Request):
        """根入口的 ui2 外壳：注入 ``<base href="/">`` 后返回。

        ui2 外壳用相对引用（``rig/rig-engine.js``、
        ``rig/assets/...``），在 ``/ui2/`` 下靠挂载前缀解析；搬到根
        入口后，单段未知路径（如 ``/approvals``）相对解析仍落根，
        但深层未知路径（``/a/b``）会解析到 ``/a/rig/...`` 而断。
        服务端注入 base 把相对引用钉回根，不改 ``index.html`` 本体
        （``/ui2`` 别名与单文件版不受影响）。外壳一律 ``no-store``：
        升级后必须拿到新外壳，旧外壳会引用旧资产清单。
        """
        # 外壳约 800KB：每次根导航都读盘+正则注入是冷启动首屏的纯浪费。
        # 按 (mtime_ns, size) 缓存注入后的文本，文件一变自动失效。
        shell_path = ui2_resolved / "index.html"
        stat = shell_path.stat()
        cache_key = (stat.st_mtime_ns, stat.st_size)
        html = _shell_cache.get(cache_key)
        if html is None:
            html = shell_path.read_text(encoding="utf-8")
            if "<base " not in html:
                html = re.sub(
                    r"(<head[^>]*>)",
                    r'\1<base href="/">',
                    html,
                    count=1,
                    flags=re.IGNORECASE,
                )
            _shell_cache.clear()
            _shell_cache[cache_key] = html
        _mark_first_screen(request)
        return HTMLResponse(
            content=html, headers={"Cache-Control": "no-store"}
        )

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

    def _count_root_console_hit() -> None:
        """根路径旧 console 供数计数（退役步2 观察，唯一计数点）。

        与 ``/console/*`` 前缀分开计数，否则删除门「观察归零」会漏掉
        根回落这条仍在供数的旧路径；进程内只警告一次。
        """
        root_hits = (
            int(getattr(app.state, "legacy_console_root_hits", 0) or 0) + 1
        )
        app.state.legacy_console_root_hits = root_hits
        if root_hits == 1:
            logger.warning(
                "根路径回落旧 console 资产（退役观察计数开始）；"
                "ui2 是唯一前端权威"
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
            hits = int(getattr(app.state, "legacy_console_hits", 0) or 0) + 1
            app.state.legacy_console_hits = hits
            if hits == 1:
                logger.warning(
                    "旧 console 前缀 /console/* 被访问（退役观察计数开始）；"
                    "ui2 是唯一前端权威，默认入口在根路径"
                )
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
            hits = int(getattr(app.state, "legacy_console_hits", 0) or 0) + 1
            app.state.legacy_console_hits = hits
            if hits == 1:
                logger.warning(
                    "旧 console 前缀 /console/* 被访问（退役观察计数开始）；"
                    "ui2 是唯一前端权威，默认入口在根路径"
                )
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
        # /ui2/）独立注册，不受影响。旧包在位时行为不变（回滚完整）。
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
        # 根外壳本身：ui2 模式注入 base 后返回（见 _serve_ui2_shell）；
        # 回滚模式走旧 console 静态文件，与切换前一致。
        if rel in ("", "index.html") and root_candidates[0][0] == "ui2":
            return _serve_ui2_shell(request)
        # 先 ui2 静态、再旧 console 资产（回滚模式只有旧 console 一家）。
        for _name, static, _dir in root_candidates:
            served = await _try_serve(static, rel, request, path)
            if served is not None:
                if _name == "console":
                    _count_root_console_hit()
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
        # 回滚模式（或 ui2 缺失回落）深链外壳同样是旧包在根路径供数：
        # 此前这条路径不计数，观察双归零会漏掉深链流量（退役步2）。
        served = await _try_serve(
            root_candidates[0][1], "index.html", request, "index.html"
        )
        if served is not None:
            _count_root_console_hit()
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

    # 退役观察计数核销面（步2）：两计数进程内单调递增，删除门以
    # legacy_console_observation() 双归零为准。双包都缺失时也必须
    # 初始化——否则「未挂载观察」与「观察归零」读数无从区分，
    # /console/* 命中诚实 404 的计数也无处落。configured_entry 记录
    # 配置意图，default_entry 记录实际生效入口（无候选时为 None）。
    app.state.legacy_console_hits = int(
        getattr(app.state, "legacy_console_hits", 0) or 0
    )
    app.state.legacy_console_root_hits = int(
        getattr(app.state, "legacy_console_root_hits", 0) or 0
    )
    # 观察窗起点与两计数同寿命：首次挂载落定，重挂载保留原起点，
    # 否则重挂载会把已观察时长清零、双归零证据被人为缩短。
    if getattr(app.state, "legacy_console_observation_started_at", None) is None:
        app.state.legacy_console_observation_started_at = time.time()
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
        app.state.console_static_warm_thread = _warm_static_in_thread()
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
    app.mount(
        "/ui2",
        _Ui2StaticFiles(directory=str(candidate), html=True),
        name="ui2-workbench",
    )
    logger.info("ui2 workbench mounted at /ui2 from %s", candidate)
    return str(candidate)
