"""受限静态预览服务 —— 让智能体「交得出东西」，但不获得命令执行权。

设计约束（对应验收项一）
------------------------
* **只以任务工作区为静态根**：根在注册工具时固定，调用方不能传任意目录；
  可选 ``entry`` 是工作区内的相对页面路径，越界 / 跨盘 / 含 ``..`` 一律拒绝。
* **不执行任何命令**：只用 Python 标准库 ``http.server`` 起一个静态文件服务，
  没有 shell、没有子进程、不接受模型给的命令行。
* **只绑 127.0.0.1、端口自动选空闲**：不会出网，也不和既有端口冲突。
* **可停止、会自动清理**：返回 ``handle``（preview id）供 ``preview_stop``；
  任务结束 / 失败时由 :class:`~src.ai.agent_runtime.AgentRuntime` 统一停掉；
  另有空闲超时 watchdog 与进程退出兜底，避免残留。
* **自带可访问性自检**：启动后立刻对目标页面做一次真实 HTTP GET，把
  ``http_status`` / 响应字节数 / SHA256 / 页面标题写进返回值。模型拿到的
  “页面可访问”是这次探测的结果，不是它自己的说法。
"""

from __future__ import annotations

import atexit
import contextlib
import hashlib
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional

from src._time import local_now_iso_ms as _now_iso
from src.common import web_value as _wv

from .workspace import WorkspaceViolation, is_inside, resolve_in_workspace

logger = logging.getLogger("jarvis.ai.preview_server")

#: 空闲多久自动停（秒）。<=0 表示关闭空闲回收（仍会在任务结束时停）。
DEFAULT_IDLE_SECONDS = 600.0
_IDLE_ENV = "JARVIS_PREVIEW_IDLE_SECONDS"
#: I/J v62: preview admission cap. Each preview is a bare server thread
#: plus a ThreadingHTTPServer (one thread per connection); unbounded
#: starts admitted 20/20 in probe. Cap in-flight previews and request
#: threads, fail fast busy before binding a port or spawning a thread.
DEFAULT_MAX_PREVIEWS = 8
_MAX_ENV = "JARVIS_PREVIEW_MAX_IN_FLIGHT"
DEFAULT_MAX_PREVIEW_REQUESTS = 32
_MAX_REQUESTS_ENV = "JARVIS_PREVIEW_MAX_REQUEST_THREADS"


def _env_cap(name: str, default: int) -> int:
    try:
        value = int((os.environ.get(name) or "").strip())
    except (TypeError, ValueError):
        return default
    return max(1, min(64, value))


def _max_previews() -> int:
    return _env_cap(_MAX_ENV, DEFAULT_MAX_PREVIEWS)


def _max_preview_requests() -> int:
    return _env_cap(_MAX_REQUESTS_ENV, DEFAULT_MAX_PREVIEW_REQUESTS)


_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_MAX_CHECK_BYTES = 4 * 1024 * 1024


def _idle_seconds() -> float:
    return _wv.env_idle_or_default(
        os.environ.get(_IDLE_ENV), DEFAULT_IDLE_SECONDS)


def _has_parent_segment(raw: str) -> bool:
    """路径里是否含 ``..`` 段（``/`` 与 ``\\`` 都算分隔符）。

    即使 ``realpath`` 之后仍落在工作区内，例如 ``a/../todo.html``，也按要求
    直接拒绝 —— 预览入口不接受任何带 ``..`` 的路径写法。
    """
    text = _wv.web_text_or_none(raw)
    if text is None:
        return True
    return any(part == ".." for part in text.replace("\\", "/").split("/"))


def _reject(message: str) -> Dict[str, Any]:
    return {"success": False, "status": "rejected", "error": message}


def _self_check(url: str, timeout: float = 3.0) -> Dict[str, Any]:
    """对本地预览地址做一次真实 HTTP GET（只访问 127.0.0.1）。"""
    started = time.time()
    judged_url = _wv.local_check_url_or_none(url)
    if judged_url is None:
        return {
            "reachable": False,
            "url": "",
            "error": "self-check target rejected: local http only",
            "latency_ms": int((time.time() - started) * 1000),
            "checked_at": _now_iso(),
        }
    url = judged_url
    timeout = _wv.check_timeout_or_default(timeout)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read(_MAX_CHECK_BYTES)
            status = int(getattr(response, "status", response.getcode()) or 0)
            content_type = response.headers.get("Content-Type", "")
    except Exception as exc:  # noqa: BLE001 - 探测失败要如实返回
        return {
            "reachable": False,
            "url": url,
            "error": type(exc).__name__,
            "latency_ms": int((time.time() - started) * 1000),
            "checked_at": _now_iso(),
        }

    title = ""
    match = _TITLE_RE.search(body.decode("utf-8-sig", errors="replace"))
    if match:
        title = " ".join(match.group(1).split())[:120]
    return {
        "reachable": True,
        "url": url,
        "http_status": status,
        "content_type": content_type,
        "content_bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "title": title,
        "latency_ms": int((time.time() - started) * 1000),
        "checked_at": _now_iso(),
    }


class PreviewServerManager:
    """进程内静态预览服务登记表（线程安全，可一个进程多个预览）。"""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._servers: Dict[str, Dict[str, Any]] = {}
        self._starting = 0
        self._request_threads = 0
        self._watchdog: Optional[threading.Thread] = None
        # OpenMausBot adaptive_poll 接线（F 线）：自适应调度器实例；
        # flag 显式关闭时为 None，走旧固定间隔线程循环。
        self._watchdog_scheduler: Any = None
        # 单例守卫（v69）：并发 _ensure_watchdog 曾各创一条 legacy
        # 线程/一个调度器，落选者句柄被覆盖却继续 tick；legacy 循环
        # 原先 while True 不可停，flag 切回调度器后两条路径并行。
        # 锁串行化 ensure，legacy 每代自有 stop 事件，切换先停旧路。
        self._watchdog_lock = threading.RLock()
        self._watchdog_stop: threading.Event | None = None

    def _touch(self, preview_id: str) -> None:
        judged_id = _wv.preview_id_or_none(preview_id)
        if judged_id is None:
            return
        with self._lock:
            record = self._servers.get(judged_id)
            if not isinstance(record, dict):
                record = None
            if record is not None:
                record["last_access"] = time.time()

    def start(
        self,
        root: str,
        entry: str = "",
        idle_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        """在 ``root``（必须是调用方固定好的工作区）上启动一个静态服务。"""
        judged_root = _wv.path_or_none(root)
        if judged_root is None:
            return _reject("预览根目录不合法")
        if idle_seconds is not None and \
                _wv.idle_seconds_or_none(idle_seconds) is None:
            return _reject("预览空闲超时不合法")
        root_text = os.path.abspath(judged_root)
        if not os.path.isdir(root_text):
            return {
                "success": False,
                "status": "failed",
                "error": f"预览根目录不存在：{root_text}",
            }
        root_real = os.path.realpath(root_text)

        entry_path: Optional[str] = None
        entry_rel = ""
        if entry not in (None, "") and _wv.path_or_none(entry) is None:
            return _reject("预览入口路径不合法")
        raw_entry = (_wv.path_or_none(entry) or "").strip()
        if raw_entry:
            if _has_parent_segment(raw_entry):
                return _reject(f"预览入口路径不允许包含 '..'：{raw_entry!r}")
            try:
                entry_path = resolve_in_workspace(raw_entry, root_real)
            except WorkspaceViolation as exc:
                return _reject(f"预览入口必须在工作区内：{exc}")
            if not is_inside(root_real, entry_path):
                return _reject(f"预览入口越界：{raw_entry!r}")
            if not os.path.isfile(entry_path):
                return _reject(f"预览入口文件不存在：{raw_entry!r}")
            entry_rel = os.path.relpath(entry_path, root_real).replace(os.sep, "/")
        else:
            # 模型没给入口时只从工作区里挑一个**已存在**的页面，不凭空造路径。
            try:
                pages = [
                    name for name in os.listdir(root_real)
                    if name.lower().endswith((".html", ".htm"))
                    and os.path.isfile(os.path.join(root_real, name))
                ]
                pages.sort(
                    key=lambda name: os.path.getmtime(os.path.join(root_real, name)),
                    reverse=True,
                )
                if pages:
                    entry_path = os.path.join(root_real, pages[0])
                    entry_rel = pages[0]
            except OSError:
                pages = []

        preview_id = uuid.uuid4().hex[:10]
        manager = self

        class _Handler(SimpleHTTPRequestHandler):
            timeout = 30

            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, directory=root_real, **kwargs)

            def log_message(self, fmt: str, *args: Any) -> None:
                manager._touch(preview_id)
                logger.debug("preview %s: %s", preview_id, fmt % args)

            def _guard(self) -> bool:
                target = self.translate_path(self.path)
                if not is_inside(root_real, target):
                    self.send_error(403, "Forbidden")
                    return False
                manager._touch(preview_id)
                return True

            def do_GET(self) -> None:  # noqa: N802 - stdlib naming
                if self._guard():
                    super().do_GET()

            def do_HEAD(self) -> None:  # noqa: N802 - stdlib naming
                if self._guard():
                    super().do_HEAD()

        with self._lock:
            if len(self._servers) + self._starting >= _max_previews():
                return {
                    "success": False,
                    "status": "busy",
                    "code": "preview_busy",
                    "retryable": True,
                    "error": "预览服务已达上限，请先停止已有预览后重试",
                }
            self._starting += 1
        httpd = None
        try:
            class _Server(ThreadingHTTPServer):
                daemon_threads = True

                def process_request(self, request, client_address):  # noqa: ANN001
                    with manager._lock:
                        if manager._request_threads >= _max_preview_requests():
                            with contextlib.suppress(OSError):
                                request.sendall(
                                    b"HTTP/1.1 503 Service Unavailable\r\n"
                                    b"Retry-After: 1\r\nContent-Length: 0\r\n\r\n")
                            self.shutdown_request(request)
                            return
                        manager._request_threads += 1
                    try:
                        super().process_request(request, client_address)
                    except BaseException:
                        with manager._lock:
                            manager._request_threads -= 1
                        raise

                def process_request_thread(self, request, client_address):  # noqa: ANN001
                    try:
                        super().process_request_thread(request, client_address)
                    finally:
                        with manager._lock:
                            manager._request_threads -= 1

            httpd = _Server(("127.0.0.1", 0), _Handler)
        except OSError as exc:
            with self._lock:
                self._starting -= 1
            return {
                "success": False,
                "status": "failed",
                "error": f"无法在 127.0.0.1 启动预览服务：{exc}",
            }
        httpd.daemon_threads = True
        port = int(httpd.server_address[1])
        thread = threading.Thread(
            target=httpd.serve_forever,
            kwargs={"poll_interval": 0.1},
            name=f"jarvis-preview-{preview_id}",
            daemon=True,
        )
        idle = _idle_seconds() if idle_seconds is None else float(
            _wv.idle_seconds_or_none(idle_seconds))
        record = {
            "preview_id": preview_id,
            "server": httpd,
            "thread": thread,
            "port": port,
            "root": root_real,
            "started_at": _now_iso(),
            "last_access": time.time(),
            "idle_seconds": idle,
        }
        with self._lock:
            self._servers[preview_id] = record
            self._starting -= 1
        try:
            thread.start()
        except BaseException as exc:  # noqa: BLE001 - 启动失败不留僵尸登记
            with self._lock:
                self._servers.pop(preview_id, None)
            with contextlib.suppress(Exception):
                httpd.server_close()
            return {
                "success": False,
                "status": "failed",
                "code": "preview_thread_start_failed",
                "retryable": True,
                "error": f"预览服务线程启动失败：{exc}",
            }
        self._ensure_watchdog()

        base_url = f"http://127.0.0.1:{port}/"
        entry_url = base_url + (urllib.parse.quote(entry_rel) if entry_rel else "")
        check = _self_check(entry_url)

        result: Dict[str, Any] = {
            "success": bool(check.get("reachable")),
            "status": "executed" if check.get("reachable") else "preview_unreachable",
            "handle": preview_id,
            "preview_id": preview_id,
            "url": base_url,
            "entry_url": entry_url,
            "entry": entry_rel,
            "root": root_real,
            "port": port,
            "host": "127.0.0.1",
            "pid": os.getpid(),
            "thread": thread.name,
            "started_at": record["started_at"],
            "files": self._html_files(root_real),
            "self_check": check,
        }
        if not check.get("reachable"):
            result["error"] = (
                "预览服务已启动，但对目标页面的自检请求失败："
                f"{check.get('error') or 'HTTP ' + str(check.get('http_status'))}"
                "；该步不能算完成。"
            )
        return result

    @staticmethod
    def _html_files(root: str, limit: int = 30) -> List[str]:
        judged_root = _wv.path_or_none(root)
        if judged_root is None:
            return []
        try:
            return sorted(
                name for name in os.listdir(judged_root)
                if name.lower().endswith((".html", ".htm"))
            )[:_wv.file_limit_or_default(limit)]
        except OSError:
            return []

    def stop(self, preview_id: Optional[str] = None, reason: str = "") -> List[str]:
        """停止指定预览（``None`` = 全部）。返回真正停掉的 handle 列表。"""
        reason = _wv.reason_or_default(reason)
        from src.common.halt_value import (
            callable_attr_or_none, registry_dict_or_empty)

        with self._lock:
            self._servers = registry_dict_or_empty(self._servers)
            if preview_id is None:
                ids = list(self._servers)
            else:
                judged_id = _wv.preview_id_or_none(preview_id)
                ids = [judged_id] if judged_id in self._servers else []
            # Garbage records are never popped as if halted: only a
            # record with a true server shutdown callable leaves.
            records = []
            for item in ids:
                record = self._servers.get(item)
                server = (record.get("server")
                          if isinstance(record, dict) else None)
                if callable_attr_or_none(server, "shutdown") is None:
                    continue
                records.append(self._servers.pop(item))
        stopped: List[str] = []
        for record in records:
            try:
                record["server"].shutdown()
            except Exception:  # noqa: BLE001 - 停止要尽力而为
                pass
            try:
                record["server"].server_close()
            except Exception:  # noqa: BLE001
                pass
            try:
                record["thread"].join(2.0)
            except Exception:  # noqa: BLE001
                pass
            judged_id = _wv.preview_id_or_none(
                record.get("preview_id") if isinstance(record, dict)
                else None)
            if judged_id is not None:
                stopped.append(judged_id)
            logger.info(
                "evt=preview_stopped preview_id=%s port=%s reason=%s",
                judged_id or "",
                _wv.port_or_none(
                    record.get("port") if isinstance(record, dict)
                    else None),
                reason,
            )
        return stopped

    def active(self) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        with self._lock:
            records = list(self._servers.values())
        for record in records:
            if not isinstance(record, dict):
                continue
            preview_id = _wv.preview_id_or_none(record.get("preview_id"))
            port = _wv.port_or_none(record.get("port"))
            root = _wv.path_or_none(record.get("root"))
            started_at = _wv.web_text_or_none(
                record.get("started_at"), 64)
            if preview_id is None or port is None or root is None:
                continue
            rows.append({
                "preview_id": preview_id,
                "url": f"http://127.0.0.1:{port}/",
                "port": port,
                "root": root,
                "started_at": started_at or "",
            })
        return rows

    # -- 空闲 watchdog（OpenMausBot adaptive_poll 真接线，F 线）----------
    # 旧实现固定每 5 秒醒一次扫过期；接线后用 AdaptiveScheduler 按
    # 「距最近一个预览空闲过期还剩多久」算下次唤醒（封顶 60 秒复核
    # 配置变化），无预览/空闲回收关闭时 30 秒复核一次。新预览启动
    # 调 _ensure_watchdog -> schedule() 清掉待发计时并按新状态重算，
    # 不会被旧的长延迟拖住。flag
    # JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED 默认开，显式
    # 0/false/no/off 关并回落旧 5 秒线程循环。

    _WATCHDOG_MAX_DELAY_MS = 60_000.0
    _WATCHDOG_IDLE_DELAY_MS = 30_000.0

    def _watchdog_delay_ms(self) -> float:
        idle = _idle_seconds()
        if idle <= 0:
            return self._WATCHDOG_IDLE_DELAY_MS
        with self._lock:
            last_access = [
                _wv.last_access_or_zero(
                    record.get("last_access")
                    if isinstance(record, dict) else None)
                for record in self._servers.values()
            ]
        if not last_access:
            return self._WATCHDOG_IDLE_DELAY_MS
        nearest_expiry = min(last_access) + idle
        remaining_ms = (nearest_expiry - time.time()) * 1000.0
        return max(0.0, min(remaining_ms, self._WATCHDOG_MAX_DELAY_MS))

    def _watchdog_tick(self) -> None:
        """扫一遍空闲过期预览并停掉；调度器模式下自续下一次唤醒。"""
        try:
            idle = _idle_seconds()
            if idle > 0:
                now = time.time()
                with self._lock:
                    expired = [
                        preview_id
                        for preview_id, record in self._servers.items()
                        if now - _wv.last_access_or_zero(
                            record.get("last_access")
                            if isinstance(record, dict) else None) > idle
                    ]
                for preview_id in expired:
                    logger.info(
                        "evt=preview_idle_stopped preview_id=%s idle_seconds=%s",
                        preview_id,
                        idle,
                    )
                    self.stop(preview_id, reason="idle_timeout")
        except Exception:  # noqa: BLE001 - watchdog 失败不拖垮预览服务
            logger.warning("preview watchdog tick failed", exc_info=True)
        finally:
            scheduler = self._watchdog_scheduler
            if scheduler is not None and not scheduler.cancelled:
                try:
                    scheduler.schedule()
                except Exception:  # noqa: BLE001 - 自续失败不许链死
                    # Timer start failure here used to propagate out
                    # of the timer thread: scheduler stayed set with
                    # nothing pending, legacy loop never started, and
                    # idle reaping died silently until a new preview
                    # (probe: tick raised, legacy alive=False). Drop
                    # the dead scheduler and re-ensure, which retries
                    # once then falls back to the legacy loop.
                    logger.warning(
                        "preview watchdog reschedule failed; "
                        "falling back via ensure",
                        exc_info=True,
                    )
                    try:
                        scheduler.cancel()
                    except Exception:  # noqa: BLE001
                        pass
                    if self._watchdog_scheduler is scheduler:
                        self._watchdog_scheduler = None
                    self._ensure_watchdog()

    def _ensure_watchdog(self) -> None:
        with self._watchdog_lock:
            self._ensure_watchdog_locked()

    def _stop_legacy_watchdog_locked(self) -> None:
        if self._watchdog_stop is not None:
            self._watchdog_stop.set()
            self._watchdog_stop = None
        # 句柄保留到线程真退出（is_alive 判定），不 join：ensure 在
        # 预览启动路径上，旧循环 wait 立即醒、tick 后自行退出。

    def _ensure_watchdog_locked(self) -> None:
        # Import fail-open（审计小修 2026-12-17）：adaptive_poll 移植
        # 模块 import/构造失败绝不拖垮预览启动，回落旧 5 秒线程循环，
        # 空闲回收照常工作，只是唤醒节奏回到固定间隔。
        try:
            from src.integrations.openmausbot.adaptive_poll import (
                adaptive_poll_enabled,
                create_adaptive_scheduler,
            )

            use_scheduler = adaptive_poll_enabled()
        except Exception:  # noqa: BLE001 - watchdog 接线 fail-open
            logger.warning(
                "preview watchdog adaptive_poll import failed; "
                "falling back to legacy fixed-interval loop",
                exc_info=True,
            )
            use_scheduler = False
            create_adaptive_scheduler = None  # type: ignore[assignment]

        if use_scheduler:
            try:
                if self._watchdog_scheduler is None:
                    self._watchdog_scheduler = create_adaptive_scheduler(
                        self._watchdog_delay_ms, self._watchdog_tick
                    )
                # schedule() 先清待发计时再按当前状态重算延迟：新预览
                # 启动后下一次唤醒立刻对齐最近过期点。
                self._watchdog_scheduler.schedule()
                # flag 切回调度器：停掉 legacy 循环，只留一条路径。
                self._stop_legacy_watchdog_locked()
                return
            except Exception:  # noqa: BLE001 - 调度器故障同样 fail-open
                logger.warning(
                    "preview watchdog scheduler failed; "
                    "falling back to legacy fixed-interval loop",
                    exc_info=True,
                )
                if self._watchdog_scheduler is not None:
                    try:
                        self._watchdog_scheduler.cancel()
                    except Exception:  # noqa: BLE001
                        pass
                    self._watchdog_scheduler = None
        if self._watchdog_scheduler is not None:
            # flag 运行期被关：取消自适应调度，只留旧循环一条路径。
            self._watchdog_scheduler.cancel()
            self._watchdog_scheduler = None
        if self._watchdog is not None and self._watchdog.is_alive() \
                and self._watchdog_stop is not None \
                and not self._watchdog_stop.is_set():
            return
        if self._watchdog is not None and self._watchdog.is_alive():
            # 旧一代已收到 stop 但还没退（正 tick）：不双开；它退出
            # 后下一次 ensure（新预览启动）再拉起，期间调度器已取消
            # 的空窗只影响空闲回收节奏，不影响预览本身。
            return

        stop_event = threading.Event()

        def _loop() -> None:
            while not stop_event.wait(5):
                self._watchdog_tick()

        thread = threading.Thread(
            target=_loop, name="jarvis-preview-watchdog", daemon=True
        )
        self._watchdog = thread
        self._watchdog_stop = stop_event
        try:
            thread.start()
        except BaseException:  # noqa: BLE001 - fail-open，下次 ensure 重试
            if self._watchdog is thread:
                self._watchdog = None
                self._watchdog_stop = None
            logger.warning(
                "preview watchdog thread start failed", exc_info=True)


_MANAGER: Optional[PreviewServerManager] = None
_MANAGER_LOCK = threading.Lock()


def get_preview_manager() -> PreviewServerManager:
    """进程级单例：任务结束 / 进程退出时能统一回收。"""
    global _MANAGER
    if _MANAGER is None:
        with _MANAGER_LOCK:
            if _MANAGER is None:
                _MANAGER = PreviewServerManager()
    return _MANAGER


def stop_all_previews(reason: str = "shutdown") -> List[str]:
    """停止本进程里所有预览；无预览时安全返回空列表。"""
    manager = _MANAGER
    if manager is None:
        return []
    return manager.stop(None, reason=reason)


atexit.register(stop_all_previews, reason="process_exit")

__all__ = [
    "DEFAULT_IDLE_SECONDS",
    "PreviewServerManager",
    "get_preview_manager",
    "stop_all_previews",
]
