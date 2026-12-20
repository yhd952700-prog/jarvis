"""Bot 可调用的真浏览器（Playwright 无头壳）。

本模块只提供**驱动 + 五个工具函数**；工具的注册（Tool 对象、schema、
分档）走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

五件工具（capability ``browser.*``）：
================  ============================  ===============================
``browser_navigate`` 打开 URL，返回标题/状态     只读浏览，不须审批
``browser_read``     读当前页正文与链接           只读浏览，不须审批
``browser_click``    点一个元素（链接/按钮）       只导航或改页内状态；提交控件
                                                  拒绝，须走 browser_submit
``browser_fill``     给输入框填值                 只改会话内状态，不提交
``browser_submit``   提交当前表单                 **须审批**：approval_id 须在
                                                  工作流 store 里状态 approved
                                                  且未过期，否则拒绝、不动手
================  ============================  ===============================

诚实边界（不假装）：
- headed（有界面）真启动；本机只有无头壳时 ``headless=False`` 诚实报错，
  不静默回退 headless。
- 只认 http/https；file://、javascript:、data: 等一律拒绝。
- 会话是进程内单例（一个 browser + 一个 page）；多线程调用串行化。
- 提交控件判定：``input[type=submit|image]``、``button``（type 不是
  button/reset 时，表单内默认即提交）。``browser_click`` 撞上它只回
  ``approval_required``，绝不点下去。
"""

from __future__ import annotations

import ipaddress
import socket
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok

NAVIGATE_TIMEOUT_MS = 30_000
ACTION_TIMEOUT_MS = 5_000
MAX_TEXT_CHARS = 8_000
MAX_LINKS = 50
MAX_ELEMENTS = 100

#: 提交控件判定（在元素上跑的 JS，见模块 docstring）。
_IS_SUBMIT_JS = """(e) => {
  const tag = e.tagName;
  const type = (e.getAttribute('type') || '').toLowerCase();
  if (tag === 'INPUT' && (type === 'submit' || type === 'image')) return true;
  if (tag === 'BUTTON' && type !== 'button' && type !== 'reset') return true;
  return false;
}"""

#: 找表单提交控件（browser_submit 无 selector 时用）。
_SUBMIT_SELECTOR = (
    "input[type=submit], input[type=image], button[type=submit]"
)

#: 页面理解原语（借 Browser Use indexed-elements 模型，本体不引入：
#: 其 DOM serializer 与自有 CDP BrowserSession 耦合，引入即第二浏览器
#: 驱动+第二 Agent 循环+telemetry 依赖，见全球扩展登记）。在现
#: Playwright 会话内把可见可交互元素编号，index 只在同一 URL 的
#: 最近一次快照内有效，动作前按 selector+描述复核，过期即拒绝。
_ELEMENTS_JS = """(limit) => {
  const sel = 'a[href], button, input, select, textarea, ' +
    '[role=button], [role=link], [contenteditable=true]';
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' &&
      s.display !== 'none';
  };
  const cssPath = (e) => {
    if (e.id) return '#' + CSS.escape(e.id);
    const parts = [];
    let n = e;
    while (n && n.nodeType === 1 && n.tagName !== 'BODY') {
      let part = n.tagName.toLowerCase();
      const parent = n.parentElement;
      if (parent) {
        const sibs = [...parent.children].filter(
          (c) => c.tagName === n.tagName);
        if (sibs.length > 1) part += ':nth-of-type(' +
          (sibs.indexOf(n) + 1) + ')';
      }
      parts.unshift(part);
      n = parent;
    }
    return 'body > ' + parts.join(' > ');
  };
  const isSubmit = (e) => {
    const type = (e.getAttribute('type') || '').toLowerCase();
    if (e.tagName === 'INPUT' && (type === 'submit' || type === 'image'))
      return true;
    if (e.tagName === 'BUTTON' && type !== 'button' && type !== 'reset')
      return true;
    return false;
  };
  const out = [];
  for (const e of document.querySelectorAll(sel)) {
    if (out.length >= limit) break;
    if (!visible(e)) continue;
    const type = (e.getAttribute('type') || '').toLowerCase();
    if (e.tagName === 'INPUT' && type === 'hidden') continue;
    const text = (e.innerText || e.value || '').trim().slice(0, 120);
    out.push({
      index: out.length,
      tag: e.tagName.toLowerCase(),
      type: type,
      text: text,
      label: (e.getAttribute('aria-label') || e.placeholder ||
        e.getAttribute('name') || '').slice(0, 120),
      href: e.href || '',
      selector: cssPath(e),
      submit: isSubmit(e),
      disabled: !!e.disabled,
    });
  }
  return out;
}"""


class BrowserError(ValueError):
    """浏览器工具的诚实失败：调用方按 error 原样报给用户，不编结果。"""


def _assert_browsable(url: str) -> None:
    """SSRF 守卫（验收 D4 默认开启的前提）：只读浏览也不许打内网。

    与 net_guard 同一分类口径：A 类（RFC1918/链路本地含云元数据
    169.254.169.254/组播/未指定）一律拒绝；回环放行（本机控制台/
    本地开发页是正常浏览目标）；B 类保留段放行——公网浏览的目标
    本就是任意主机，且假 DNS/代理环境把公网域名解析进 198.18/15，
    按模型厂商的可信名单拦会让浏览器在该环境整体不可用。走代理时
    本地 DNS 不是连接目标，域名跳过解析判定；IP 字面量永远判定。
    浏览器自行解析带来的 TOCTOU 残余风险靠无凭据的隔离上下文兜底，
    提交动作另有审批闸。
    """
    from ..net_guard import classify_address, normalize_host, request_uses_proxy

    parsed = urlparse(url)
    host = parsed.hostname or ""
    normalized = normalize_host(host)
    try:
        literal = ipaddress.ip_address(normalized.strip("[]"))
    except ValueError:
        literal = None
    if literal is None and request_uses_proxy(url):
        return
    if literal is not None:
        addresses = [literal]
    else:
        try:
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        except (socket.gaierror, UnicodeError, ValueError) as exc:
            raise BrowserError(
                f"这个链接的主机名「{host}」解析不了，请检查链接或网络后重试。"
            ) from exc
        addresses = []
        for info in infos:
            try:
                addresses.append(ipaddress.ip_address(info[4][0]))
            except ValueError:
                continue
    for address in addresses:
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        if address.is_loopback:
            continue
        ip_class, _segment = classify_address(address)
        if ip_class == "A":
            raise BrowserError(
                "这个链接指向本机内网或链路本地地址，出于安全已拒绝打开。"
            )


def _route_guard(route) -> None:
    """页面内子请求/跳转的 IP 字面量守卫：A 类非回环直接 abort。

    域名子请求不在此逐个解析（量大且假 DNS 误报）；主导航已过
    :func:`_assert_browsable`，这里堵页面脚本直连内网 IP 的路。
    """
    try:
        from ..net_guard import classify_address, normalize_host

        host = urlparse(route.request.url).hostname or ""
        try:
            address = ipaddress.ip_address(normalize_host(host).strip("[]"))
        except ValueError:
            route.continue_()
            return
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        if not address.is_loopback and classify_address(address)[0] == "A":
            route.abort()
            return
        route.continue_()
    except Exception:  # noqa: BLE001 - 守卫异常不许挂死页面加载
        try:
            route.continue_()
        except Exception:
            pass


class BrowserSession:
    """一个复用的 Playwright 会话：一个 browser + 一个 page。

    懒启动（构造时不拉浏览器）；多线程调用由一把锁串行化；测试可直接
    ``BrowserSession()`` 各建一个，互不干扰。
    """

    def __init__(self, *, headless: bool = True,
                 cdp_endpoint: Optional[str] = None,
                 executable_path: Optional[str] = None,
                 page_factory: Any = None,
                 space_id: str = "", agent_id: str = "",
                 profile_base: Any = None) -> None:
        # 会话隔离（be-suggest-c）：每 Space 每员工独立 context
        # （登录态 storage_state + 下载目录），不共用默认 context。
        self._space_id = space_id
        self._agent_id = agent_id
        self._profile_base = profile_base
        # 唯一浏览器引擎（第四批分片C）：desktop 面 BrowserComputerBackend
        # 与 bot 工具共用本会话实现；cdp_endpoint 接管已运行 Chrome/Edge，
        # page_factory 仅测试注入。headed 真启动，缺完整 chromium 如实报错。
        self._headless = headless
        self._cdp_endpoint = cdp_endpoint
        self._executable_path = executable_path
        self._page_factory = page_factory
        self._lock = threading.Lock()
        self._playwright = None
        self._browser = None
        self._page = None
        self._snapshot: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------
    def _ensure(self):
        """启动浏览器（只启动一次）；未装 Playwright / 无头壳缺失时诚实报错。"""
        if self._page is not None:
            return self._page
        if self._page_factory is not None:
            self._page = self._page_factory()
            return self._page
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:  # pragma: no cover - 环境缺依赖
            raise BrowserError(
                "未安装 playwright，浏览器工具不可用"
            ) from exc
        try:
            self._playwright = sync_playwright().start()
            if self._cdp_endpoint:
                self._browser = self._playwright.chromium.connect_over_cdp(
                    self._cdp_endpoint)
                contexts = self._browser.contexts
                context = contexts[0] if contexts else self._browser.new_context()
                pages = context.pages
                self._page = pages[0] if pages else context.new_page()
            else:
                launch: Dict[str, Any] = {"headless": self._headless}
                if self._executable_path:
                    launch["executable_path"] = self._executable_path
                self._browser = self._playwright.chromium.launch(**launch)
                if self._profile_base is not None:
                    from pathlib import Path as _Path
                    from src.gateway.be_suggest_c import browser_profile_dirs
                    dirs = browser_profile_dirs(
                        _Path(self._profile_base), space_id=self._space_id,
                        agent_id=self._agent_id)
                    dirs["downloads"].mkdir(parents=True, exist_ok=True)
                    state = dirs["storage_state"]
                    context = self._browser.new_context(
                        accept_downloads=True,
                        downloads_path=str(dirs["downloads"]),
                        storage_state=str(state) if state.exists() else None)
                    self._page = context.new_page()
                else:
                    self._page = self._browser.new_page()
            self._page.route("**/*", _route_guard)
        except Exception as exc:
            self.close()
            raise BrowserError(f"浏览器启动失败：{exc}") from exc
        return self._page

    def close(self) -> None:
        """关掉 page/browser/Playwright（已关则无操作）。"""
        try:
            if self._page is not None:
                self._page.close()
        except Exception:
            pass
        try:
            if self._browser is not None:
                self._browser.close()
        except Exception:
            pass
        try:
            if self._playwright is not None:
                self._playwright.stop()
        except Exception:
            pass
        self._page = None
        self._snapshot = {}
        self._browser = None
        self._playwright = None

    @property
    def started(self) -> bool:
        """浏览器是否已经启动（测试用；不触发启动）。"""
        return self._page is not None

    def state(self) -> Dict[str, Any]:
        """当前状态（不触发启动）：未启动诚实报 started=False。"""
        if self._page is None:
            return {"started": False, "url": "", "title": ""}
        with self._lock:
            if self._page is None:
                return {"started": False, "url": "", "title": ""}
            try:
                return {"started": True, "url": self._page.url or "",
                        "title": self._page.title() or ""}
            except Exception as exc:  # 页面已崩/已关：诚实报错不编状态
                raise BrowserError(f"浏览器状态读取失败：{exc}") from exc

    def screenshot_png(self) -> bytes:
        """当前页真截图（PNG 字节）。未启动/无页面诚实报错，不触发启动。"""
        with self._lock:
            if self._page is None:
                raise BrowserError("浏览器还没启动：先打开一个网页再看画面")
            try:
                return bytes(self._page.screenshot(type="png"))
            except Exception as exc:
                raise BrowserError(f"浏览器截图失败：{exc}") from exc

    # ------------------------------------------------------------------
    # 读动作（无审批）
    # ------------------------------------------------------------------
    def navigate(self, url: str) -> Dict[str, Any]:
        """打开 URL，返回标题/状态。只认 http/https。"""
        target = (url or "").strip()
        parsed = urlparse(target)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise BrowserError(
                f"只打开 http/https 链接，拒绝：{target[:120]!r}"
            )
        if parsed.username or parsed.password:
            raise BrowserError("链接里不能带用户名或密码，已拒绝打开。")
        _assert_browsable(target)
        with self._lock:
            page = self._ensure()
            response = page.goto(
                target,
                wait_until="domcontentloaded",
                timeout=NAVIGATE_TIMEOUT_MS,
            )
            return {
                "url": page.url,
                "title": page.title(),
                "status": response.status if response is not None else None,
            }

    def read(self, selector: str = "") -> Dict[str, Any]:
        """读当前页：标题 + 正文 + 链接。未打开页面时诚实报错。"""
        with self._lock:
            page = self._ensure()
            if not page.url or page.url == "about:blank":
                raise BrowserError(
                    "还没有打开页面：先用 browser_navigate 打开一个链接"
                )
            if selector:
                locator = page.locator(selector).first
                if locator.count() == 0:
                    raise BrowserError(f"找不到元素：{selector!r}")
                text = locator.inner_text(timeout=ACTION_TIMEOUT_MS)
                links: List[Dict[str, str]] = []
            else:
                body = page.locator("body")
                text = body.inner_text(timeout=ACTION_TIMEOUT_MS) if body.count() else ""
                links = page.locator("a[href]").evaluate_all(
                    "(els) => els.slice(0, 50).map((a) => ({"
                    "text: (a.innerText || '').trim().slice(0, 120), "
                    "href: a.href}))"
                )
            truncated = len(text) > MAX_TEXT_CHARS
            elements = [] if selector else self._elements_locked(page)
            return {
                "url": page.url,
                "title": page.title(),
                "text": text[:MAX_TEXT_CHARS],
                "text_truncated": truncated,
                "links": links[:MAX_LINKS],
                "elements": elements,
            }

    def _elements_locked(self, page) -> List[Dict[str, Any]]:
        elements = page.evaluate(_ELEMENTS_JS, MAX_ELEMENTS)
        self._snapshot = {"url": page.url, "elements": elements}
        return elements

    def elements(self) -> Dict[str, Any]:
        """可见可交互元素编号快照（页面理解原语）。index 供
        click/fill 按编号动作，只在同一 URL 最近快照内有效。"""
        with self._lock:
            page = self._ensure()
            if not page.url or page.url == "about:blank":
                raise BrowserError(
                    "还没有打开页面：先用 browser_navigate 打开一个链接")
            return {"url": page.url, "title": page.title(),
                    "elements": self._elements_locked(page)}

    def _resolve_index_locked(self, page, index: int) -> str:
        snap = self._snapshot
        if not snap or snap.get("url") != page.url:
            raise BrowserError(
                "元素编号已过期（页面已变化）：先 browser_read 重新编号")
        elements = snap.get("elements") or []
        if not isinstance(index, int) or not 0 <= index < len(elements):
            raise BrowserError(f"元素编号不存在：{index!r}（先 browser_read）")
        item = elements[index]
        locator = page.locator(item["selector"]).first
        if locator.count() == 0:
            raise BrowserError("编号元素已不在页面上：先 browser_read 重新编号")
        # 复核身份：同 selector 处元素描述变了即快照过期，绝不误点。
        current = locator.evaluate(
            "(e) => ({tag: e.tagName.toLowerCase(),"
            " text: (e.innerText || e.value || '').trim().slice(0, 120)})")
        if current.get("tag") != item["tag"] \
                or current.get("text") != item["text"]:
            raise BrowserError("页面已变化、编号失效：先 browser_read 重新编号")
        return item["selector"]

    # ------------------------------------------------------------------
    # 写动作（会话内状态，不对外提交；提交控件除外）
    # ------------------------------------------------------------------
    def click(self, selector: str = "",
              index: Optional[int] = None) -> Dict[str, Any]:
        """点一个元素（selector 或 browser_read 的 index 二选一）。
        撞上提交控件只报 approval_required，绝不点下去。"""
        if not selector and index is None:
            raise BrowserError("click 需要 selector 或 index")
        with self._lock:
            page = self._ensure()
            if index is not None:
                selector = self._resolve_index_locked(page, index)
            locator = page.locator(selector).first
            if locator.count() == 0:
                raise BrowserError(f"找不到元素：{selector!r}")
            locator.wait_for(state="visible", timeout=ACTION_TIMEOUT_MS)
            if bool(locator.evaluate(_IS_SUBMIT_JS)):
                raise _ApprovalRequired(
                    "这是提交控件，不能直接点：先填好表单，再用 "
                    "browser_submit + 已批的 approval_id 提交"
                )
            locator.click(timeout=ACTION_TIMEOUT_MS)
            try:
                page.wait_for_load_state(
                    "domcontentloaded", timeout=ACTION_TIMEOUT_MS
                )
            except Exception:
                pass  # 单页内点击不导航是正常的，不当失败
            return {"url": page.url, "title": page.title()}

    def fill(self, selector: str = "", value: str = "",
             index: Optional[int] = None) -> Dict[str, Any]:
        """给输入框填值（selector 或 index 二选一；只改会话内
        状态，不提交）。"""
        if not selector and index is None:
            raise BrowserError("fill 需要 selector 或 index")
        with self._lock:
            page = self._ensure()
            if index is not None:
                selector = self._resolve_index_locked(page, index)
            locator = page.locator(selector).first
            if locator.count() == 0:
                raise BrowserError(f"找不到元素：{selector!r}")
            locator.wait_for(state="visible", timeout=ACTION_TIMEOUT_MS)
            locator.fill(value, timeout=ACTION_TIMEOUT_MS)
            try:
                actual = locator.input_value(timeout=ACTION_TIMEOUT_MS)
            except Exception:  # noqa: BLE001 - 非 input 元素 fill 成功即算
                actual = value
            return {
                "url": page.url,
                "selector": selector,
                "value": actual,
                "filled": True,
            }

    # ------------------------------------------------------------------
    # 提交（须审批）
    # ------------------------------------------------------------------
    def submit(
        self,
        approval_id: str = "",
        selector: str = "",
        store: Any = None,
    ) -> Dict[str, Any]:
        """提交表单。先验审批（store 里 approved 且未过期），再动手。

        selector 给了就点它（批过的提交控件）；没给就找页面第一个
        提交控件点下去；找不到提交控件诚实报错。
        """
        ok, status, error = verify_browser_approval(approval_id, store=store)
        if not ok:
            raise _ApprovalRequired(error, status=status)
        with self._lock:
            page = self._ensure()
            if selector:
                locator = page.locator(selector).first
                if locator.count() == 0:
                    raise BrowserError(f"找不到元素：{selector!r}")
                locator.wait_for(state="visible", timeout=ACTION_TIMEOUT_MS)
                locator.click(timeout=ACTION_TIMEOUT_MS)
            else:
                locator = page.locator(_SUBMIT_SELECTOR).first
                if locator.count() == 0:
                    # button 无 type 时表单内默认即提交
                    locator = page.locator("form button:not([type])").first
                if locator.count() == 0:
                    raise BrowserError("当前页面找不到提交控件")
                locator.wait_for(state="visible", timeout=ACTION_TIMEOUT_MS)
                locator.click(timeout=ACTION_TIMEOUT_MS)
            try:
                page.wait_for_load_state(
                    "domcontentloaded", timeout=ACTION_TIMEOUT_MS
                )
            except Exception:
                pass
            return {
                "url": page.url,
                "title": page.title(),
                "submitted": True,
                "approval_id": approval_id,
            }


class _ApprovalRequired(BrowserError):
    """提交未批：不是程序失败，是流程拒绝——调用方须先走审批。"""

    def __init__(self, message: str, status: str = "approval_required") -> None:
        super().__init__(message)
        self.status = status


# ----------------------------------------------------------------------
# 默认会话（注册表路径用；测试直接建 BrowserSession，不走这里）
# ----------------------------------------------------------------------
_default_session: Optional[BrowserSession] = None
_default_lock = threading.Lock()


def get_default_session() -> BrowserSession:
    """进程内默认浏览器会话（懒建）。"""
    global _default_session
    with _default_lock:
        if _default_session is None:
            _default_session = BrowserSession()
        return _default_session


def close_default_session() -> None:
    """关掉默认会话（进程退出 / 测试清理用）。"""
    global _default_session
    with _default_lock:
        if _default_session is not None:
            _default_session.close()
            _default_session = None


# ----------------------------------------------------------------------
# per-bot 会话注册表（H1 电脑区）：每个 Bot 一份独立 BrowserSession，
# 与 default 单例互不干扰；懒建（建对象不拉浏览器，navigate 才启动）。
# ----------------------------------------------------------------------
class BotBrowserHandle:
    """per-bot 浏览器句柄：Playwright sync API 有 greenlet 线程亲和，
    会话的全部操作必须在同一线程执行。网关同步端点跑在线程池、每次
    请求线程不同，直接跨线程用 BrowserSession 会报
    "Cannot switch to a different thread"（H1 真网关实测）。故每 Bot
    一条专属单线程 executor 持有会话，外部只投递操作。"""

    def __init__(self, bot_id: str) -> None:
        from concurrent.futures import ThreadPoolExecutor

        self.bot_id = bot_id
        self._session = BrowserSession()
        self._executor = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix=f"bot-browser-{bot_id[:12]}")
        self._closed = False

    def _run(self, fn, timeout: float):
        if self._closed:
            raise BrowserError("浏览器会话已关闭")
        try:
            return self._executor.submit(fn).result(timeout=timeout)
        except BrowserError:
            raise
        except Exception as exc:
            raise BrowserError(f"浏览器操作失败：{exc}") from exc

    @property
    def started(self) -> bool:
        return self._session.started

    def navigate(self, url: str) -> Dict[str, Any]:
        return self._run(lambda: self._session.navigate(url), 60)

    def state(self) -> Dict[str, Any]:
        if not self._session.started:
            return {"started": False, "url": "", "title": ""}
        return self._run(self._session.state, 15)

    def screenshot_png(self) -> bytes:
        return self._run(self._session.screenshot_png, 20)

    def close(self) -> None:
        if self._closed:
            return
        try:
            self._executor.submit(self._session.close).result(timeout=15)
        except Exception:
            pass
        self._closed = True
        self._executor.shutdown(wait=False)


_bot_sessions: Dict[str, BotBrowserHandle] = {}
_bot_sessions_lock = threading.Lock()


def get_bot_session(bot_id: str, *, space_id: str = "") -> BotBrowserHandle:
    """取（或懒建）某 Bot 的专属浏览器句柄；Space 不同会话不同。"""
    from src.gateway.be_suggest_c import browser_isolation_key
    key = browser_isolation_key(
        space_id=space_id, agent_id=str(bot_id or "").strip()) \
        if space_id else str(bot_id or "").strip()
    if not key:
        raise BrowserError("bot_id 不能为空")
    with _bot_sessions_lock:
        sess = _bot_sessions.get(key)
        if sess is None:
            sess = BotBrowserHandle(key)
            _bot_sessions[key] = sess
        return sess


def bot_session_state(bot_id: str) -> Dict[str, Any]:
    """某 Bot 浏览器状态；从未建过会话 = 未启动（不为查询而建）。"""
    key = str(bot_id or "").strip()
    with _bot_sessions_lock:
        sess = _bot_sessions.get(key)
    if sess is None:
        return {"bot_id": key, "started": False, "url": "", "title": ""}
    return {"bot_id": key, **sess.state()}


def close_bot_session(bot_id: str) -> bool:
    """关掉并移除某 Bot 的浏览器会话；本来没有返回 False。"""
    key = str(bot_id or "").strip()
    with _bot_sessions_lock:
        sess = _bot_sessions.pop(key, None)
    if sess is None:
        return False
    sess.close()
    return True


def close_all_bot_sessions() -> None:
    """关掉全部 per-bot 会话（进程退出 / 测试清理用）。"""
    with _bot_sessions_lock:
        sessions = list(_bot_sessions.values())
        _bot_sessions.clear()
    for sess in sessions:
        sess.close()


# ----------------------------------------------------------------------
# 审批验证（工作流 store 实查，不编“已批”）
# ----------------------------------------------------------------------
def verify_browser_approval(
    approval_id: str = "",
    store: Any = None,
) -> Tuple[bool, str, str]:
    """验一张审批单能不能用来提交表单。

    返回 (ok, status, error)：ok 为 True 当且仅当 store 里查到该单、
    状态为 approved、且未过期。查不到 / 未批 / 已过期 / 已拒绝一律
    False，status 说明原因（approval_required / approval_not_found /
    approval_expired / approval_check_failed），绝不把“没批”当成“批了”。
    """
    approval_id = (approval_id or "").strip()
    if not approval_id:
        return (
            False,
            "approval_required",
            "提交表单须先审批：请先在审批中心拿到已批的 approval_id 再提交",
        )
    try:
        if store is None:
            from src.workflow.store import get_workflow_store

            store = get_workflow_store()
        record = store.get_approval(approval_id)
    except Exception as exc:  # 查库本身失败 → fail-closed，不当已批
        return (
            False,
            "approval_check_failed",
            f"查审批单失败，未提交：{exc}",
        )
    if record is None:
        return (
            False,
            "approval_not_found",
            f"找不到审批单：{approval_id}",
        )
    status = str(record.get("status") or "")
    if status != "approved":
        return (
            False,
            "approval_required",
            f"审批单 {approval_id} 当前状态是 {status}，不是 approved，未提交",
        )
    expires_at = record.get("expires_at")
    if expires_at is not None and float(expires_at) <= time.time():
        return (
            False,
            "approval_expired",
            f"审批单 {approval_id} 已过期，未提交",
        )
    return True, "approved", ""


# ----------------------------------------------------------------------
# 工具函数（plugin_tools.build_plugin_tools 的 fn；返回 dict，带 success）
# ----------------------------------------------------------------------



def _session(session: Any = None) -> BrowserSession:
    return session if isinstance(session, BrowserSession) else get_default_session()


def browser_navigate(
    url: str = "", session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """打开 URL，返回标题与状态（只读浏览，不须审批）。"""
    try:
        result = _session(session).navigate(url)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(result)


def browser_read(
    selector: str = "", session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """读当前页正文与链接（只读浏览，不须审批）。"""
    try:
        result = _session(session).read(selector)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(result)


def browser_click(
    selector: str = "", index: int = -1, session: Any = None,
    **kwargs: Any
) -> Dict[str, Any]:
    """点一个元素（selector 或 browser_read 返回的 elements
    index）。撞上提交控件只回 approval_required，绝不点下去。"""
    try:
        result = _session(session).click(
            selector, index=index if index is not None and index >= 0
            else None)
    except _ApprovalRequired as exc:
        return _fail("approval_required", str(exc))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(result)


def browser_fill(
    selector: str = "", value: str = "", index: int = -1,
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """给输入框填值（selector 或 elements index；只改会话内
    状态，不提交）。"""
    try:
        result = _session(session).fill(
            selector, value,
            index=index if index is not None and index >= 0 else None)
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(result)


def browser_submit(
    approval_id: str = "",
    selector: str = "",
    session: Any = None,
    store: Any = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """提交表单：先验审批（approved 且未过期），验过才点提交。"""
    try:
        result = _session(session).submit(
            approval_id, selector=selector, store=store
        )
    except _ApprovalRequired as exc:
        # 验批失败的结构化 status（approval_not_found / approval_expired /
        # approval_required）原样带回；无 approval_id、未批、过期一律不动手。
        return _fail(getattr(exc, "status", "approval_required"), str(exc))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    return _ok(result)


__all__ = [
    "BrowserSession",
    "BrowserError",
    "browser_navigate",
    "browser_read",
    "browser_click",
    "browser_fill",
    "browser_submit",
    "verify_browser_approval",
    "get_default_session",
    "close_default_session",
]
