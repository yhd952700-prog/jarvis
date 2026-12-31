"""贾维斯自动化模块（地基阶段）。

同进程模块，不做独立服务。默认三重关闭（装配闸 / 后端闸 / 主体闸），任一
未满足即不注册任何工具。0.4.6 起提供 fake 后端与 native 后端（Windows 真
后端，只做「看」和「开」）及会话控制面。

包根懒加载（PEP 562，冷启动 2026-12-29 线3）：此前包根急切导入全部
子模块，`from src.automation.estop import get_emergency_stop`（双引擎
每次判定 ensure_default_supervisor 都走）连带拉起 audit ->
kernels.audit -> reliability.metrics -> portalocker -> redis，
importtime 累计约 19s（load 20）。子模块导入只加载子模块本身；
包根名字首次取用时才导入对应子模块，对外 API 与旧版一致。
"""

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "ActionCapability": ".contracts",
    "ActionRequest": ".contracts",
    "ActionRule": "..computer.guard",
    "AuditReplay": ".replay",
    "AutomationActionResult": ".contracts",
    "AutomationAudit": ".audit",
    "AutomationAuditError": ".audit",
    "AutomationBackend": ".contracts",
    "AutomationError": ".contracts",
    "AutomationGate": ".gate",
    "AutomationSession": ".sessions",
    "AutomationSessionRegistry": ".sessions",
    "BackendKind": ".contracts",
    "ConfirmationTicket": ".contracts",
    "ElementInfo": ".contracts",
    "EmergencyStop": ".estop",
    "FakeWindowObserver": ".observe",
    "GateDecision": ".gate",
    "Guard": "..computer.guard",
    "GuardDecision": ".contracts",
    "HotkeyRegistrar": ".estop",
    "HotkeyRegistration": ".estop",
    "Observation": ".contracts",
    "ObservationGate": ".observe",
    "ObservationPolicy": ".observe",
    "ObservationService": ".observe",
    "ParamConstraint": "..computer.guard",
    "ReplayStep": ".replay",
    "Reversibility": ".contracts",
    "SessionReplay": ".replay",
    "SessionStatus": ".contracts",
    "SqliteConfirmationBroker": ".confirm",
    "TargetScope": ".contracts",
    "TicketConsumeResult": ".contracts",
    "WindowInfo": ".contracts",
    "WindowObserver": ".observe",
    "WindowsHotkeyRegistrar": ".hotkey_windows",
    "WindowsObserver": ".windows_observer",
    "build_automation_tools": ".tools",
    "build_observation_tools": ".observe",
    "configure_from_env": ".hotkey_windows",
    "get_emergency_stop": ".estop",
    "get_observation_policy": ".observe",
    "get_session_registry": ".sessions",
    "hotkey_enabled": ".hotkey_windows",
    "observation_enabled": ".observe",
    "target_matches": "..computer.guard",
}


def __getattr__(name):
    module = _LAZY_EXPORTS.get(name)
    if module is None:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}")
    value = getattr(_import_module(module, __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS))


__all__ = [
    "ActionCapability",
    "ActionRequest",
    "ActionRule",
    "AutomationActionResult",
    "AuditReplay",
    "AutomationAudit",
    "AutomationAuditError",
    "AutomationBackend",
    "AutomationError",
    "AutomationGate",
    "AutomationSession",
    "AutomationSessionRegistry",
    "BackendKind",
    "ConfirmationTicket",
    "ElementInfo",
    "EmergencyStop",
    "FakeWindowObserver",
    "GateDecision",
    "Guard",
    "GuardDecision",
    "HotkeyRegistrar",
    "HotkeyRegistration",
    "Observation",
    "ObservationGate",
    "ObservationPolicy",
    "ObservationService",
    "ParamConstraint",
    "Reversibility",
    "SessionReplay",
    "SessionStatus",
    "SqliteConfirmationBroker",
    "TargetScope",
    "TicketConsumeResult",
    "WindowInfo",
    "WindowObserver",
    "WindowsHotkeyRegistrar",
    "WindowsObserver",
    "build_automation_tools",
    "build_observation_tools",
    "configure_from_env",
    "get_emergency_stop",
    "get_observation_policy",
    "get_session_registry",
    "hotkey_enabled",
    "observation_enabled",
    "ReplayStep",
    "target_matches",
]
