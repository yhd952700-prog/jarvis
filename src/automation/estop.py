"""急停：全局热键注册、取消令牌、修饰键残留清理。

热键注册通过可注入的 ``registrar`` 完成：本轮不引入任何真实键鼠/GPL 依赖。
注册失败时必须尝试备用组合并如实上报，绝不假装注册成功。
"""

from __future__ import annotations

import threading
import time
from src.common.automation_value import (
    clean_detail, clean_hotkeys, clean_label, verdict_flag)
from src.common.estop_value import combo_or_none, registrar_ok, release_ok, releaser_ok
from src.common.hotkey_value import clean_attempts, timeout_or_none
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

DEFAULT_HOTKEYS: Tuple[Tuple[str, ...], ...] = (
    ("ctrl", "alt", "esc"),
    ("ctrl", "shift", "esc"),
    ("ctrl", "alt", "f12"),
)

MODIFIER_KEYS: Tuple[str, ...] = ("ctrl", "alt", "shift", "win")

_estop_lock = threading.Lock()
_estop: Optional["EmergencyStop"] = None


def get_emergency_stop() -> "EmergencyStop":
    """进程级急停单例（工具与会话共享同一个取消令牌）。"""

    global _estop
    if _estop is None:
        with _estop_lock:
            if _estop is None:
                _estop = EmergencyStop()
    return _estop


@dataclass(frozen=True)
class HotkeyRegistration:
    """热键注册结果。``registered=False`` 时 ``reason`` 必须说明原因。"""

    registered: bool
    combo: Optional[str] = None
    attempts: Tuple[Dict[str, object], ...] = ()
    reason: str = ""

    def __post_init__(self) -> None:
        label = combo_or_none(self.combo)
        registered = verdict_flag(self.registered) and label is not None
        object.__setattr__(self, "registered", registered)
        object.__setattr__(self, "combo", label if registered else None)
        object.__setattr__(self, "attempts", clean_attempts(self.attempts))
        object.__setattr__(self, "reason", clean_label(self.reason, 200))


class HotkeyRegistrar(Protocol):
    """真实热键注册器的接口。

    实现方必须如实返回注册结果：占用/无权限/平台不支持都应返回 ``False``，
    绝不能假装已经注册。``unregister`` 负责释放全局热键。
    """

    def register(self, combo: Sequence[str]) -> bool:
        ...

    def unregister(self) -> None:
        ...


class EmergencyStop:
    """急停开关。

    ``registrar``：既可以是 ``HotkeyRegistrar`` 对象，也可以是
    ``registrar(combo) -> bool`` 的可调用对象（兼容第 1 批的用法）。
    ``modifier_releaser(key)``：释放单个修饰键，返回 None，失败时抛异常。
    两者默认均为 None——此时必须如实报告"未配置"，不能伪造已注册。
    """

    def __init__(
        self,
        *,
        registrar: Optional[object] = None,
        modifier_releaser: Optional[Callable[[str], None]] = None,
        hotkeys: Iterable[Sequence[str]] = DEFAULT_HOTKEYS,
    ) -> None:
        if registrar is not None and not registrar_ok(registrar):
            raise ValueError("invalid_hotkey_registrar")
        if modifier_releaser is not None and not releaser_ok(modifier_releaser):
            raise ValueError("invalid_modifier_releaser")
        self._registrar = registrar
        self._releaser = modifier_releaser
        self._register_lock = threading.Lock()
        self._hotkeys = clean_hotkeys(hotkeys)
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._registration: Optional[HotkeyRegistration] = None
        self._triggered_at: Optional[float] = None

    # ---------------------------------------------------------------- 热键
    def set_registrar(self, registrar: object, *, replace: bool = False) -> bool:
        """注入/替换注册器。已成功注册时默认拒绝覆盖，避免悄悄换掉热键。"""

        if registrar is not None and not registrar_ok(registrar):
            return False
        with self._lock:
            if registrar is self._registrar:
                return True
            if self.registration is not None and self.registration.registered and replace is not True:
                return False
            self._registrar = registrar
            self._registration = None
            return True

    def _call_register(self, combo: Sequence[str]) -> bool:
        method = getattr(self._registrar, "register", None)
        if callable(method):
            return verdict_flag(method(combo))
        return verdict_flag(self._registrar(combo))  # type: ignore[operator]

    def register(self) -> HotkeyRegistration:
        with self._register_lock:
            return self._register_locked()

    def _register_locked(self) -> HotkeyRegistration:
        with self._lock:
            if self.registration is not None and self.registration.registered:
                return self.registration
        attempts: List[Dict[str, object]] = []
        if self._registrar is None or not registrar_ok(self._registrar):
            registration = HotkeyRegistration(
                registered=False,
                attempts=(),
                reason="no_hotkey_registrar_configured",
            )
            self._registration = registration
            return registration
        hotkeys = clean_hotkeys(self._hotkeys)
        if not hotkeys:
            registration = HotkeyRegistration(
                registered=False,
                attempts=(),
                reason="no_hotkey_combinations_configured",
            )
            self._registration = registration
            return registration

        for combo in hotkeys:
            label = "+".join(combo)
            try:
                ok = self._call_register(combo)
            except Exception as exc:  # noqa: BLE001 - 注册失败要上报，不能吞
                # Redacted text only: exception text may carry
                # secrets, but the failure stays reported.
                attempts.append({"combo": label, "ok": False,
                                 "error": clean_label(
                                     f"{type(exc).__name__}: {exc}",
                                     200)})
                continue
            attempts.append({"combo": label, "ok": ok})
            if ok:
                registration = HotkeyRegistration(
                    registered=True,
                    combo=label,
                    attempts=tuple(attempts),
                    reason="registered",
                )
                self._registration = registration
                return registration

        registration = HotkeyRegistration(
            registered=False,
            attempts=tuple(attempts),
            reason="all_combinations_unavailable",
        )
        self._registration = registration
        return registration

    def unregister(self) -> Dict[str, object]:
        """释放已注册的热键，并如实报告是否真的释放成功。"""

        with self._lock:
            registrar = self._registrar
            registration = self.registration
            if registrar is None or registration is None or not registration.registered:
                return {"unregistered": False, "reason": "not_registered"}
            self._registration = None
        release = getattr(registrar, "unregister", None)
        if not callable(release):
            return {
                "unregistered": False,
                "reason": "registrar_cannot_unregister",
                "combo": registration.combo,
            }
        try:
            released = release()
        except Exception as exc:  # noqa: BLE001 - 释放失败也要如实上报
            with self._lock:
                self._registration = registration
            return {
                "unregistered": False,
                "reason": f"unregister_failed:{type(exc).__name__}",
                "error": clean_label(
                    f"{type(exc).__name__}: {exc}", 200),
                "combo": registration.combo,
            }
        if not release_ok(released):
            with self._lock:
                self._registration = registration
            return {
                "unregistered": False,
                "reason": "unregister_refused",
                "combo": registration.combo,
            }
        return {"unregistered": True, "reason": "unregistered", "combo": registration.combo}

    @property
    def registration(self) -> Optional[HotkeyRegistration]:
        # Tampered state reads unregistered, never crashes/fakes.
        return self._registration \
            if isinstance(self._registration, HotkeyRegistration) \
            else None

    # ---------------------------------------------------------------- 急停
    def _event_or_new(self) -> threading.Event:
        if not isinstance(self._event, threading.Event):
            self._event = threading.Event()
        return self._event

    def trigger(self, reason: str = "manual") -> Dict[str, object]:
        with self._lock:
            self._event_or_new().set()
            self._triggered_at = time.time()
        # Dual-engine sidecar: a started (or still-starting) sidecar
        # is latched stopped so budget/lease/routine decisions fail
        # closed and never silently respawn after the emergency
        # stop; explicit manual restart (settings) recovers once
        # the stop is cleared. A never-started sidecar is not
        # latched, but ensure/restart refuse while this stop is
        # active, so lazy first start only happens after it clears.
        # Latch failure is reported, never swallowed.
        sidecar: Dict[str, object]
        try:
            from src.dual_engine.computer import (
                emergency_stop_default_sidecar,
            )

            sidecar = clean_detail(emergency_stop_default_sidecar())
        except Exception as exc:  # noqa: BLE001 - report, do not hide
            sidecar = {"latched": False, "error": clean_label(
                f"{type(exc).__name__}: {exc}", 200)}
        return {
            "stopped": True,
            "reason": clean_label(reason, 200) or "manual",
            "modifiers": self.clear_modifiers(),
            "triggered_at": self._triggered_at,
            "sidecar": sidecar,
        }

    @property
    def active(self) -> bool:
        # Garbage event state reads stopped (fail-closed).
        return self._event.is_set() \
            if isinstance(self._event, threading.Event) else True

    def reset(self) -> None:
        with self._lock:
            self._event_or_new().clear()
            self._triggered_at = None

    def wait(self, timeout: Optional[float] = None) -> bool:
        """阻塞等待急停触发（可被取消令牌复用）。"""

        if timeout is None:
            return self._event_or_new().wait()
        judged = timeout_or_none(timeout, 0.0, 86400.0)
        if judged is None:
            raise ValueError("invalid_wait_timeout")
        return self._event_or_new().wait(judged)

    # ---------------------------------------------------------------- 修饰键
    def clear_modifiers(self) -> Dict[str, object]:
        if not callable(self._releaser):
            return {
                "supported": False,
                "released": [],
                "failures": [],
                "reason": "no_modifier_releaser_configured",
            }

        released: List[str] = []
        failures: List[Dict[str, str]] = []
        for key in MODIFIER_KEYS:
            try:
                if release_ok(self._releaser(key)):
                    released.append(key)
                else:
                    failures.append({"key": key, "error": "release_refused"})
            except Exception as exc:  # noqa: BLE001 - 逐键上报
                failures.append({"key": key, "error": type(exc).__name__})
        return {"supported": True, "released": released, "failures": failures}
