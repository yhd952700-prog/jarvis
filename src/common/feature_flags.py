"""功能开关判定层（技术20，2026-12-23）。

裁定：OpenFeature（Apache-2.0）C 改造——借 API 语义（flag 定义、
上下文评估、默认关），provider 落本仓既有存储，不引入
Flagsmith/GrowthBook/Unleash/Flipt 等第二库（REGISTER 架构补强节）。
本模块是纯判定层：定义注册表 + Space 作用域 + 名单 + 确定性
百分比灰度。未定义 flag、空 space/subject 一律 fail-closed 默认关；
flag 只决定功能可见性，绝不绕审批——approval_required 原样透传，
花费/合同/对外发送仍走审批权威。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass
class _Flag:
    spaces: set[str] = field(default_factory=set)
    allowlist: set[str] = field(default_factory=set)
    percentage: int = 0
    approval_required: bool = False


class FlagRegistry:
    """进程内 flag 定义注册表；持久化由调用方落既有存储后重放 define。"""

    def __init__(self) -> None:
        self._flags: dict[str, _Flag] = {}

    def define(self, key: str, *, spaces: set[str] | None = None,
               allowlist: set[str] | None = None, percentage: int = 0,
               approval_required: bool = False) -> None:
        if not key or not isinstance(key, str):
            raise ValueError("flag key required")
        if not isinstance(percentage, int) or isinstance(percentage, bool) \
                or not 0 <= percentage <= 100:
            raise ValueError("percentage must be int 0..100")
        self._flags[key] = _Flag(set(spaces or ()), set(allowlist or ()),
                                 percentage, bool(approval_required))

    def evaluate(self, key: str, *, space_id: str, subject: str) -> dict:
        flag = self._flags.get(key)
        if flag is None:
            return {"enabled": False, "reason": "undefined_flag",
                    "approval_required": False}
        base = {"approval_required": flag.approval_required}
        if not space_id or not subject:
            return {"enabled": False, "reason": "missing_context", **base}
        if subject in flag.allowlist:
            return {"enabled": True, "reason": "allowlist", **base}
        if flag.spaces and space_id not in flag.spaces:
            return {"enabled": False, "reason": "space_out_of_scope", **base}
        if flag.percentage >= 100:
            return {"enabled": True, "reason": "full_rollout", **base}
        if flag.percentage <= 0:
            # 无百分比时：限定了 spaces 且命中即开；未限定则默认关。
            enabled = bool(flag.spaces)
            return {"enabled": enabled,
                    "reason": "space_scope" if enabled else "default_off",
                    **base}
        bucket = int(hashlib.sha256(
            f"{key}:{space_id}:{subject}".encode()).hexdigest()[:8], 16) % 100
        enabled = bucket < flag.percentage
        return {"enabled": enabled,
                "reason": "percentage_bucket" if enabled else "outside_bucket",
                **base}
