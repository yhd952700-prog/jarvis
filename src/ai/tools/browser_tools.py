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
- 会话是进程内单例（一个 browser + 一个 context + 多标签）；多线程调用串行化。
- 强自动化全走 Playwright 原生 API：多标签/弹窗、下载捕获、等待策略、
  编号元素语义自愈（get_by_role/label/placeholder/text 唯一匹配）、
  selector 多义拒绝、storage_state 机器绑定包装持久（明文拒绝载入）。
- 提交控件判定：``input[type=submit|image]``、``button``（type 不是
  button/reset 时，表单内默认即提交）。``browser_click`` 撞上它只回
  ``approval_required``，绝不点下去。
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import socket
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from src.ai.tools.base import tool_fail as _fail, tool_ok as _ok
from src.common.cookie_value import judged_storage_state
from src.common.browser_value import (
    MAX_STORAGE_STATE_BYTES,
    browser_text_or_none,
    chosen_values,
    consume_verdict,
    download_record_or_none,
    exact_choice_or_none,
    href_blocked,
    is_absent,
    failure_text_or_empty,
    http_status_or_none,
    identity_or_none,
    index_or_none,
    judged_downloads,
    judged_elements,
    judged_evidence,
    judged_links,
    label_or_none,
    list_len_or_zero,
    locator_count_or_none,
    meta_text_or_none,
    page_like_or_none,
    page_title_or_empty,
    page_url_or_empty,
    path_or_none,
    record_text_or_empty,
    run_timeout_or_none,
    screenshot_png_or_none,
    selector_or_none,
    submit_verdict_or_none,
    timeout_ms_or_none,
    url_or_none,
    wrapper_index_or_none,
)


def _page_url(page) -> str:
    try:
        return page_url_or_empty(getattr(page, "url", ""))
    except Exception:
        return ""


def _page_title(page) -> str:
    try:
        return page_title_or_empty(page.title())
    except Exception:
        return ""


NAVIGATE_TIMEOUT_MS = 30_000
ACTION_TIMEOUT_MS = 5_000
MAX_TEXT_CHARS = 8_000
MAX_LINKS = 50
MAX_ELEMENTS = 100
MAX_TABS = 20
MAX_DOWNLOAD_RECORDS = 50
WAIT_UNTIL_STATES = ("commit", "domcontentloaded", "load", "networkidle")
WAIT_STATES = ("attached", "detached", "visible", "hidden")
#: storage_state 机器绑定熵：cookie 是凭据，与备份/同步密钥互不通用。
SESSION_STATE_PURPOSE = b"jarvis-browser-session-v1"
#: evidence 证据包动作上限（环形保留最近 N 条，值永不入包）。
MAX_EVIDENCE_ACTIONS = 200
REDACTED = "[redacted]"

#: sensitive 字段判定（OpenMausBot browser sensitive 语义适配，唯一权威）：
#: type/autocomplete 命中即敏感；name/id/label/placeholder 关键词兜底。
_SENSITIVE_AUTOCOMPLETE = {
    "current-password": "password", "new-password": "password",
    "one-time-code": "otp", "cc-number": "payment_card",
    "cc-csc": "payment_cvc", "cc-exp": "payment_expiry",
    "cc-exp-month": "payment_expiry", "cc-exp-year": "payment_expiry",
}
_SENSITIVE_KEYWORDS = (
    ("password", ("password", "passwd", "pwd", "密码")),
    ("otp", ("otp", "one-time", "onetime", "verification code",
             "验证码", "totp", "2fa", "mfa")),
    ("payment_card", ("card number", "cardnumber", "cc-number",
                      "credit card", "银行卡", "卡号")),
    ("payment_cvc", ("cvc", "cvv", "security code", "安全码")),
    ("secret_token", ("api key", "api-key", "apikey", "secret",
                      "access token", "private key", "密钥", "令牌")),
)


def classify_sensitive_field(meta: Dict[str, Any]) -> Dict[str, Any]:
    """字段元数据 → {sensitive, kind}。纯判定，fail-closed 偏敏感：
    type=password 必敏感；autocomplete 敏感值必敏感；关键词命中敏感。
    kind 为空串表示不敏感。"""
    if meta is None:
        meta = {}
    if type(meta) is not dict:
        # 形状垃圾 fail-closed 偏敏感，绝不崩、绝不读不敏感。
        return {"sensitive": True, "kind": "unknown"}
    fields = {}
    for key in ("type", "autocomplete", "name", "id", "label",
                "placeholder", "aria_label"):
        text = meta_text_or_none(meta.get(key))
        if text is None:
            return {"sensitive": True, "kind": "unknown"}
        fields[key] = text
    ftype = fields["type"].lower()
    if ftype == "password":
        return {"sensitive": True, "kind": "password"}
    autocomplete = fields["autocomplete"].lower()
    for token in autocomplete.split():
        if token in _SENSITIVE_AUTOCOMPLETE:
            return {"sensitive": True,
                    "kind": _SENSITIVE_AUTOCOMPLETE[token]}
    haystack = " ".join(fields[k] for k in
                        ("name", "id", "label", "placeholder",
                         "aria_label")).lower().replace("_", " ")
    for kind, words in _SENSITIVE_KEYWORDS:
        if any(w in haystack for w in words):
            return {"sensitive": True, "kind": kind}
    return {"sensitive": False, "kind": ""}


#: 取字段元数据（sensitive 判定输入；绝不取 value）。
_FIELD_META_JS = """(e) => ({
  tag: e.tagName.toLowerCase(),
  type: (e.getAttribute('type') || '').toLowerCase(),
  autocomplete: e.getAttribute('autocomplete') || '',
  name: e.getAttribute('name') || '',
  id: e.id || '',
  label: e.getAttribute('aria-label') || '',
  placeholder: e.placeholder || '',
})"""

#: 提交控件判定（在元素上跑的 JS，见模块 docstring）。
_IS_SUBMIT_JS = """(e) => {
  const tag = e.tagName;
  const type = (e.getAttribute('type') || '').toLowerCase();
  if (!e.form) return false;
  if (tag === 'INPUT' && (type === 'submit' || type === 'image')) return true;
  if (tag === 'BUTTON' && type !== 'button' && type !== 'reset') return true;
  return false;
}"""

#: 取元素 href（click 前查危险 scheme；非链接为空串）。
_HREF_JS = "(e) => e.href || ''"
#: click 绝不执行的链接 scheme（与 navigate 只认 http/https 同口径）。
_BLOCKED_CLICK_SCHEMES = ("javascript:", "data:", "file:", "vbscript:")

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
    if (!e.form) return false;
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
    const buttonLike = e.tagName === 'BUTTON' ||
      (e.tagName === 'INPUT' && ['submit','button','image','reset']
        .includes(type));
    const text = (e.innerText || (buttonLike ? e.value : '') || '')
      .trim().slice(0, 120);
    const implicitRole = e.tagName === 'A' ? 'link'
      : e.tagName === 'BUTTON' ? 'button'
      : e.tagName === 'SELECT' ? 'combobox'
      : e.tagName === 'TEXTAREA' ? 'textbox'
      : e.tagName === 'INPUT' ? (type === 'checkbox' ? 'checkbox'
        : type === 'radio' ? 'radio'
        : (type === 'submit' || type === 'button' || type === 'image')
          ? 'button' : 'textbox')
      : '';
    out.push({
      index: out.length,
      tag: e.tagName.toLowerCase(),
      type: type,
      text: text,
      label: (e.getAttribute('aria-label') || e.placeholder ||
        e.getAttribute('name') || '').slice(0, 120),
      href: e.href || '',
      role: e.getAttribute('role') || implicitRole,
      name: (e.getAttribute('aria-label') || text ||
        e.placeholder || e.getAttribute('name') || '').slice(0, 120),
      placeholder: (e.placeholder || '').slice(0, 120),
      selector: cssPath(e),
      submit: isSubmit(e),
      disabled: !!e.disabled,
      autocomplete: e.getAttribute('autocomplete') || '',
      name_attr: e.getAttribute('name') || '',
      id_attr: e.id || '',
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
    按模型厂商的可信名单拦会让浏览器在该环境整体不可用。
    浏览器启动未挂任何代理（Playwright/Chromium 不读环境代理），
    域名解析判定不因 ``HTTP_PROXY`` 等环境变量跳过——跳过即等于
    域名解析到私网也照样直连。浏览器自行解析带来的 TOCTOU 残余
    风险靠无凭据的隔离上下文兜底，提交动作另有审批闸。
    """
    from ..net_guard import classify_address, literal_ip_address, normalize_host

    parsed = urlparse(url)
    host = parsed.hostname or ""
    normalized = normalize_host(host)
    try:
        # 非规范数字形态（3232235521=192.168.0.1）也是字面量，
        # 浏览器会直连；非法数字形态 fail-closed。
        literal = literal_ip_address(normalized)
    except ValueError as exc:
        raise BrowserError("这个链接的主机名不合法，已拒绝打开。") from exc
    if literal is not None:
        addresses = [literal]
    else:
        try:
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        except (socket.gaierror, UnicodeError, ValueError) as exc:
            raise BrowserError(
                "这个链接的主机名解析不了，请检查链接或网络后重试。"
            ) from exc
        # browser-check-c: empty/garbage DNS answers passed the
        # SSRF gate while the browser resolved the name itself.
        if type(infos) is not list or not infos:
            raise BrowserError(
                "这个链接的主机名解析不了，请检查链接或网络后重试。")
        addresses = []
        for info in infos:
            try:
                raw = info[4][0]
                if type(raw) is not str:
                    raise ValueError("garbage sockaddr")
                addresses.append(ipaddress.ip_address(raw))
            except Exception as exc:
                raise BrowserError(
                    "这个链接的主机名解析不了，请检查链接或网络后重试。"
                ) from exc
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
    # browser-check-c: guard exceptions continued the request
    # (fail-open to private IPs) and file:/javascript: subrequests
    # passed; abort is the fail-closed answer and never hangs load.
    try:
        from ..net_guard import classify_address, literal_ip_address

        raw_url = route.request.url
        if type(raw_url) is not str or len(raw_url) > 8192:
            route.abort()
            return
        parsed = urlparse(raw_url)
        if parsed.scheme not in ("http", "https", "ws", "wss",
                                 "data", "blob", "about"):
            route.abort()
            return
        host = parsed.hostname or ""
        try:
            address = literal_ip_address(host)
        except ValueError:
            route.abort()
            return
        if address is None:
            route.continue_()
            return
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        if not address.is_loopback and classify_address(address)[0] == "A":
            route.abort()
            return
        route.continue_()
    except Exception:  # noqa: BLE001 - 守卫异常 fail-closed abort
        try:
            route.abort()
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
                 channel: Optional[str] = None,
                 download_dir: Any = None,
                 storage_state_path: Any = None,
                 space_id: str = "", agent_id: str = "",
                 profile_base: Any = None) -> None:
        # 会话隔离（be-suggest-c）：每 Space 每员工独立 context
        # （登录态 storage_state + 下载目录），不共用默认 context。
        # 形状判定唯一权威 browser_value：身份/路径垃圾拒绝，
        # 不 str() 成 repr 身份、不静默丢隔离。
        for name, value in (("space_id", space_id),
                            ("agent_id", agent_id)):
            if not is_absent(value) and identity_or_none(value) is None:
                raise BrowserError(f"{name} 不合法")
        self._space_id = identity_or_none(space_id) or ""
        self._agent_id = identity_or_none(agent_id) or ""
        if not is_absent(profile_base) and path_or_none(profile_base) is None:
            raise BrowserError("profile_base 不合法")
        self._profile_base = (
            path_or_none(profile_base) if not is_absent(profile_base)
            else None)
        # 唯一浏览器引擎：desktop 面 BrowserComputerBackend 与 bot 工具
        # 共用本会话实现；cdp_endpoint 接管已运行 Chrome/Edge，
        # page_factory 仅测试注入。headed 真启动，缺完整 chromium 如实报错。
        # channel 指定 Playwright channel（msedge/chrome）；未指定时依次
        # 试自带 chromium → msedge → chrome（Windows 用户通常只有 Edge，
        # 自带 chromium 未下载时不该整体不可用）。
        # download_dir 给了才把下载落盘（文件名消毒）；storage_state_path
        # 给了才持久会话（机器绑定包装，见 save_storage_state）。
        # "false" 绝不读 headed：非真 bool 落 headless（更安全，
        # 与 computer backend 同口径）；其余构造形状垃圾拒绝，
        # 不静默丢 CDP/通道改启动别的目标。
        self._headless = headless if type(headless) is bool else True
        for name, value in (("cdp_endpoint", cdp_endpoint),
                            ("channel", channel)):
            if not is_absent(value) and label_or_none(value, 2048) is None:
                raise BrowserError(f"{name} 不合法")
        self._cdp_endpoint = label_or_none(cdp_endpoint, 2048)
        if (not is_absent(executable_path)
                and path_or_none(executable_path) is None):
            raise BrowserError("executable_path 不合法")
        self._executable_path = (
            str(path_or_none(executable_path))
            if not is_absent(executable_path) else None)
        if page_factory is not None and not callable(page_factory):
            raise BrowserError("page_factory 不合法")
        self._page_factory = page_factory
        self._channel = label_or_none(channel, 2048)
        for name, value in (("download_dir", download_dir),
                            ("storage_state_path", storage_state_path)):
            if not is_absent(value) and path_or_none(value) is None:
                raise BrowserError(f"{name} 不合法")
        self._download_dir = (
            path_or_none(download_dir) if not is_absent(download_dir)
            else None)
        self._storage_state_path = (
            path_or_none(storage_state_path)
            if not is_absent(storage_state_path) else None)
        self._lock = threading.Lock()
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._pages: List[Any] = []
        self._downloads: List[Dict[str, Any]] = []
        self._snapshot: Dict[str, Any] = {}
        # secret-hold：敏感填入值只存进程内供脱敏，永不回显/入证据/日志。
        self._held_secrets: List[str] = []
        self._evidence: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------
    def _load_storage_state(self) -> Optional[Dict[str, Any]]:
        """读回持久会话；明文 JSON（裸 cookie）拒绝载入——凭据只认
        机器绑定包装形态，解不开同样拒绝（fail-closed）。"""
        path = self._storage_state_path
        if path is None or not path.exists():
            return None
        # browser-check-c: symlink/non-regular refused and the
        # read itself bounded (stat-then-read raced past the cap).
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        except OSError as exc:
            raise BrowserError(
                "浏览器会话文件不可读，已拒绝载入") from exc
        try:
            import stat as _stat
            if not _stat.S_ISREG(os.fstat(fd).st_mode):
                raise BrowserError("浏览器会话文件形状不合格，已拒绝载入")
            raw = os.read(fd, MAX_STORAGE_STATE_BYTES + 1)
        finally:
            os.close(fd)
        if len(raw) > MAX_STORAGE_STATE_BYTES:
            raise BrowserError("浏览器会话文件过大，已拒绝载入")
        from src.security.encryption import (
            MachineBoundKeyError, is_machine_bound_payload,
            unwrap_machine_bound,
        )

        if not is_machine_bound_payload(raw):
            raise BrowserError(
                "浏览器会话文件是明文（cookie 属凭据），已拒绝载入；"
                "请删除该文件后重新登录")
        try:
            plain, _mode = unwrap_machine_bound(
                raw, purpose=SESSION_STATE_PURPOSE)
            if len(plain) > MAX_STORAGE_STATE_BYTES:
                raise BrowserError("浏览器会话文件过大，已拒绝载入")

            def _no_dupes(pairs):
                obj = {}
                for k, v in pairs:
                    if k in obj:
                        raise ValueError("duplicate key")
                    obj[k] = v
                return obj
            state = json.loads(plain.decode("utf-8"),
                               object_pairs_hook=_no_dupes,
                               parse_constant=lambda c: (_ for _ in ()).throw(
                                   ValueError(c)))
        except (MachineBoundKeyError, ValueError) as exc:
            raise BrowserError(
                "浏览器会话文件在本机解不开（可能换了机器或用户），"
                "已拒绝载入；删除该文件后重新登录") from exc
        judged = judged_storage_state(state)
        if judged is None:
            raise BrowserError("浏览器会话文件形状不合格，已拒绝载入")
        return judged

    def save_storage_state(self, path: Any = None) -> Dict[str, Any]:
        """把当前 context 的 cookie/localStorage 机器绑定包装落盘。

        原子写 + 0600；未启动/无 context 时诚实报错，不写空会话冒充。
        """
        if not is_absent(path) and path_or_none(path) is None:
            raise BrowserError("会话持久路径不合法")
        target = (path_or_none(path) if not is_absent(path)
                  else self._storage_state_path)
        if target is None:
            raise BrowserError("未配置会话持久路径（storage_state_path）")
        with self._lock:
            return self._save_storage_state_locked(target)

    def _save_storage_state_locked(self, target: Path) -> Dict[str, Any]:
        if self._context is None:
            raise BrowserError("浏览器还没启动：没有会话可保存")
        state = judged_storage_state(self._context.storage_state())
        if state is None:
            raise BrowserError("浏览器会话形状不合格，已拒绝保存")
        from src.security.encryption import wrap_machine_bound

        wrapped = wrap_machine_bound(
            json.dumps(state, ensure_ascii=False).encode("utf-8"),
            purpose=SESSION_STATE_PURPOSE)
        target.parent.mkdir(parents=True, exist_ok=True)
        # browser-check-c: predictable .tmp name followed a
        # pre-planted symlink and overwrote its target.
        import tempfile
        fd, tmp_name = tempfile.mkstemp(
            dir=str(target.parent), prefix=target.name + ".",
            suffix=".tmp")
        tmp = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(wrapped)
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass  # Windows 靠 DPAPI 本身
            os.replace(tmp, target)
        finally:
            try:
                tmp.unlink()
            except OSError:
                pass
        return {"saved": True, "cookies": len(state["cookies"]),
                "origins": len(state["origins"])}

    def _attach_page(self, page) -> bool:
        """新标签接线：SSRF 路由守卫 + 弹窗跟踪 + 下载捕获 + 关闭清理。
        处理器在 Playwright 线程回调，绝不取会话锁（调用方持锁中）。
        browser-check-c: 路由守卫挂不上 = 页面无 SSRF 守卫，拒绝
        接入（fail-closed），不再照用。"""
        if type(self._pages) is not list:
            self._pages = []
        if any(p is page for p in self._pages):
            return True
        try:
            page.route("**/*", _route_guard)
        except Exception:
            return False
        self._pages.append(page)
        try:
            page.on("popup", self._on_popup)
            page.on("download", self._on_download)
            page.on("close", lambda pg=page: self._on_page_close(pg))
        except Exception:
            # playwright-check: unwired popup events left popup
            # pages outside the SSRF route guard; refuse the page.
            self._pages = [pg for pg in self._pages if pg is not page]
            return False
        return True

    def _on_popup(self, page) -> None:
        if list_len_or_zero(self._pages) >= MAX_TABS \
                or page_like_or_none(page) is None:
            try:
                page.close()
            except Exception:
                pass
            return
        if not self._attach_page(page):
            try:
                page.close()
            except Exception:
                pass
            return
        self._page = page  # 弹窗成为当前标签，agent 立刻看得到
        self._snapshot = {}

    def _on_page_close(self, page) -> None:
        if type(self._pages) is list:
            self._pages = [p for p in self._pages if p is not page]
        if self._page is page:
            self._page = self._pages[-1] if self._pages else None
            self._snapshot = {}

    def _on_download(self, download) -> None:
        suggested = ""
        try:
            suggested = download.suggested_filename or ""
        except Exception:
            pass
        # 文件名消毒唯一权威 filename_value：basename/非法字符/
        # 保留名/尾点尾空格/字节封顶，容器不 repr 骑行。
        from src.common.filename_value import clean_download_name

        safe = clean_download_name(suggested)
        record: Dict[str, Any] = {
            "filename": safe, "url": "", "saved": False, "path": "",
            "size_bytes": None, "failure": "",
        }
        try:
            record["url"] = page_url_or_empty(download.url)
        except Exception:
            pass
        if self._download_dir is not None:
            try:
                self._download_dir.mkdir(parents=True, exist_ok=True)
                stem = Path(safe).stem
                suffix = Path(safe).suffix
                target = None
                # playwright-check: exists() is False for a dangling
                # symlink, so save_as followed it and wrote outside
                # the download dir. Claim the name O_EXCL first.
                for counter in range(0, 1001):
                    name = safe if counter == 0 else \
                        f"{stem} ({counter}){suffix}"
                    candidate = self._download_dir / name
                    try:
                        fd = os.open(
                            candidate,
                            os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    except FileExistsError:
                        continue
                    os.close(fd)
                    target = candidate
                    break
                if target is None:
                    raise BrowserError("下载目录同名文件过多")
                try:
                    download.save_as(str(target))
                except Exception:
                    try:
                        target.unlink()
                    except OSError:
                        pass
                    raise
                record.update(saved=True, path=str(target),
                              filename=target.name,
                              size_bytes=target.stat().st_size)
            except Exception as exc:  # noqa: BLE001 - 只留类型名不回吐
                record["failure"] = type(exc).__name__
        else:
            try:
                failure = download.failure()
                record["failure"] = (
                    failure_text_or_empty(self._redact_text(failure))
                    or "未配置下载目录，未落盘")
            except Exception:
                record["failure"] = "未配置下载目录，未落盘"
        judged = download_record_or_none(record)
        if judged is not None:
            if type(self._downloads) is not list:
                self._downloads = []
            self._downloads.append(judged)
            del self._downloads[:-MAX_DOWNLOAD_RECORDS]

    def _launch(self, playwright):
        """启动 chromium：指定 executable/channel 只试它；否则自带 →
        msedge → chrome 依次回退，全败才诚实报错（汇总各路原因）。"""
        base: Dict[str, Any] = {"headless": self._headless}
        if self._executable_path:
            return playwright.chromium.launch(
                executable_path=self._executable_path, **base)
        channels: List[Optional[str]] = (
            [self._channel] if self._channel else [None, "msedge", "chrome"])
        errors = []
        for channel in channels:
            try:
                kwargs = dict(base)
                if channel:
                    kwargs["channel"] = channel
                return playwright.chromium.launch(**kwargs)
            except Exception as exc:  # noqa: BLE001 - 逐路回退
                errors.append(f"{channel or 'chromium'}: "
                              f"{type(exc).__name__}")
        raise BrowserError("浏览器启动失败：" + "；".join(errors)[:500])

    def _ensure(self):
        """启动浏览器（只启动一次）；未装 Playwright / 无头壳缺失时诚实报错。"""
        if self._page is not None:
            return self._page
        if self._page_factory is not None:
            page = page_like_or_none(self._page_factory())
            if page is None:
                raise BrowserError("浏览器页面形状不合格，未启动")
            if not self._attach_page(page):
                raise BrowserError("浏览器页面守卫挂载失败，未启动")
            self._page = page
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
                self._context = (
                    contexts[0] if contexts
                    else self._browser.new_context(accept_downloads=True))
                pages = self._context.pages
                if type(pages) is list:
                    for page in pages[:MAX_TABS]:
                        if page_like_or_none(page) is not None:
                            self._attach_page(page)
                self._page = (
                    self._pages[0] if self._pages
                    else self._context.new_page())
                if not self._attach_page(self._page):
                    raise BrowserError("浏览器页面守卫挂载失败，未启动")
            else:
                self._browser = self._launch(self._playwright)
                context_kwargs: Dict[str, Any] = {"accept_downloads": True}
                if self._profile_base is not None:
                    # 每 Space/员工隔离目录（be-suggest-c）；会话文件仍走
                    # 机器绑定包装（明文 cookie 拒载），下载落隔离目录。
                    from src.gateway.be_suggest_c import browser_profile_dirs
                    dirs = browser_profile_dirs(
                        Path(self._profile_base), space_id=self._space_id,
                        agent_id=self._agent_id)
                    dirs["downloads"].mkdir(parents=True, exist_ok=True)
                    if self._download_dir is None:
                        self._download_dir = dirs["downloads"]
                    if self._storage_state_path is None:
                        self._storage_state_path = dirs["storage_state"]
                    context_kwargs["downloads_path"] = str(
                        self._download_dir)
                storage_state = self._load_storage_state()
                if storage_state is not None:
                    context_kwargs["storage_state"] = storage_state
                self._context = self._browser.new_context(**context_kwargs)
                self._page = self._context.new_page()
                if not self._attach_page(self._page):
                    raise BrowserError("浏览器页面守卫挂载失败，未启动")
        except BrowserError:
            self.close()
            raise
        except Exception as exc:
            self.close()
            raise BrowserError(
                f"浏览器启动失败：{type(exc).__name__}") from exc
        return self._page

    def close(self) -> None:
        """关掉全部标签/context/browser/Playwright（已关则无操作）。
        配置了会话持久时先保存 storage_state（失败不拦关闭）。"""
        # close-check: garbage _pages crashed / iterated text;
        # garbage context/browser/playwright handles judged.
        from src.common.close_value import close_all_quietly, close_quietly, items_list
        if getattr(self, "_storage_state_path", None) is not None \
                and getattr(self, "_context", None) is not None:
            try:
                self._save_storage_state_locked(self._storage_state_path)
            except Exception:
                pass
        close_all_quietly(items_list(getattr(self, "_pages", None)))
        close_quietly(getattr(self, "_context", None))
        close_quietly(getattr(self, "_browser", None))
        pw = getattr(self, "_playwright", None)
        stop = getattr(pw, "stop", None) if pw is not None else None
        if callable(stop):
            try:
                stop()
            except Exception:
                pass
        self._page = None
        self._pages = []
        self._snapshot = {}
        self._context = None
        self._browser = None
        self._playwright = None

    @property
    def started(self) -> bool:
        """浏览器是否已经启动（测试用；不触发启动）。"""
        return self._page is not None

    def state(self) -> Dict[str, Any]:
        """当前状态（不触发启动）：未启动诚实报 started=False。"""
        if self._page is None:
            return {"started": False, "url": "", "title": "",
                    "tabs": 0,
                    "downloads": list_len_or_zero(self._downloads)}
        with self._lock:
            if self._page is None:
                return {"started": False, "url": "", "title": "",
                        "tabs": 0,
                        "downloads": list_len_or_zero(self._downloads)}
            return self._redact_obj(
                {"started": True, "url": _page_url(self._page),
                 "title": _page_title(self._page),
                 "tabs": list_len_or_zero(self._pages),
                 "downloads": list_len_or_zero(self._downloads)})

    def _hold_secret(self, value: str) -> None:
        if type(self._held_secrets) is not list:
            self._held_secrets = []
        if (type(value) is str and value
                and value not in self._held_secrets):
            self._held_secrets.append(value)
            del self._held_secrets[:-128]

    def _secrets(self) -> list:
        held = getattr(self, "_held_secrets", None)
        if type(held) is not list:
            return []
        return [s for s in held[:128] if type(s) is str and s]

    def _redact_text(self, text: Any) -> Any:
        if type(text) is not str or not self._secrets():
            return text
        for secret in self._secrets():
            text = text.replace(secret, REDACTED)
        return text

    def _redact_obj(self, obj: Any) -> Any:
        """递归脱敏出口结构（dict/list/str）：held secret 出现在
        URL/title/links/href/downloads/流水任一字段都不回模型上下文。
        返回副本，不改会话内原值（快照 selector 等内部定位不受影响）。"""
        # browser-check-c: exact containers, bounded depth/nodes,
        # cycle-safe (evil dict/set hooks and RecursionError rode
        # the exit path before).
        return self._redact_bounded(obj, 0, set(), [0])

    def _redact_bounded(self, obj, depth, seen, budget):
        budget[0] += 1
        if depth > 20 or budget[0] > 10000:
            return REDACTED
        if type(obj) is str:
            return self._redact_text(obj)
        if type(obj) in (bytes, bytearray):
            out = bytes(obj)
            for secret in self._secrets():
                out = out.replace(secret.encode("utf-8", "ignore"),
                                  REDACTED.encode())
            return out
        if type(obj) is dict:
            if id(obj) in seen:
                return REDACTED
            seen = seen | {id(obj)}
            return {self._redact_bounded(k, depth + 1, seen, budget):
                    self._redact_bounded(v, depth + 1, seen, budget)
                    for k, v in list(obj.items())[:200]}
        if type(obj) in (set, frozenset):
            if id(obj) in seen:
                return REDACTED
            seen = seen | {id(obj)}
            return type(obj)(
                self._redact_bounded(v, depth + 1, seen, budget)
                for v in list(obj)[:200])
        if type(obj) in (list, tuple):
            if id(obj) in seen:
                return REDACTED
            seen = seen | {id(obj)}
            return [self._redact_bounded(v, depth + 1, seen, budget)
                    for v in list(obj)[:500]]
        return obj

    def _record(self, action: str, ok: bool,
                detail: Optional[Dict[str, Any]] = None) -> None:
        """evidence 证据包记一条。detail 只许已脱敏字段（调用方保证
        不带填入值）；环形保留最近 MAX_EVIDENCE_ACTIONS 条。"""
        entry = {"ts": time.time(),
                 "action": label_or_none(action, 64) or "",
                 "ok": ok is True}
        if type(detail) is dict:
            entry.update(self._redact_obj(detail))
        if type(self._evidence) is not list:
            self._evidence = []
        self._evidence.append(entry)
        del self._evidence[:-MAX_EVIDENCE_ACTIONS]

    def evidence(self) -> Dict[str, Any]:
        """browser evidence 证据包：动作流水（无值）+ 下载 + 标签数。
        未启动也如实回空包，不触发启动。"""
        with self._lock:
            actions = judged_evidence(self._evidence)
            downloads = judged_downloads(self._downloads)
            return self._redact_obj({
                "actions": actions,
                "action_count": len(actions),
                "downloads": downloads,
                "tabs": list_len_or_zero(self._pages),
                "held_secrets": list_len_or_zero(self._held_secrets),
            })

    def tabs(self) -> Dict[str, Any]:
        """全部标签（index/url/title/active）；未启动诚实报空。"""
        with self._lock:
            out = []
            pages = self._pages if type(self._pages) is list else []
            for index, page in enumerate(pages[:MAX_TABS]):
                out.append({"index": index, "url": _page_url(page),
                            "title": _page_title(page),
                            "active": page is self._page})
            return self._redact_obj({"tabs": out, "count": len(out)})

    def switch_tab(self, index: int) -> Dict[str, Any]:
        with self._lock:
            index = index_or_none(index)
            pages = self._pages if type(self._pages) is list else []
            if index is None or not 0 <= index < len(pages):
                raise BrowserError("标签编号不存在")
            self._page = pages[index]
            self._snapshot = {}
            try:
                self._page.bring_to_front()
            except Exception:
                pass
            return self._redact_obj(
                {"index": index, "url": _page_url(self._page),
                 "title": _page_title(self._page)})

    def close_tab(self, index: int) -> Dict[str, Any]:
        with self._lock:
            index = index_or_none(index)
            pages = self._pages if type(self._pages) is list else []
            if index is None or not 0 <= index < len(pages):
                raise BrowserError("标签编号不存在")
            if len(pages) <= 1:
                raise BrowserError("只剩一个标签，不能关（关会话请用关闭浏览器）")
            page = pages[index]
            try:
                page.close()  # close 事件清理 _pages/_page
            except Exception as exc:
                raise BrowserError(
                    f"关闭标签失败：{type(exc).__name__}") from exc
            if type(self._pages) is list and any(
                    p is page for p in self._pages):
                self._on_page_close(page)
            return self._redact_obj(
                {"closed": index,
                 "tabs": list_len_or_zero(self._pages),
                 "url": _page_url(self._page) if self._page else ""})

    def downloads(self) -> Dict[str, Any]:
        """本会话下载记录（文件名/落盘路径/大小/失败原因）。"""
        downloads = judged_downloads(self._downloads)
        return self._redact_obj(
            {"downloads": downloads, "count": len(downloads)})

    def screenshot_png(self) -> bytes:
        """当前页真截图（PNG 字节）。未启动/无页面诚实报错，不触发启动。"""
        with self._lock:
            if self._page is None:
                raise BrowserError("浏览器还没启动：先打开一个网页再看画面")
            try:
                data = screenshot_png_or_none(
                    self._page.screenshot(type="png"))
            except Exception as exc:
                raise BrowserError(
                    f"浏览器截图失败：{type(exc).__name__}") from exc
            if data is None:
                raise BrowserError("浏览器截图形状不合格")
            return data

    # ------------------------------------------------------------------
    # 读动作（无审批）
    # ------------------------------------------------------------------
    def navigate(self, url: str,
                 wait_until: str = "domcontentloaded") -> Dict[str, Any]:
        """打开 URL，返回标题/状态。只认 http/https。
        wait_until 为 Playwright 等待策略（commit/domcontentloaded/
        load/networkidle），非法值拒绝、不猜。"""
        target = url_or_none(url)
        if target is None:
            raise BrowserError("链接不合法，已拒绝打开。")
        parsed = urlparse(target)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            # 不回吐原链接：javascript:/带凭据链接可能含敏感值。
            raise BrowserError("只打开 http/https 链接，已拒绝打开。")
        if parsed.username or parsed.password:
            raise BrowserError("链接里不能带用户名或密码，已拒绝打开。")
        if exact_choice_or_none(wait_until, WAIT_UNTIL_STATES) is None:
            raise BrowserError(
                f"wait_until 只认 {WAIT_UNTIL_STATES}，已拒绝")
        _assert_browsable(target)
        with self._lock:
            page = self._ensure()
            try:
                response = page.goto(
                    target,
                    wait_until=wait_until,
                    timeout=NAVIGATE_TIMEOUT_MS,
                )
            except Exception as exc:
                raise BrowserError(
                    f"打开链接失败：{type(exc).__name__}") from exc
            self._snapshot = {}
            try:
                raw_status = getattr(response, "status", None)
            except Exception:
                raw_status = None
            status = http_status_or_none(raw_status)
            self._record("navigate", True, {
                "url": _page_url(page), "status": status})
            return self._redact_obj({
                "url": _page_url(page),
                "title": _page_title(page),
                "status": status,
                "tabs": list_len_or_zero(self._pages),
            })

    def wait_for(self, selector: str = "", text: str = "",
                 state: str = "visible",
                 timeout_ms: int = ACTION_TIMEOUT_MS) -> Dict[str, Any]:
        """等元素（selector）或文本出现/消失（Playwright 原生等待）。
        超时诚实报错；timeout 钳制 100..30000ms。"""
        if exact_choice_or_none(state, WAIT_STATES) is None:
            raise BrowserError(f"state 只认 {WAIT_STATES}，已拒绝")
        if not is_absent(selector) and selector_or_none(selector) is None:
            raise BrowserError("selector 不合法")
        if not is_absent(text) and browser_text_or_none(text, 4096) is None:
            raise BrowserError("text 不合法")
        selector = selector_or_none(selector) or ""
        text = browser_text_or_none(text, 4096) or ""
        if not selector and not text:
            raise BrowserError("wait 需要 selector 或 text")
        timeout = timeout_ms_or_none(timeout_ms, ACTION_TIMEOUT_MS)
        if timeout is None:
            raise BrowserError("timeout_ms 不合法")
        with self._lock:
            page = self._ensure()
            locator = (page.locator(selector).first if selector
                       else page.get_by_text(text, exact=False).first)
            try:
                locator.wait_for(state=state, timeout=timeout)
            except Exception as exc:
                raise BrowserError(
                    f"等待超时（{state}）") from exc
            return self._redact_obj(
                {"url": _page_url(page), "title": _page_title(page),
                 "waited": selector or text, "state": state})

    def read(self, selector: str = "") -> Dict[str, Any]:
        """读当前页：标题 + 正文 + 链接。未打开页面时诚实报错。"""
        if not is_absent(selector) and selector_or_none(selector) is None:
            raise BrowserError("selector 不合法")
        selector = selector_or_none(selector) or ""
        with self._lock:
            page = self._ensure()
            if not _page_url(page) or _page_url(page) == "about:blank":
                raise BrowserError(
                    "还没有打开页面：先用 browser_navigate 打开一个链接"
                )
            try:
                if selector:
                    locator = self._strict_locator(page, selector)
                    text = locator.inner_text(timeout=ACTION_TIMEOUT_MS)
                    links: List[Dict[str, str]] = []
                else:
                    body = page.locator("body")
                    body_count = locator_count_or_none(body.count())
                    text = body.inner_text(timeout=ACTION_TIMEOUT_MS) \
                        if body_count else ""
                    links = judged_links(
                        page.locator("a[href]").evaluate_all(
                            "(els) => els.slice(0, 50).map((a) => ({"
                            "text: (a.innerText || '').trim().slice(0, 120), "
                            "href: a.href}))"
                        ))
            except BrowserError:
                raise
            except Exception as exc:
                raise BrowserError(
                    f"读取页面失败：{type(exc).__name__}") from exc
                if links is None:
                    raise BrowserError("页面链接形状不合格")
            if type(text) is not str:
                raise BrowserError("页面正文形状不合格")
            truncated = len(text) > MAX_TEXT_CHARS
            elements = [] if selector else self._elements_locked(page)
            return self._redact_obj({
                "url": _page_url(page),
                "title": _page_title(page),
                "text": text[:MAX_TEXT_CHARS],
                "text_truncated": truncated,
                "links": links[:MAX_LINKS],
                "elements": elements,
                "tabs": list_len_or_zero(self._pages),
                "downloads": judged_downloads(self._downloads),
            })

    def _elements_locked(self, page) -> List[Dict[str, Any]]:
        try:
            elements = judged_elements(
                page.evaluate(_ELEMENTS_JS, MAX_ELEMENTS))
        except Exception as exc:
            raise BrowserError(
                f"读取页面元素失败：{type(exc).__name__}") from exc
        if elements is None:
            raise BrowserError("页面元素形状不合格")
        for item in elements:
            verdict = classify_sensitive_field({
                "type": item.get("type"),
                "autocomplete": item.get("autocomplete"),
                "name": item.get("name_attr"),
                "id": item.get("id_attr"),
                "label": item.get("label"),
                "placeholder": item.get("placeholder"),
            })
            item["sensitive"] = verdict["sensitive"]
            item["sensitive_kind"] = verdict["kind"]
        # 快照内部保留原 selector 供编号定位；出口全字段脱敏副本
        # （href/placeholder/name_attr/id_attr/selector 同口径）。
        self._snapshot = {"url": _page_url(page),
                          "elements": [dict(i) for i in elements]}
        return self._redact_obj(elements)

    def elements(self) -> Dict[str, Any]:
        """可见可交互元素编号快照（页面理解原语）。index 供
        click/fill 按编号动作，只在同一 URL 最近快照内有效。"""
        with self._lock:
            page = self._ensure()
            if not _page_url(page) or _page_url(page) == "about:blank":
                raise BrowserError(
                    "还没有打开页面：先用 browser_navigate 打开一个链接")
            return self._redact_obj(
                {"url": _page_url(page), "title": _page_title(page),
                 "elements": self._elements_locked(page)})

    def _strict_locator(self, page, selector: str):
        """selector 必须恰好命中一个元素：0 个找不到、多个多义拒绝，
        绝不静默 .first 猜一个点下去。"""
        locator = page.locator(selector)
        try:
            count = locator_count_or_none(locator.count())
        except Exception as exc:
            raise BrowserError(
                f"元素计数失败，已拒绝行动：{type(exc).__name__}") from exc
        if count is None:
            raise BrowserError("元素计数形状不合格，已拒绝行动")
        if count == 0:
            raise BrowserError("找不到元素")
        if count > 1:
            raise BrowserError(
                f"元素不唯一：命中 {count} 个，"
                "请用 browser_read 的编号或更精确的 selector")
        return locator.first

    @staticmethod
    def _identity_matches(locator, item: Dict[str, Any]) -> bool:
        try:
            current = locator.evaluate(
                "(e) => { const t = (e.getAttribute('type') || '')"
                ".toLowerCase(); const b = e.tagName === 'BUTTON' ||"
                " (e.tagName === 'INPUT' && ['submit','button','image',"
                "'reset'].includes(t)); return {"
                "tag: e.tagName.toLowerCase(),"
                " text: (e.innerText || (b ? e.value : '') || '')"
                ".trim().slice(0, 120)}; }")
        except Exception:
            return False
        if type(current) is not dict or type(item) is not dict:
            return False
        return (page_title_or_empty(current.get("tag"))
                == page_title_or_empty(item.get("tag"))
                and page_title_or_empty(current.get("text"))
                == page_title_or_empty(item.get("text")))

    def _resolve_index_locked(self, page, index: int):
        """编号 → locator。cssPath 命中唯一且身份一致直接用；断裂
        （DOM 变动致路径失效/身份不符）时语义自愈：依次试 Playwright
        get_by_role / get_by_label / get_by_placeholder / get_by_text，
        仅唯一命中且身份一致才接受，多义绝不猜。返回 (locator, healed)。"""
        snap = self._snapshot if type(self._snapshot) is dict else {}
        if not snap or snap.get("url") != _page_url(page):
            raise BrowserError(
                "元素编号已过期（页面已变化）：先 browser_read 重新编号")
        elements = judged_elements(snap.get("elements"))
        if elements is None:
            raise BrowserError("元素编号不存在（先 browser_read）")
        index = index_or_none(index)
        if index is None or not 0 <= index < len(elements):
            raise BrowserError("元素编号不存在（先 browser_read）")
        item = elements[index]
        if not item["selector"]:
            raise BrowserError("元素编号不存在（先 browser_read）")
        primary = page.locator(item["selector"])
        try:
            primary_count = locator_count_or_none(primary.count())
        except Exception:
            primary_count = None
        if primary_count == 1 \
                and self._identity_matches(primary.first, item):
            return primary.first, False
        builders = []
        if item.get("role") and item.get("name"):
            builders.append(lambda: page.get_by_role(
                item["role"], name=item["name"], exact=True))
        if item.get("label"):
            builders.append(
                lambda: page.get_by_label(item["label"], exact=True))
        if item.get("placeholder"):
            builders.append(lambda: page.get_by_placeholder(
                item["placeholder"], exact=True))
        if item.get("text"):
            builders.append(
                lambda: page.get_by_text(item["text"], exact=True))
        candidates = []
        for build in builders:
            try:
                candidates.append(build())
            except Exception:
                continue
        for candidate in candidates:
            try:
                if locator_count_or_none(candidate.count()) == 1 \
                        and self._identity_matches(
                            candidate.first, item):
                    return candidate.first, True
            except Exception:
                continue
        raise BrowserError(
            "编号元素已不在页面上（自愈也无唯一匹配）："
            "先 browser_read 重新编号")

    # ------------------------------------------------------------------
    # 写动作（会话内状态，不对外提交；提交控件除外）
    # ------------------------------------------------------------------
    @staticmethod
    def _judge_selector_index(selector, index, action):
        """selector/index 形状判定：垃圾拒绝，bool 编号不行动。"""
        if not is_absent(selector) and selector_or_none(selector) is None:
            raise BrowserError("selector 不合法")
        if index is not None and index_or_none(index) is None:
            raise BrowserError("元素编号不合法")
        selector = selector_or_none(selector) or ""
        if not selector and index is None:
            raise BrowserError(f"{action} 需要 selector 或 index")
        return selector, index

    def click(self, selector: str = "",
              index: Optional[int] = None) -> Dict[str, Any]:
        """点一个元素（selector 或 browser_read 的 index 二选一）。
        撞上提交控件只报 approval_required，绝不点下去。"""
        selector, index = self._judge_selector_index(
            selector, index, "click")
        with self._lock:
            page = self._ensure()
            healed = False
            if index is not None:
                locator, healed = self._resolve_index_locked(page, index)
            else:
                locator = self._strict_locator(page, selector)
            try:
                locator.wait_for(state="visible",
                                 timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"元素不可见：{type(exc).__name__}") from exc
            # browser-check-c: garbage verdicts ([], "", 0, None)
            # read non-submit and clicked a submit control without
            # approval; only exact False may click.
            try:
                verdict = submit_verdict_or_none(
                    locator.evaluate(_IS_SUBMIT_JS))
            except Exception:
                verdict = None
            if verdict is not False:
                raise _ApprovalRequired(
                    "这是提交控件，不能直接点：先填好表单，再用 "
                    "browser_submit + 已批的 approval_id 提交"
                )
            try:
                href = locator.evaluate(_HREF_JS)
            except Exception:  # noqa: BLE001 - 验不了 href fail-closed
                href = {"unverified": True}
            if href_blocked(href):
                raise BrowserError(
                    "这个链接是脚本/本地文件链接，出于安全已拒绝点击。")
            try:
                locator.click(timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"点击失败：{type(exc).__name__}") from exc
            try:
                page.wait_for_load_state(
                    "domcontentloaded", timeout=ACTION_TIMEOUT_MS
                )
            except Exception:
                pass  # 单页内点击不导航是正常的，不当失败
            self._record("click", True,
                         {"url": _page_url(page), "healed": healed})
            return self._redact_obj(
                {"url": _page_url(page), "title": _page_title(page),
                 "healed": healed,
                 "tabs": list_len_or_zero(self._pages),
                 "downloads": judged_downloads(self._downloads)})

    def fill(self, selector: str = "", value: str = "",
             index: Optional[int] = None) -> Dict[str, Any]:
        """给输入框填值（selector 或 index 二选一；只改会话内
        状态，不提交）。"""
        selector, index = self._judge_selector_index(
            selector, index, "fill")
        if browser_text_or_none(value) is None:
            raise BrowserError("fill value 不合法")
        with self._lock:
            page = self._ensure()
            healed = False
            if index is not None:
                locator, healed = self._resolve_index_locked(page, index)
            else:
                locator = self._strict_locator(page, selector)
            try:
                locator.wait_for(state="visible",
                                 timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"元素不可见：{type(exc).__name__}") from exc
            try:
                meta = locator.evaluate(_FIELD_META_JS)
            except Exception:  # noqa: BLE001 - 取不到元数据按敏感处理
                meta = {"type": "password"}
            verdict = classify_sensitive_field(meta)
            sensitive = verdict["sensitive"] is True
            if sensitive:
                # secret-hold：先扣住再填，后续 read/elements/证据全脱敏；
                # 返回值永不回显（vault_ref 注入的值同样不回模型上下文）。
                self._hold_secret(value)
            try:
                locator.fill(value, timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"填入失败：{type(exc).__name__}") from exc
            try:
                actual = locator.input_value(timeout=ACTION_TIMEOUT_MS)
            except Exception:  # noqa: BLE001 - 非 input 元素 fill 成功即算
                actual = value
            self._record("fill", True, {
                "url": _page_url(page), "sensitive": sensitive,
                "sensitive_kind": verdict["kind"],
                "value_length": len(value or "")})
            return self._redact_obj({
                "url": _page_url(page),
                "selector": selector,
                "value": REDACTED if sensitive
                else self._redact_text(
                    browser_text_or_none(actual) or ""),
                "redacted": sensitive,
                "sensitive": sensitive,
                "sensitive_kind": verdict["kind"],
                "filled": True,
                "healed": healed,
            })

    def select_option(self, selector: str = "", value: str = "",
                      index: Optional[int] = None) -> Dict[str, Any]:
        """下拉框选值（Playwright select_option，按 value 或 label）。
        只改会话内状态，不提交；多义/找不到拒绝。"""
        selector, index = self._judge_selector_index(
            selector, index, "select")
        if browser_text_or_none(value, 4096) is None or value == "":
            raise BrowserError("select 需要 value（选项值或标签）")
        with self._lock:
            page = self._ensure()
            healed = False
            if index is not None:
                locator, healed = self._resolve_index_locked(page, index)
            else:
                locator = self._strict_locator(page, selector)
            try:
                locator.wait_for(state="visible",
                                 timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"元素不可见：{type(exc).__name__}") from exc
            try:
                chosen = locator.select_option(
                    value=value, timeout=ACTION_TIMEOUT_MS)
            except Exception:
                try:
                    chosen = locator.select_option(
                        label=value, timeout=ACTION_TIMEOUT_MS)
                except Exception as exc:
                    raise BrowserError(
                        "下拉框没有这个选项") from exc
            self._record("select", True, {"url": _page_url(page)})
            return self._redact_obj(
                {"url": _page_url(page),
                 "selected": chosen_values(chosen), "healed": healed})

    def _find_submit_locked(self, page):
        """页内第一个真提交控件（form 关联）；表单外 submit 形状
        元素点下去不提交，跳过继续找，全无返回 None。"""
        for sel in (_SUBMIT_SELECTOR, "form button:not([type])"):
            group = page.locator(sel)
            try:
                count = index_or_none(group.count())
            except Exception:  # noqa: BLE001
                continue
            if count is None:
                continue
            for i in range(min(count, 20)):
                cand = group.nth(i) if hasattr(group, "nth") else group.first
                try:
                    if submit_verdict_or_none(
                            cand.evaluate(_IS_SUBMIT_JS)) is True:
                        return cand
                except Exception:  # noqa: BLE001 - 验不了跳过
                    continue
        return None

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
        if not is_absent(selector) and selector_or_none(selector) is None:
            raise BrowserError("selector 不合法")
        selector = selector_or_none(selector) or ""
        approval_id = label_or_none(approval_id, 512)
        approval_id = approval_id.strip() if approval_id else ""
        ok, status, error, record, resolved_store = (
            _verify_browser_approval_record(approval_id, store=store))
        if not ok:
            with self._lock:
                self._record("submit", False,
                             {"approval_id": approval_id, "status": status})
            raise _ApprovalRequired(error, status=status)
        with self._lock:
            page = self._ensure()
            if selector:
                locator = self._strict_locator(page, selector)
            else:
                locator = self._find_submit_locked(page)
                if locator is None:
                    raise BrowserError("当前页面找不到提交控件")
            try:
                locator.wait_for(state="visible",
                                 timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"元素不可见：{type(exc).__name__}") from exc
            # 审批只授权提交表单，不授权点任意元素：给定 selector
            # 指向非提交控件（删除/普通按钮等）拒绝且不消费审批单。
            try:
                # "false" string read True and the approved submit
                # clicked a delete button (browser-check-c).
                is_submit = submit_verdict_or_none(
                    locator.evaluate(_IS_SUBMIT_JS)) is True
            except Exception:  # noqa: BLE001 - 验不了形状 fail-closed
                is_submit = False
            if not is_submit:
                self._record("submit", False, {
                    "approval_id": approval_id,
                    "status": "not_submit_control"})
                raise _ApprovalRequired(
                    "这个元素不是表单提交控件，未提交、审批单未消费："
                    "请指向真正的提交按钮",
                    status="not_submit_control")
            # 一次批准只提交一次：控件已定位、点击前原子消费
            # （approved -> executed）；并发/重放的第二单在此拒绝，
            # 绝不点下去。点击本身失败审批已消费，须重新申请
            # （与对外发送面同口径，不假装可重试同一单）。
            consumed = _consume_browser_approval(
                approval_id, record, resolved_store)
            if not consumed:
                self._record("submit", False, {
                    "approval_id": approval_id,
                    "status": "approval_already_executed"})
                raise _ApprovalRequired(
                    "这条批准已被消费（已提交或绑定不符），"
                    "一次批准只能提交一次，未提交",
                    status="approval_already_executed")
            try:
                locator.click(timeout=ACTION_TIMEOUT_MS)
            except Exception as exc:
                raise BrowserError(
                    f"提交点击失败：{type(exc).__name__}") from exc
            try:
                page.wait_for_load_state(
                    "domcontentloaded", timeout=ACTION_TIMEOUT_MS
                )
            except Exception:
                pass
            self._record("submit", True, {
                "url": _page_url(page), "approval_id": approval_id})
            return self._redact_obj({
                "url": _page_url(page),
                "title": _page_title(page),
                "submitted": True,
                "approval_id": approval_id,
            })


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
        if not isinstance(_default_session, BrowserSession):
            raise BrowserError("默认浏览器会话形状不合格")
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

    def __init__(self, bot_id: str, *, space_id: str = "",
                 agent_id: str = "") -> None:
        from concurrent.futures import ThreadPoolExecutor

        if identity_or_none(bot_id) is None:
            raise BrowserError("bot_id 不合法")
        for name, value in (("space_id", space_id),
                            ("agent_id", agent_id)):
            if not is_absent(value) and identity_or_none(value) is None:
                raise BrowserError(f"{name} 不合法")
        self.bot_id = identity_or_none(bot_id)
        self.space_id = identity_or_none(space_id) or ""
        self.agent_id = identity_or_none(agent_id) or self.bot_id
        # 会话持久与下载按 Bot 隔离落数据根（目录名取 bot_id 哈希，
        # 不暴露/不穿越）；无数据根时纯内存，不悄悄写别处。
        download_dir = storage_state_path = None
        try:
            from src.common.data_paths import data_root

            root = data_root()
        except Exception:
            root = None
        root = path_or_none(root) if root is not None else None
        if root is not None:
            key = hashlib.sha256(
                self.bot_id.encode("utf-8")).hexdigest()[:16]
            download_dir = Path(root) / "browser-downloads" / key
            storage_state_path = (
                Path(root) / "browser-sessions" / f"{key}.state")
        self._session = BrowserSession(
            download_dir=download_dir,
            storage_state_path=storage_state_path,
            space_id=self.space_id, agent_id=self.agent_id,
            profile_base=root)
        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix=f"bot-browser-{self.bot_id[:12]}")
        self._closed = False

    def _run(self, fn, timeout: float):
        from src.common.close_value import closed_flag
        if closed_flag(getattr(self, "_closed", False)):
            raise BrowserError("浏览器会话已关闭")
        judged_timeout = run_timeout_or_none(timeout)
        if judged_timeout is None or not callable(fn):
            raise BrowserError("浏览器操作参数不合法")
        try:
            return self._executor.submit(fn).result(
                timeout=judged_timeout)
        except BrowserError:
            raise
        except Exception as exc:
            raise BrowserError(
                f"浏览器操作失败：{type(exc).__name__}") from exc

    @property
    def started(self) -> bool:
        try:
            return getattr(self._session, "started", False) is True
        except Exception:
            return False

    def navigate(self, url: str) -> Dict[str, Any]:
        return self._run(lambda: self._session.navigate(url), 60)

    def call(self, fn, timeout: float = 60):
        """在会话专属线程执行 fn(session)（Space 隔离工具面入口）。"""
        return self._run(lambda: fn(self._session), timeout)

    def evidence(self) -> Dict[str, Any]:
        return self._run(self._session.evidence, 15)

    def tabs(self) -> Dict[str, Any]:
        return self._run(self._session.tabs, 15)

    def downloads(self) -> Dict[str, Any]:
        return self._run(self._session.downloads, 15)

    def state(self) -> Dict[str, Any]:
        if not self.started:
            return {"started": False, "url": "", "title": ""}
        return self._run(self._session.state, 15)

    def screenshot_png(self) -> bytes:
        return self._run(self._session.screenshot_png, 20)

    def close(self) -> None:
        # close-check: _closed="false" faked closed; garbage
        # executor/session crashed close.
        from src.common.close_value import closed_flag
        if closed_flag(getattr(self, "_closed", False)):
            return
        self._closed = True
        executor = getattr(self, "_executor", None)
        session = getattr(self, "_session", None)
        submit = getattr(executor, "submit", None)
        close = getattr(session, "close", None)
        if callable(submit) and callable(close):
            try:
                submit(close).result(timeout=15)
            except Exception:
                pass
        shutdown = getattr(executor, "shutdown", None)
        if callable(shutdown):
            try:
                shutdown(wait=False)
            except Exception:
                pass


_bot_sessions: Dict[str, BotBrowserHandle] = {}
_bot_sessions_lock = threading.Lock()


def _bot_session_key(bot_id: str, space_id: str = "") -> str:
    # Session identity judgement delegates to session_value
    # (session-check-b续): a list bot id previously became the
    # repr session "['bot1']", and a falsy non-string space
    # (0/False) silently dropped Space isolation entirely.
    from src.common.session_value import session_id_or_none

    bot = session_id_or_none(bot_id)
    if bot is None:
        raise BrowserError("bot_id 不合法")
    if is_absent(space_id):
        return bot
    space = session_id_or_none(space_id)
    if space is None:
        raise BrowserError("space_id 不合法")
    from src.gateway.be_suggest_c import browser_isolation_key
    return browser_isolation_key(space_id=space, agent_id=bot)


def get_bot_session(bot_id: str, *, space_id: str = "") -> BotBrowserHandle:
    """取（或懒建）某 Bot 的专属浏览器句柄；Space 不同会话不同。"""
    key = _bot_session_key(bot_id, space_id)
    from src.common.session_value import session_id_or_none

    with _bot_sessions_lock:
        if type(_bot_sessions) is not dict:
            raise BrowserError("浏览器会话注册表形状不合格")
        sess = _bot_sessions.get(key)
        if sess is None:
            if len(_bot_sessions) >= 512:
                raise BrowserError("浏览器会话过多，已拒绝新建")
            sess = BotBrowserHandle(
                key,
                space_id=session_id_or_none(space_id) or "",
                agent_id=session_id_or_none(bot_id) or "")
            _bot_sessions[key] = sess
        return sess


def bot_session_state(bot_id: str, *, space_id: str = "") -> Dict[str, Any]:
    """某 Bot 浏览器状态；从未建过会话 = 未启动（不为查询而建）。"""
    key = _bot_session_key(bot_id, space_id)
    with _bot_sessions_lock:
        sess = (_bot_sessions.get(key)
                if type(_bot_sessions) is dict else None)
    if sess is None:
        return {"bot_id": key, "started": False, "url": "", "title": ""}
    state = sess.state()
    if type(state) is not dict:
        return {"bot_id": key, "started": False, "url": "", "title": ""}
    return {"bot_id": key,
            "started": state.get("started") is True,
            "url": page_url_or_empty(state.get("url")),
            "title": page_title_or_empty(state.get("title"))}


def close_bot_session(bot_id: str, *, space_id: str = "") -> bool:
    """关掉并移除某 Bot 的浏览器会话；本来没有返回 False。"""
    key = _bot_session_key(bot_id, space_id)
    with _bot_sessions_lock:
        sess = (_bot_sessions.pop(key, None)
                if type(_bot_sessions) is dict else None)
    if sess is None:
        return False
    # shutdown-check: garbage session popped but never proved closed.
    from src.common.shutdown_value import close_callable_or_none

    close = close_callable_or_none(sess)
    if close is None:
        return False
    try:
        close()
    except Exception:  # noqa: BLE001 - one bad session, honest False
        return False
    return True


def close_all_bot_sessions() -> None:
    """关掉全部 per-bot 会话（进程退出 / 测试清理用）。"""
    # shutdown-check: garbage registry / one bad session must not
    # block closing every other session.
    from src.common.shutdown_value import (
        close_callable_or_none, registry_values)

    with _bot_sessions_lock:
        sessions = registry_values(_bot_sessions)
        if type(_bot_sessions) is dict:
            _bot_sessions.clear()
    for sess in sessions:
        close = close_callable_or_none(sess)
        if close is None:
            continue
        try:
            close()
        except Exception:  # noqa: BLE001 - keep closing the rest
            continue


def browser_sessions_summary() -> Dict[str, Any]:
    """设置 ops 行计数（不启动浏览器、不摊名单）：引擎可用性与
    per-bot 会话/标签/下载计数如实分档。"""
    import importlib.util

    with _bot_sessions_lock:
        handles = (list(_bot_sessions.values())[:512]
                   if type(_bot_sessions) is dict else [])

    def _started(h):
        try:
            return getattr(h, "started", False) is True
        except Exception:
            return False
    started = [h for h in handles if _started(h)]
    return {
        "engine": "playwright",
        "engine_available": importlib.util.find_spec("playwright") is not None,
        "sessions": len(handles),
        "sessions_started": len(started),
        "tabs": sum(list_len_or_zero(
            getattr(getattr(h, "_session", None), "_pages", None))
            for h in started),
        "downloads": sum(list_len_or_zero(
            getattr(getattr(h, "_session", None), "_downloads", None))
            for h in handles),
    }


# ----------------------------------------------------------------------
# 审批验证（工作流 store 实查，不编“已批”）
# ----------------------------------------------------------------------
#: 提交审批的操作绑定：只有为 browser.submit 建的单能提交表单，
#: 计划/shell 等无关已批单不可借用（能力登记同名，见 plugin_tools）。
BROWSER_SUBMIT_OPERATION = "browser.submit"


def _verify_browser_approval_record(
    approval_id: str = "",
    store: Any = None,
) -> Tuple[bool, str, str, Optional[Dict[str, Any]], Any]:
    approval_id = label_or_none(approval_id, 512)
    approval_id = approval_id.strip() if approval_id else ""
    if not approval_id:
        return (
            False,
            "approval_required",
            "提交表单须先审批：请先在审批中心拿到已批的 approval_id 再提交",
            None,
            store,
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
            f"查审批单失败，未提交：{type(exc).__name}",
            None,
            store,
        )
    if type(record) is not dict:
        return (
            False,
            "approval_not_found",
            f"找不到审批单：{approval_id}",
            None,
            store,
        )
    status = record_text_or_empty(record.get("status"), 64)
    if status != "approved":
        return (
            False,
            "approval_required",
            f"审批单 {approval_id} 当前状态是 {status or '未知'}，"
            "不是 approved，未提交",
            record,
            store,
        )
    if record_text_or_empty(record.get("operation")) != (
            BROWSER_SUBMIT_OPERATION):
        return (
            False,
            "approval_binding_mismatch",
            f"审批单 {approval_id} 不是为提交表单批的，未提交",
            record,
            store,
        )
    from src.common.expiry import epoch_expired

    if epoch_expired(record.get("expires_at")):
        return (
            False,
            "approval_expired",
            f"审批单 {approval_id} 已过期，未提交",
            record,
            store,
        )
    return True, "approved", "", record, store


def _consume_browser_approval(
    approval_id: str, record: Optional[Dict[str, Any]], store: Any,
) -> bool:
    """原子消费已批单（approved -> executed，只成功一次）。

    绑定谓词取单自身字段（operation 已在 verify 钉死
    browser.submit）；store 无消费面或消费抛错一律 False
    （fail-closed，绝不无消费提交）。"""
    try:
        consume = getattr(store, "consume_approval", None)
    except Exception:
        return False
    if not callable(consume) or type(record) is not dict:
        return False
    try:
        return consume_verdict(consume(
            approval_id,
            operation=BROWSER_SUBMIT_OPERATION,
            def_id=record_text_or_empty(record.get("def_id")),
            owner_account_id=record_text_or_empty(
                record.get("owner_account_id")),
            submitted_by=record_text_or_empty(
                record.get("submitted_by")),
            decided_after=0,
        ))
    except Exception:  # noqa: BLE001 - 消费失败不提交
        return False


def verify_browser_approval(
    approval_id: str = "",
    store: Any = None,
) -> Tuple[bool, str, str]:
    """验一张审批单能不能用来提交表单。

    返回 (ok, status, error)：ok 为 True 当且仅当 store 里查到该单、
    状态为 approved、operation 绑定 browser.submit、且未过期。
    查不到 / 未批 / 绑定不符 / 已过期 / 已拒绝 / 形状畸形一律
    False，status 说明原因（approval_required / approval_not_found /
    approval_binding_mismatch / approval_expired /
    approval_check_failed），绝不把“没批”当成“批了”。
    真提交另经 _consume_browser_approval 原子消费，一单一次。
    """
    ok, status, error, _record, _store = (
        _verify_browser_approval_record(approval_id, store=store))
    return ok, status, error


# ----------------------------------------------------------------------
# 工具函数（plugin_tools.build_plugin_tools 的 fn；返回 dict，带 success）
# ----------------------------------------------------------------------


def _session(session: Any = None) -> BrowserSession:
    if isinstance(session, BrowserSession):
        return session
    if session is None:
        return get_default_session()
    raise BrowserError("浏览器会话形状不合格")


def _dispatch(session: Any, kwargs: Dict[str, Any], fn):
    """host 注入 space_id/agent_id 时走 per-Space/per-Bot 隔离会话
    （专属线程执行）；模型参数面不暴露这两键。无注入保持默认会话。"""
    if isinstance(session, BrowserSession):
        return fn(session)
    if session is not None:
        # playwright-check: a garbage session silently fell back
        # to the default session, dropping Space isolation.
        raise BrowserError("浏览器会话形状不合格")
    # host 身份只认真文本：0/False 不静默丢 Space 隔离，
    # 123/容器不 str() 成 repr 会话（session-check 口径）。
    if type(kwargs) is not dict or not callable(fn):
        raise BrowserError("浏览器操作参数不合法")
    raw_space = kwargs.get("space_id")
    raw_agent = kwargs.get("agent_id")
    if is_absent(raw_agent):
        raw_agent = kwargs.get("bot_id")
    for name, value in (("space_id", raw_space),
                        ("agent_id", raw_agent)):
        if not is_absent(value) and identity_or_none(value) is None:
            raise BrowserError(f"{name} 不合法")
    space_id = identity_or_none(raw_space) or ""
    agent_id = identity_or_none(raw_agent) or ""
    if space_id or agent_id:
        handle = get_bot_session(agent_id or "default",
                                 space_id=space_id)
        return handle.call(fn)
    return fn(get_default_session())


def browser_navigate(
    url: str = "", wait_until: str = "domcontentloaded",
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """打开 URL，返回标题与状态（只读浏览，不须审批）。
    wait_until: commit/domcontentloaded/load/networkidle。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.navigate(url, wait_until=wait_until))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_read(
    selector: str = "", session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """读当前页正文与链接（只读浏览，不须审批）。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.read(selector))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_click(
    selector: str = "", index: int = -1, session: Any = None,
    **kwargs: Any
) -> Dict[str, Any]:
    """点一个元素（selector 或 browser_read 返回的 elements
    index）。撞上提交控件只回 approval_required，绝不点下去。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.click(
            selector, index=wrapper_index_or_none(index)))
    except _ApprovalRequired as exc:
        return _fail("approval_required", str(exc))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_fill(
    selector: str = "", value: str = "", index: int = -1,
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """给输入框填值（selector 或 elements index；只改会话内
    状态，不提交）。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.fill(
            selector, value,
            index=wrapper_index_or_none(index)))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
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
        result = _dispatch(session, kwargs, lambda s: s.submit(
            approval_id, selector=selector, store=store))
    except _ApprovalRequired as exc:
        # 验批失败的结构化 status（approval_not_found / approval_expired /
        # approval_required）原样带回；无 approval_id、未批、过期一律不动手。
        return _fail(label_or_none(getattr(exc, "status", None), 64) or "approval_required", str(exc)[:300])
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_wait(
    selector: str = "", text: str = "", state: str = "visible",
    timeout_ms: int = ACTION_TIMEOUT_MS,
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """等元素/文本出现或消失（只读等待，不须审批）。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.wait_for(
            selector, text, state=state, timeout_ms=timeout_ms))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_tabs(
    action: str = "list", index: int = -1,
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """多标签：action=list/switch/close（只改会话内状态）。"""
    try:
        def _tabs(sess):
            if action == "list":
                out = sess.tabs()
                out["downloads"] = sess.downloads()["downloads"]
                return out
            if action == "switch":
                return sess.switch_tab(index)
            return sess.close_tab(index)
        if exact_choice_or_none(
                action, ("list", "switch", "close")) is None:
            return _fail("failed", "action 只认 list/switch/close")
        result = _dispatch(session, kwargs, _tabs)
    except Exception as exc:  # noqa: BLE001
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_select(
    selector: str = "", value: str = "", index: int = -1,
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """下拉框选值（selector 或 elements index；只改会话内状态）。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.select_option(
            selector, value,
            index=wrapper_index_or_none(index)))
    except Exception as exc:  # noqa: BLE001
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


def browser_evidence(
    session: Any = None, **kwargs: Any
) -> Dict[str, Any]:
    """browser evidence 证据包（只读）：动作流水/下载/标签，
    填入值永不入包，敏感值只记长度与类别。"""
    try:
        result = _dispatch(session, kwargs, lambda s: s.evidence())
    except Exception as exc:  # noqa: BLE001
        return _fail("failed", str(exc)[:300] if isinstance(exc, BrowserError) else type(exc).__name__)
    return _ok(result)


__all__ = [
    "BrowserSession",
    "BrowserError",
    "browser_navigate",
    "browser_read",
    "browser_click",
    "browser_fill",
    "browser_submit",
    "browser_wait",
    "browser_tabs",
    "browser_select",
    "browser_evidence",
    "classify_sensitive_field",
    "browser_sessions_summary",
    "verify_browser_approval",
    "get_default_session",
    "close_default_session",
]
