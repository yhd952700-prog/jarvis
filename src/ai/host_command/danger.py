"""主机命令的两条判定：提权（一律拒绝）与危险（一次确认）。

**归属**：这是「命令字符串层」的判定，不是操作系统层的边界。它能拦住直白写法，
但拦不住刻意拼接/编码/由子进程自己生成的命令 —— 报告里必须如实这么写。

为什么不把危险命令直接拒掉：老板要的是「主机命令一并放开」，危险动作保留**一次
确认**（设置里可关，关闭本身进审计 G3）。而**提权**不在此列：全权模式也不提权，
始终以当前 Windows 用户身份运行（不碰 UAC / 服务 / 计划任务 / HKLM）。
"""

from __future__ import annotations

from dataclasses import dataclass

from src.common.command_value import (
    DANGER_PATTERNS as _DANGER_PATTERNS,
    ESCALATION_PATTERNS as _ESCALATION_PATTERNS,
    danger_name, escalation_name)


@dataclass(frozen=True)
class DangerReport:
    """一条命令的判定结果；两项都为空即普通命令。"""

    escalation: str | None = None
    dangerous: str | None = None

    @property
    def is_escalation(self) -> bool:
        return bool(self.escalation)

    @property
    def is_dangerous(self) -> bool:
        return bool(self.dangerous)

    def describe(self) -> dict[str, str | None]:
        return {"escalation": self.escalation, "dangerous": self.dangerous}


def classify(command: str) -> DangerReport:
    """按命令字符串判定。空命令按普通命令处理（由调用方拒绝空命令）。

    非字符串命令读作提权级拒绝（invalid-command）：形状垃圾绝不
    按普通命令放行，也不崩分类器（shell-check 2026-12-26）。
    """
    if command is not None and not isinstance(command, str):
        return DangerReport(escalation="invalid-command")
    text = command or ""
    escalation = escalation_name(text)
    dangerous = danger_name(text)
    return DangerReport(escalation=escalation, dangerous=dangerous)


def escalation_names() -> list[str]:
    return [name for name, _ in _ESCALATION_PATTERNS]


def danger_names() -> list[str]:
    return [name for name, _ in _DANGER_PATTERNS]
