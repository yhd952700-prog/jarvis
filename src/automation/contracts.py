"""自动化模块的统一契约。

本模块只定义纯数据结构与协议，不包含任何真实键鼠注入、也不依赖第三方库。
设计约束见 ``docs/automation-design.md``（本轮地基阶段的硬性要求）：

* 后端按 ``BackendKind`` 区分；唯一实现在 src/computer/backends。
* 每个动作是一个 :class:`ActionRequest`，其指纹只由动作语义决定（动作名 /
  目标 / 参数 / 焦点），**不含** principal、会话或步号 —— 这些由确认票据另行绑定。
* 观察结果 :class:`Observation` 只保留可哈希摘要所需的最小字段，绝不携带
  屏幕截图明文或输入文本；窗口与元素明细分别用 :class:`WindowInfo` /
  :class:`ElementInfo` 表达，读不到的字段留空并附 ``*_error`` / 原因说明，
  不编造坐标。二者与 :class:`Observation` 一样从这里导出，调用方可直接
  ``from src.automation.contracts import WindowInfo, ElementInfo``。
"""

from __future__ import annotations
from src.common.action_value import (
    MAX_REF, MAX_ROWS, action_label_or_none, clean_bounds, clean_count,
    clean_handle, clean_optional_int, clean_summary, clean_text,
    detail_or_none, enum_member_or_none, finite_time_or_none,
    error_reason, error_text, flag_or_false, optional_text_or_none,
    params_or_none,
    status_or_none, step_or_none, strict_flag_or_none, text_or_none,
)
from src.common.automation_value import fingerprint_or_none
from src.common.hash_chain import canonical_json_text
from functools import partial

import hashlib
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Protocol, Tuple
from ..computer.guard import (  # noqa: E402
    CONSECUTIVE_FAILURE_LIMIT,
    FORBIDDEN_TARGET_MARKERS,
    RATE_LIMIT_MAX_ACTIONS,
    RATE_LIMIT_WINDOW_SECONDS,
    GuardDecision,
)

#: 显式导出契约类型，保证 ``from src.automation.contracts import ...`` 与
#: ``from src.automation import ...`` 两级入口都能拿到新增的
#: :class:`WindowInfo` / :class:`ElementInfo`。
__all__ = [
    "ActionCapability",
    "ActionRequest",
    "AutomationActionResult",
    "AutomationBackend",
    "AutomationError",
    "BackendKind",
    "CONSECUTIVE_FAILURE_LIMIT",
    "ConfirmationBroker",
    "ConfirmationTicket",
    "ElementInfo",
    "FORBIDDEN_TARGET_MARKERS",
    "GuardDecision",
    "GuardProtocol",
    "MAX_CONFIRMATION_TTL_SECONDS",
    "Observation",
    "RATE_LIMIT_MAX_ACTIONS",
    "RATE_LIMIT_WINDOW_SECONDS",
    "Reversibility",
    "SessionStatus",
    "TargetScope",
    "TicketConsumeResult",
    "WindowInfo",
    "canonical_json",
]


class BackendKind(str, Enum):
    """自动化后端类型。``FAKE`` 仅测试注入（生产工厂拒绝）；``NATIVE``
    是唯一 Windows 真后端（src/computer/backends/windows.py）；其余预留。"""

    FAKE = "fake"
    NATIVE = "native"
    BROWSER = "browser"
    ANDROID = "android"


class TargetScope(str, Enum):
    """动作作用范围。"""

    SCREEN = "screen"
    WINDOW = "window"
    APPLICATION = "application"


class SessionStatus(str, Enum):
    """自动化会话状态。熔断后进入 ``FROZEN``，不可继续执行。"""

    OPEN = "open"
    CLOSED = "closed"
    FROZEN = "frozen"


class AutomationError(Exception):
    """自动化调用被拒绝时的统一异常，``reason`` 可被机器判定。"""

    def __init__(self, reason: str, message: str = "") -> None:
        # Garbage/container reason or unbounded message must not
        # repr-ride secrets into gateway/audit (action-check-b).
        self.reason = error_reason(reason)
        super().__init__(error_text(message, self.reason))


class Reversibility(str, Enum):
    """动作的可逆性。未知动作必须按 ``IRREVERSIBLE`` 处理（fail-closed）。"""

    REVERSIBLE = "reversible"
    IRREVERSIBLE = "irreversible"


@dataclass(frozen=True)
class ActionCapability:
    """后端对某个动作的能力声明。

    ``reversibility`` 默认 ``IRREVERSIBLE``：没有显式声明的动作一律不允许回滚，
    避免"以为能撤"的误判。``reason`` 用于在执行前向人类解释为什么不可逆。
    """

    action: str
    reversibility: Reversibility = Reversibility.IRREVERSIBLE
    reason: str = ""

    def __post_init__(self) -> None:
        # Shape judgement (action-check): exact enum strings
        # normalize, garbage refuses here instead of crashing
        # to_dict()/audit on .value or repr-riding the reason.
        action = action_label_or_none(self.action, 160)
        reversibility = enum_member_or_none(
            self.reversibility, Reversibility)
        reason = text_or_none(self.reason)
        if not action or reversibility is None or reason is None:
            raise ValueError("invalid_action_capability_shape")
        object.__setattr__(self, "action", action)
        object.__setattr__(self, "reversibility", reversibility)
        object.__setattr__(self, "reason", reason)

    @property
    def reversible(self) -> bool:
        # Tampered reversibility reads irreversible, never crashes.
        return enum_member_or_none(
            self.reversibility, Reversibility) is Reversibility.REVERSIBLE

    def to_dict(self) -> Dict[str, Any]:
        judged = enum_member_or_none(self.reversibility, Reversibility)
        return {
            "action": clean_text(self.action, 160),
            "reversibility": (judged.value if judged is not None
                              else Reversibility.IRREVERSIBLE.value),
            "reversible": self.reversible,
            "reason": clean_text(self.reason),
        }


canonical_json = partial(canonical_json_text, default=str)


@dataclass(frozen=True)
class ActionRequest:
    """一个待执行的自动化动作。

    指纹刻意不包含 ``session_id`` / ``step_no``：票据会把二者与指纹一起绑定，
    这样同一个动作在不同会话里指纹一致，而任何参数变化都会导致指纹变化。
    """

    session_id: str
    step_no: int
    action: str
    target: TargetScope = TargetScope.SCREEN
    target_ref: str = ""
    params: Mapping[str, Any] = field(default_factory=dict)
    expected_focus: Optional[str] = None

    def __post_init__(self) -> None:
        # Direct construction meets the same shape gate as
        # session.plan() (action-check): garbage refuses here,
        # params are judged JSON-native and deep-copied so the
        # confirmation fingerprint cannot change after issue.
        session_id = action_label_or_none(self.session_id, MAX_REF)
        step_no = step_or_none(self.step_no)
        action = action_label_or_none(self.action, 160)
        target = enum_member_or_none(self.target, TargetScope)
        target_ref = action_label_or_none(self.target_ref, MAX_REF)
        params = params_or_none(
            dict(self.params) if isinstance(self.params, Mapping)
            and not isinstance(self.params, dict) else self.params)
        focus = (None if self.expected_focus is None else
                 action_label_or_none(self.expected_focus, MAX_REF))
        if not session_id or step_no is None or not action \
                or target is None or target_ref is None \
                or params is None \
                or (self.expected_focus is not None and not focus):
            raise ValueError("invalid_action_request_shape")
        object.__setattr__(self, "session_id", session_id)
        object.__setattr__(self, "step_no", step_no)
        object.__setattr__(self, "action", action)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "target_ref", target_ref)
        object.__setattr__(self, "params", params)
        object.__setattr__(self, "expected_focus", focus)

    def fingerprint(self) -> str:
        # Re-judge: a tampered frozen request must not fingerprint
        # garbage/secret params or crash on target.value.
        action = action_label_or_none(self.action, 160)
        target = enum_member_or_none(self.target, TargetScope)
        target_ref = action_label_or_none(self.target_ref, MAX_REF)
        params = params_or_none(self.params)
        focus = (None if self.expected_focus is None else
                 action_label_or_none(self.expected_focus, MAX_REF))
        if not action or target is None or target_ref is None \
                or params is None \
                or (self.expected_focus is not None and not focus):
            raise ValueError("invalid_action_request_shape")
        payload = {
            "action": action,
            "target": target.value,
            "target_ref": target_ref,
            "params": params,
            "expected_focus": focus,
        }
        return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class WindowInfo:
    """一个顶层窗口的可观察信息。

    这里只放"读得到的事实"，不放任何推测值：

    * ``title`` / ``process_name`` / ``executable_path`` 读不到时为空字符串，
      并用 ``process_error`` 说明原因，绝不编造；
    * ``bounds`` 仅在真实取到窗口矩形时才非 None；
    * ``elements_supported=False`` 表示该窗口的控件树读不到，此时
      ``element_count`` 必须为 0。

    注意 ``title`` / ``executable_path`` 可能包含文件名、聊天对象名等敏感
    文本。它们允许回显给人类，但落审计时只记长度与哈希，见
    :meth:`AutomationAudit.record_observation`。
    """

    handle: int
    title: str = ""
    process_name: str = ""
    executable_path: str = ""
    pid: Optional[int] = None
    foreground: bool = False
    fullscreen: bool = False
    visible: bool = True
    minimized: bool = False
    bounds: Optional[Tuple[int, int, int, int]] = None
    elements_supported: bool = False
    element_count: int = 0
    process_error: str = ""
    fullscreen_error: str = ""

    def __post_init__(self) -> None:
        # Read surface (action-check): garbage cleans to
        # empty/unknown, flags only true True, unsupported element
        # count reads 0 -- never crash, never invent facts.
        supported = flag_or_false(self.elements_supported)
        object.__setattr__(self, "handle", clean_handle(self.handle))
        object.__setattr__(self, "title", clean_text(self.title, MAX_REF))
        object.__setattr__(self, "process_name",
                           clean_text(self.process_name, MAX_REF))
        object.__setattr__(self, "executable_path",
                           clean_text(self.executable_path, 4096))
        object.__setattr__(self, "pid", clean_optional_int(self.pid))
        for name in ("foreground", "fullscreen", "visible", "minimized"):
            object.__setattr__(self, name,
                               flag_or_false(getattr(self, name)))
        object.__setattr__(self, "bounds", clean_bounds(self.bounds))
        object.__setattr__(self, "elements_supported", supported)
        object.__setattr__(self, "element_count",
                           clean_count(self.element_count,
                                       supported=supported))
        object.__setattr__(self, "process_error",
                           clean_text(self.process_error))
        object.__setattr__(self, "fullscreen_error",
                           clean_text(self.fullscreen_error))

    def to_dict(self) -> Dict[str, Any]:
        # Re-clean tampered fields; never ride/crash.
        clean = WindowInfo(
            handle=self.handle, title=self.title,
            process_name=self.process_name,
            executable_path=self.executable_path, pid=self.pid,
            foreground=self.foreground, fullscreen=self.fullscreen,
            visible=self.visible, minimized=self.minimized,
            bounds=self.bounds,
            elements_supported=self.elements_supported,
            element_count=self.element_count,
            process_error=self.process_error,
            fullscreen_error=self.fullscreen_error)
        return {
            "handle": clean.handle,
            "title": clean.title,
            "process_name": clean.process_name,
            "executable_path": clean.executable_path,
            "pid": clean.pid,
            "foreground": clean.foreground,
            "fullscreen": clean.fullscreen,
            "visible": clean.visible,
            "minimized": clean.minimized,
            "bounds": list(clean.bounds) if clean.bounds else None,
            "elements_supported": clean.elements_supported,
            "element_count": clean.element_count,
            "process_error": clean.process_error,
            "fullscreen_error": clean.fullscreen_error,
        }


@dataclass(frozen=True)
class ElementInfo:
    """窗口内的一个可枚举控件。

    刻意**不包含控件文本**：控件文本可能是用户输入或聊天内容，读它超出
    "只读观察窗口结构"的范围。需要内容时由人类显式授权，另行实现。
    """

    handle: int
    class_name: str = ""
    control_id: Optional[int] = None
    enabled: bool = True
    visible: bool = True
    bounds: Optional[Tuple[int, int, int, int]] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "handle", clean_handle(self.handle))
        object.__setattr__(self, "class_name",
                           clean_text(self.class_name, MAX_REF))
        object.__setattr__(self, "control_id",
                           clean_optional_int(self.control_id))
        object.__setattr__(self, "enabled", flag_or_false(self.enabled))
        object.__setattr__(self, "visible", flag_or_false(self.visible))
        object.__setattr__(self, "bounds", clean_bounds(self.bounds))

    def to_dict(self) -> Dict[str, Any]:
        clean = ElementInfo(
            handle=self.handle, class_name=self.class_name,
            control_id=self.control_id, enabled=self.enabled,
            visible=self.visible, bounds=self.bounds)
        return {
            "handle": clean.handle,
            "class_name": clean.class_name,
            "control_id": clean.control_id,
            "enabled": clean.enabled,
            "visible": clean.visible,
            "bounds": list(clean.bounds) if clean.bounds else None,
        }


@dataclass(frozen=True)
class Observation:
    """当前可观察状态。

    ``summary`` 只放低风险计数；窗口标题、进程名、可执行路径等结构化字段
    放在 ``foreground`` / ``windows`` / ``elements`` 里，避免把明文塞进
    ``summary`` 这种自由字典而绕过审计规则。
    """

    focus: Optional[str] = None
    scope: TargetScope = TargetScope.SCREEN
    captured_at: float = field(default_factory=time.time)
    summary: Mapping[str, Any] = field(default_factory=dict)
    backend: str = ""
    foreground: Optional[WindowInfo] = None
    windows: Tuple[WindowInfo, ...] = ()
    elements: Tuple[ElementInfo, ...] = ()
    elements_supported: bool = False
    elements_reason: str = ""
    truncated: bool = False

    def __post_init__(self) -> None:
        # Read surface: garbage scope reads screen, non-window /
        # non-element rows drop, summary deep-copies -- digest and
        # to_dict never crash on a backend's garbage observation.
        scope = enum_member_or_none(self.scope, TargetScope)
        captured = finite_time_or_none(self.captured_at)
        object.__setattr__(self, "focus",
                           clean_text(self.focus, MAX_REF) or None)
        object.__setattr__(self, "scope",
                           scope if scope is not None
                           else TargetScope.SCREEN)
        object.__setattr__(self, "captured_at",
                           captured if captured is not None
                           else time.time())
        object.__setattr__(self, "summary", clean_summary(self.summary))
        object.__setattr__(self, "backend",
                           clean_text(self.backend, MAX_REF))
        object.__setattr__(
            self, "foreground",
            self.foreground if type(self.foreground) is WindowInfo
            else None)
        windows = self.windows if type(self.windows) in (list, tuple) else ()
        elements = (self.elements if type(self.elements) in (list, tuple)
                    else ())
        kept_windows = tuple(
            item for item in windows if type(item) is WindowInfo)
        kept_elements = tuple(
            item for item in elements if type(item) is ElementInfo)
        dropped = (len(kept_windows) > MAX_ROWS
                   or len(kept_elements) > MAX_ROWS)
        object.__setattr__(self, "windows", kept_windows[:MAX_ROWS])
        object.__setattr__(self, "elements", kept_elements[:MAX_ROWS])
        object.__setattr__(self, "_dropped_rows", dropped)
        object.__setattr__(self, "elements_supported",
                           flag_or_false(self.elements_supported))
        object.__setattr__(self, "elements_reason",
                           clean_text(self.elements_reason))
        object.__setattr__(
            self, "truncated",
            flag_or_false(self.truncated)
            or getattr(self, "_dropped_rows", False) is True)

    def _cleaned(self) -> "Observation":
        return Observation(
            focus=self.focus, scope=self.scope,
            captured_at=self.captured_at, summary=self.summary,
            backend=self.backend, foreground=self.foreground,
            windows=self.windows, elements=self.elements,
            elements_supported=self.elements_supported,
            elements_reason=self.elements_reason,
            truncated=self.truncated)

    def to_dict(self) -> Dict[str, Any]:
        clean = self._cleaned()
        return {
            "focus": clean.focus,
            "scope": clean.scope.value,
            "captured_at": clean.captured_at,
            "summary": dict(clean.summary),
            "backend": clean.backend,
            "foreground": (clean.foreground.to_dict()
                           if clean.foreground else None),
            "windows": [item.to_dict() for item in clean.windows],
            "elements": [item.to_dict() for item in clean.elements],
            "elements_supported": clean.elements_supported,
            "elements_reason": clean.elements_reason,
            "truncated": clean.truncated,
        }

    def digest(self) -> str:
        clean = self._cleaned()
        payload = {
            "focus": clean.focus,
            "scope": clean.scope.value,
            "summary": dict(clean.summary),
            "backend": clean.backend,
            "foreground": (clean.foreground.to_dict()
                           if clean.foreground else None),
            "windows": [item.to_dict() for item in clean.windows],
            "elements": [item.to_dict() for item in clean.elements],
            "elements_supported": clean.elements_supported,
            "elements_reason": clean.elements_reason,
            "truncated": clean.truncated,
        }
        return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


@dataclass
class AutomationActionResult:
    """动作执行结果。``status`` ∈ ``executed`` / ``rejected`` / ``failed``。"""

    status: str
    action: str
    ok: bool = False
    observation: Optional[Observation] = None
    error: Optional[str] = None
    detail: Dict[str, Any] = field(default_factory=dict)
    executed_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        # Only true True is success (action-check): ok="false"/1
        # refuses here, and session.execute turns a garbage backend
        # result into an honest failure instead of recording success.
        status = status_or_none(self.status)
        action = action_label_or_none(self.action, 160)
        ok = strict_flag_or_none(self.ok)
        error = optional_text_or_none(self.error)
        detail = detail_or_none(self.detail)
        executed = finite_time_or_none(self.executed_at)
        if status is None or not action or ok is None \
                or (self.error is not None and error is None) \
                or detail is None or executed is None \
                or (self.observation is not None and not isinstance(
                    self.observation, Observation)):
            raise ValueError("invalid_action_result_shape")
        self.status = status
        self.action = action
        self.ok = ok
        self.error = error
        self.detail = detail
        self.executed_at = executed


class AutomationBackend(Protocol):
    """自动化后端协议。实现方只允许在明确授权范围内操作。"""

    kind: BackendKind

    def observe(self, scope: TargetScope = TargetScope.SCREEN) -> Observation:
        """读取当前可观察状态。"""

    def capability(self, request: ActionRequest) -> ActionCapability:
        """声明该动作是否可逆；未知动作必须返回不可逆，不得假装能回滚。"""

    def execute(self, request: ActionRequest) -> AutomationActionResult:
        """执行动作，返回真实结果（失败必须如实返回 ``failed``）。"""

    def rollback(self, *, request: ActionRequest, result: AutomationActionResult) -> AutomationActionResult:
        """对已执行的可逆动作做补偿；做不到时必须如实返回 ``failed``。"""


@dataclass(frozen=True)
class ConfirmationTicket:
    """一次性确认票据（``ticket`` 为调用方持有的随机令牌）。"""

    ticket: str
    principal: str
    session_id: str
    step_no: int
    action_fingerprint: str
    preview: str
    expires_at: float

    def __post_init__(self) -> None:
        ticket = action_label_or_none(self.ticket, MAX_REF)
        principal = action_label_or_none(self.principal, MAX_REF)
        session_id = action_label_or_none(self.session_id, MAX_REF)
        step_no = step_or_none(self.step_no)
        fingerprint = fingerprint_or_none(self.action_fingerprint)
        preview = text_or_none(self.preview)
        expires = finite_time_or_none(self.expires_at)
        if not ticket or not principal or not session_id \
                or step_no is None or not fingerprint \
                or preview is None or expires is None:
            raise ValueError("invalid_confirmation_ticket_shape")
        object.__setattr__(self, "ticket", ticket)
        object.__setattr__(self, "principal", principal)
        object.__setattr__(self, "session_id", session_id)
        object.__setattr__(self, "step_no", step_no)
        object.__setattr__(self, "action_fingerprint", fingerprint)
        object.__setattr__(self, "preview", preview)
        object.__setattr__(self, "expires_at", expires)


@dataclass(frozen=True)
class TicketConsumeResult:
    """票据消费结果。并发消费时只有一方 ``ok=True``。"""

    ok: bool
    reason: str = ""
    ticket: Optional[ConfirmationTicket] = None

    def __post_init__(self) -> None:
        ok = strict_flag_or_none(self.ok)
        reason = text_or_none(self.reason)
        if ok is None or reason is None or (
                self.ticket is not None and not isinstance(
                    self.ticket, ConfirmationTicket)):
            raise ValueError("invalid_ticket_consume_shape")
        object.__setattr__(self, "ok", ok)
        object.__setattr__(self, "reason", reason)


class GuardProtocol(Protocol):
    """守卫协议：静态规则 + 频率 + 连续失败熔断。"""

    def check(
        self,
        request: ActionRequest,
        observation: Optional[Observation],
    ) -> GuardDecision:
        """执行动作前检查；不允许时必须给出 reason。"""

    def record_attempt(self, now: Optional[float] = None) -> None:
        """记录一次被放行、即将执行的尝试（用于频率上限）。"""

    def record_success(self) -> None:
        """记录一次成功，清零连续失败计数。"""

    def record_failure(self) -> None:
        """记录一次失败；达到阈值触发熔断。"""

    @property
    def tripped(self) -> bool:
        """连续失败达到阈值后为 True，会话必须冻结。"""


class ConfirmationBroker(Protocol):
    """确认票据协议：签发、单次消费、过期与绑定校验。"""

    def issue(
        self,
        *,
        principal: str,
        principal_kind: str,
        session_id: str,
        step_no: int,
        action_fingerprint: str,
        preview: str,
        ttl_seconds: float = 30.0,
    ) -> ConfirmationTicket:
        """签发票据；非人类主体必须拒绝。"""

    def consume(
        self,
        *,
        ticket: str,
        principal: str,
        session_id: str,
        step_no: int,
        action_fingerprint: str,
    ) -> TicketConsumeResult:
        """一次性消费票据；必须原子地校验 pending / 绑定 / 过期。"""


MAX_CONFIRMATION_TTL_SECONDS = 30.0

# GuardDecision and the guard thresholds/markers are defined once in
# src.computer.guard (unified guard) and re-exported here so existing
# automation imports keep one definition, not a copy.
