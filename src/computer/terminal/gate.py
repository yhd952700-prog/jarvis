"""Owner shell 闸（旧 src/automation/shell.py 的唯一权威继任）。

判定顺序：通道 flag → Space（缺失 fail-closed）→ 身份（仅 Owner）→
硬线拒绝 → 敏感/危险按四档进审批 → 放行。检测用 Hermes
approval/detection（risk.assess_command），不再用 host_command.danger
第二套分类。sudo 不再一律拒绝：与审批恒问绑定（sensitive 进审批中心，
Hughes 点了才执行；sudo 密码注入面不启用）。
本模块只判定，不执行、不建审批（建审批由 gateway 调用方走既有审批面）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.computer.terminal.config import SHELL_ENV, is_shell_enabled
from src.computer.terminal.risk import assess_command, tier_requires_approval

__all__ = ["SHELL_ENV", "ShellDecision", "describe_shell", "evaluate_shell",
           "is_shell_enabled"]


def describe_shell() -> dict:
    return {
        "env_var": SHELL_ENV,
        "enabled": is_shell_enabled(),
        "owner_only": True,
        "dangerous_requires_approval": True,
        "sensitive_always_asks": True,
        "space_required": True,
        "backend": "local",
    }


@dataclass(frozen=True)
class ShellDecision:
    allowed: bool
    deferred: bool
    reason: str
    dangerous: Optional[str] = None
    escalation: Optional[str] = None
    risk: str = "safe"
    space_id: str = ""

    def __post_init__(self) -> None:
        # Direct construction is a consumption face too:
        # allowed/deferred "false" were truthy downstream, and
        # container reason/dangerous/risk/space repr-rode.
        # Only true True opens/defers; deferred wins over
        # allowed; text fields exact bounded secret-redacted.
        from src.common.automation_value import clean_label, identity_or_none
        from src.common.terminal_value import RISKS, true_flag

        deferred = true_flag(self.deferred)
        object.__setattr__(self, "deferred", deferred)
        object.__setattr__(
            self, "allowed", true_flag(self.allowed) and not deferred)
        object.__setattr__(
            self, "reason", clean_label(self.reason, 128) or "shell_disabled")
        for field in ("dangerous", "escalation"):
            text = clean_label(getattr(self, field), 512)
            object.__setattr__(self, field, text or None)
        object.__setattr__(
            self, "risk", self.risk if self.risk in RISKS else "dangerous")
        object.__setattr__(
            self, "space_id", identity_or_none(self.space_id) or "")

    def as_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "deferred": self.deferred,
            "reason": self.reason,
            "dangerous": self.dangerous,
            "escalation": self.escalation,
            "risk": self.risk,
            "space_id": self.space_id,
        }


def evaluate_shell(command: str, *, is_owner: bool,
                   shell_enabled: Optional[bool] = None,
                   space_id: str = "",
                   approval_tier: str = "ask_first") -> ShellDecision:
    from src.common.terminal_value import (
        command_text_or_none, terminal_id_or_none, true_flag)

    if shell_enabled is None:
        shell_enabled = is_shell_enabled()
    # Only a real True opens the channel / crowns the owner:
    # "false" previously did both via truthiness.
    if not true_flag(shell_enabled):
        return ShellDecision(False, False, "shell_disabled")
    judged_command = command_text_or_none(command)
    if judged_command is None or not judged_command.strip():
        return ShellDecision(False, False, "empty_command")
    command = judged_command
    judged_space = terminal_id_or_none(space_id)
    if judged_space is None:
        return ShellDecision(False, False, "space_required")
    space_id = judged_space
    if not true_flag(is_owner):
        return ShellDecision(False, False, "shell_owner_only",
                             space_id=space_id)
    assessment = assess_command(command)
    if assessment.risk == "hardline":
        return ShellDecision(False, False, "hardline_refused",
                             dangerous=assessment.description,
                             risk="hardline", space_id=space_id)
    if tier_requires_approval(assessment.risk, approval_tier):
        return ShellDecision(
            False, True,
            "sensitive_requires_approval" if assessment.risk == "sensitive"
            else "dangerous_requires_approval",
            dangerous=assessment.description,
            escalation=assessment.description
            if assessment.risk == "sensitive" else None,
            risk=assessment.risk, space_id=space_id)
    return ShellDecision(True, False, "ok", risk=assessment.risk,
                         space_id=space_id)
