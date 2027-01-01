"""Windows 侧真实全局热键注册器（pywin32），**默认不启用**。

开关是 ``JARVIS_AUTOMATION_HOTKEY_ENABLED``，缺省/非真值一律视为关闭：
不允许因为"模块被 import 了"就偷偷占用用户的全局热键。

诚实性要求：
* ``RegisterHotKey`` 失败（典型是热键已被别的软件占用，Win32 错误 1409）时
  必须返回 ``False``，并把错误写进 ``last_error``；
* 线程/消息循环起不来时同样返回 ``False``，不留下一个"看起来已注册"的状态；
* ``unregister`` 必须真正调用 ``UnregisterHotKey``。
"""

from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import os
import threading
from src.common.hotkey_value import (
    combo_label, combo_tokens, env_flag, hotkey_id_or_none,
    message_hotkey_id, timeout_or_none,
)
import time
from typing import Dict, Optional, Sequence, Tuple

HOTKEY_ENV = "JARVIS_AUTOMATION_HOTKEY_ENABLED"
_TRUE_VALUES = TRUTHY_WORDS

# Win32 常量（避免在模块 import 时就依赖 pywin32）。
WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
_MODIFIERS: Dict[str, int] = {
    "ctrl": MOD_CONTROL,
    "control": MOD_CONTROL,
    "alt": MOD_ALT,
    "shift": MOD_SHIFT,
    "win": MOD_WIN,
    "windows": MOD_WIN,
}
_SPECIAL_KEYS: Dict[str, int] = {
    "esc": 0x1B,
    "escape": 0x1B,
    "enter": 0x0D,
    "return": 0x0D,
    "space": 0x20,
    "tab": 0x09,
    "backspace": 0x08,
    "delete": 0x2E,
    "insert": 0x2D,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
}
for _index in range(1, 25):
    _SPECIAL_KEYS[f"f{_index}"] = 0x6F + _index

#: 注册用的热键 id（进程内唯一即可；固定值便于排障）。
DEFAULT_HOTKEY_ID = 0x4C48  # "LH"


def hotkey_enabled(env: Optional[Dict[str, str]] = None) -> bool:
    """默认关闭：只有显式真值才返回 True。"""

    source = os.environ if env is None else env
    return env_flag(source, HOTKEY_ENV)


def parse_combo(combo: Sequence[str]) -> Tuple[int, int]:
    """把 ``("ctrl", "alt", "esc")`` 解析成 ``(modifiers, virtual_key)``。"""

    judged = combo_tokens(combo)
    if judged is None:
        raise ValueError("invalid_hotkey_combo")
    tokens = list(judged)
    modifiers = 0
    keys: list[str] = []
    for token in tokens:
        if token in _MODIFIERS:
            modifiers |= _MODIFIERS[token]
        else:
            keys.append(token)
    if len(keys) != 1:
        raise ValueError("hotkey_combo_requires_exactly_one_key")
    if modifiers == 0:
        raise ValueError("hotkey_requires_modifier")
    key = keys[0]
    if key in _SPECIAL_KEYS:
        return modifiers, _SPECIAL_KEYS[key]
    if len(key) == 1 and key.isalnum() and key.isascii():
        return modifiers, ord(key.upper())
    raise ValueError("unsupported_hotkey_key")


class Win32HotkeyBackend:
    """pywin32 的最小封装；单测可注入替身验证失败路径，不碰真实全局热键。"""

    def __init__(self) -> None:
        try:
            import win32con
            import win32gui
        except ImportError as exc:  # pragma: no cover - 只可能在没有 pywin32 的机器上
            raise RuntimeError("pywin32_unavailable") from exc
        self._con = win32con
        self._gui = win32gui

    def register(self, hotkey_id: int, modifiers: int, virtual_key: int) -> None:
        # pywin32 在失败时抛 pywintypes.error（例如 1409 = 已被占用）。
        self._gui.RegisterHotKey(0, hotkey_id, modifiers, virtual_key)

    def unregister(self, hotkey_id: int) -> None:
        self._gui.UnregisterHotKey(0, hotkey_id)

    def peek(self) -> Optional[tuple]:
        """非阻塞取一条线程消息；无消息返回 None。"""

        ret, message = self._gui.PeekMessage(None, 0, 0, self._con.PM_REMOVE)
        return message if ret else None


class WindowsHotkeyRegistrar:
    """在独立线程里注册全局热键并跑消息循环；触发时调用 ``on_trigger``。"""

    def __init__(
        self,
        *,
        on_trigger: Optional[object] = None,
        backend: Optional[object] = None,
        hotkey_id: int = DEFAULT_HOTKEY_ID,
        ready_timeout: float = 3.0,
        poll_interval: float = 0.02,
    ) -> None:
        if on_trigger is not None and not callable(on_trigger):
            raise ValueError("invalid_hotkey_trigger")
        if backend is not None and not all(
                callable(getattr(backend, name, None))
                for name in ("register", "unregister", "peek")):
            raise ValueError("invalid_hotkey_backend")
        judged_id = hotkey_id_or_none(hotkey_id)
        judged_ready = timeout_or_none(ready_timeout, 0.05, 60.0)
        judged_poll = timeout_or_none(poll_interval, 0.001, 5.0)
        if judged_id is None or judged_ready is None or judged_poll is None:
            raise ValueError("invalid_hotkey_registrar_config")
        self._on_trigger = on_trigger
        self._backend = backend
        self._hotkey_id = judged_id
        self._ready_timeout = judged_ready
        self._poll_interval = judged_poll
        self._lock = threading.Lock()
        # I/J v72: register/unregister 全程串行。旧版 check-then-act
        # 无生命周期锁，并发 register 各起一条消息循环重复注册同一
        # hotkey id（探针 10 路全成功、unregister 后漏 9 条）。
        self._lifecycle = threading.RLock()
        self._generation = 0
        self._stopping = False
        self._thread: Optional[threading.Thread] = None
        self._stop: Optional[threading.Event] = None
        self._ready: Optional[threading.Event] = None
        self._registered = False
        self._combo = ""
        self._error = ""
        self._trigger_error = ""
        self._unregister_error = ""

    # ---------------------------------------------------------------- 接口
    def register(self, combo: Sequence[str]) -> bool:
        with self._lifecycle:
            return self._register_locked(combo)

    def _register_locked(self, combo: Sequence[str]) -> bool:
        label = combo_label(combo)
        with self._lock:
            if self._thread is not None and self._thread.is_alive() \
                    and self._stopping:
                # 旧循环还没真退出（peek 挂死）：句柄保留、拒绝新
                # 注册，绝不双开第二条循环抢同一 hotkey id。
                self._error = "hotkey_unregister_in_progress"
                return False
            if self._registered:
                if label is not None and label == self._combo:
                    return True
                self._error = "hotkey_already_registered_different_combo"
                return False
            if self._thread is not None and self._thread.is_alive():
                self._error = "hotkey_registration_in_progress"
                return False

        try:
            modifiers, virtual_key = parse_combo(combo)
        except ValueError as exc:
            with self._lock:
                self._error = str(exc)
            return False

        stop = threading.Event()
        ready = threading.Event()
        with self._lock:
            self._generation += 1
            generation = self._generation
            self._stopping = False
            self._stop = stop
            self._ready = ready
            self._combo = label or ""
            self._error = ""
            self._unregister_error = ""
            self._trigger_error = ""

        thread = threading.Thread(
            target=self._loop,
            args=(generation, stop, ready, modifiers, virtual_key),
            name="jarvis-automation-hotkey",
            daemon=True,
        )
        with self._lock:
            self._thread = thread
        try:
            thread.start()
        except Exception as exc:  # noqa: BLE001 - 起不来如实报、可重试
            with self._lock:
                if self._thread is thread:
                    self._thread = None
                self._error = (
                    f"hotkey_thread_start_failed:{type(exc).__name__}: {exc}"
                )[:200]
            return False

        if not ready.wait(self._ready_timeout):
            with self._lock:
                self._error = "hotkey_registration_timeout"
            stop.set()
            self._join(thread)
            with self._lock:
                if thread.is_alive():
                    self._stopping = True
            return False

        with self._lock:
            ok = self._registered
            if not ok and not self._error:
                self._error = "hotkey_registration_failed"
        if not ok:
            stop.set()
            self._join(thread)
            with self._lock:
                if thread.is_alive():
                    self._stopping = True
        return ok

    def unregister(self) -> None:
        with self._lifecycle:
            with self._lock:
                stop = self._stop
                thread = self._thread
                if thread is not None and thread.is_alive():
                    self._stopping = True
            if stop is not None:
                stop.set()
            if thread is not None \
                    and thread is not threading.current_thread():
                self._join(thread)
            with self._lock:
                if thread is not None and thread.is_alive():
                    # 还没真退出：保留句柄与 registered 真相，register
                    # 拒绝双开；旧版清句柄后新注册与旧循环并行（峰值2）。
                    self._unregister_error = "hotkey_thread_still_running"
                    return
                if self._thread is thread:
                    self._thread = None
                    self._registered = False
                    self._stopping = False

    @property
    def registered(self) -> bool:
        return self._registered

    @property
    def last_error(self) -> str:
        return self._error or self._unregister_error

    @property
    def trigger_error(self) -> str:
        return self._trigger_error

    # ---------------------------------------------------------------- 内部
    def _join(self, thread: threading.Thread) -> None:
        thread.join(timeout=max(1.0, self._ready_timeout))

    def _loop(
        self,
        generation: int,
        stop: threading.Event,
        ready: threading.Event,
        modifiers: int,
        virtual_key: int,
    ) -> None:
        backend = None
        backend_registered = False
        try:
            backend = self._backend or Win32HotkeyBackend()
            backend.register(self._hotkey_id, modifiers, virtual_key)
            backend_registered = True
            with self._lock:
                if generation == self._generation:
                    self._registered = True
            ready.set()
            while not stop.is_set():
                message = backend.peek()
                if message_hotkey_id(message, WM_HOTKEY) == self._hotkey_id \
                        and message is not None:
                    self._fire()
                    continue
                time.sleep(self._poll_interval)
        except Exception as exc:  # noqa: BLE001 - 注册失败必须原样上报
            with self._lock:
                if generation == self._generation:
                    self._error = f"{type(exc).__name__}: {exc}"[:200]
            ready.set()
        finally:
            # 只释放真正注册成功的热键：RegisterHotKey 原子失败
            # （如 1409 被占用）时本线程名下并无注册、无半注册状态，
            # 对未注册 id 调 UnregisterHotKey 只会再抛错污染
            # _unregister_error（v72 与存量 batch2 断言曾互斥，
            # 以此语义为准，见 test_hotkey_single_v72）。
            if backend is not None and backend_registered:
                try:
                    backend.unregister(self._hotkey_id)
                except Exception as exc:  # noqa: BLE001 - 释放失败要留痕
                    with self._lock:
                        if generation == self._generation:
                            self._unregister_error = (
                                f"unregister_failed:{type(exc).__name__}: {exc}"
                            )[:200]
            with self._lock:
                if generation == self._generation:
                    self._registered = False
                    self._stopping = False
                    if self._thread is threading.current_thread():
                        self._thread = None
            ready.set()

    def _fire(self) -> None:
        callback = self._on_trigger
        if not callable(callback):
            return
        try:
            callback()
        except Exception as exc:  # noqa: BLE001 - 回调失败不能终止监听线程
            with self._lock:
                self._trigger_error = f"{type(exc).__name__}: {exc}"[:200]


def configure_from_env(
    estop: Optional[object] = None,
    *,
    env: Optional[Dict[str, str]] = None,
) -> Optional[object]:
    """按环境变量决定是否接入真实注册器；关闭时返回 None 且不做任何注册。

    打开后会尝试默认组合，失败结果保留在 ``estop.registration`` 里
    （含每个组合的失败原因），绝不把失败改写成成功。
    """

    if not hotkey_enabled(env):
        return None
    from .estop import get_emergency_stop

    target = estop if estop is not None else get_emergency_stop()
    if not callable(getattr(target, "set_registrar", None)) or not callable(
            getattr(target, "register", None)) or not callable(
            getattr(target, "trigger", None)):
        return None
    existing = getattr(target, "registration", None)
    if existing is not None and getattr(existing, "registered", None) is True:
        return existing
    registrar = WindowsHotkeyRegistrar(on_trigger=lambda: target.trigger("hotkey"))
    if target.set_registrar(registrar) is not True:
        return getattr(target, "registration", None)
    result = target.register()
    return result if hasattr(result, "registered") else getattr(
        target, "registration", None)
