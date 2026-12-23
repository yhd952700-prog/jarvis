"""功能开关判定层（技术20，2026-12-23）。

裁定：OpenFeature（Apache-2.0）C 改造——借 API 语义（flag 定义、
上下文评估、默认关），provider 落本仓既有存储，不引入
Flagsmith/GrowthBook/Unleash/Flipt 等第二库（REGISTER 架构补强节）。
本模块是纯判定层：定义注册表 + Space 作用域 + 名单 + 确定性
百分比灰度。未定义 flag、空 space/subject 一律 fail-closed 默认关；
flag 只决定功能可见性，绝不绕审批——approval_required 原样透传，
花费/合同/对外发送仍走审批权威。

判定唯一权威是 TS 核心 ``feature.flags``
（sidecar/src/feature-flags-judgement.ts，双引擎 232 批 A）：
define key/percentage 门、undefined/missing-context/allowlist/
Space-scope/full-rollout/space-scope/default-off 选择与百分比桶
判定全归 TS；本模块只按旧序探针并提取 typed facts（真值/成员
布尔、percentage 精确存储值、SHA-256 桶前缀数），flag key、
Space 原文（信封除外）、subject、名单/Space 作用域内容与异常
原文不进 IPC、本地回填。注册表存储、set 构造与 SHA-256 留
Python 探针/执行。approval_required 只是回传的布尔事实、本地
精确回填，不作任何判定，审批权威不动。evaluate 信封为调用方
真 Space；空白/非文本 Space 主张与 define（无 Space）走
global_legacy 信封由 TS 按探针事实裁定。核心不可用抛错
fail-closed，绝不编造判定。收窄登记：percentage 事实取精确
存储值（unbound as_integer_ratio），数值子类覆写的富比较不
予 honoured。
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from typing import Any


@dataclass
class _Flag:
    spaces: set[str] = field(default_factory=set)
    allowlist: set[str] = field(default_factory=set)
    percentage: int = 0
    approval_required: bool = False


def _judge(envelope: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.feature_flags_judgement import judge

    return judge("feature_flags", envelope, params)


def _envelope(space_id: Any) -> str:
    from src.dual_engine.feature_flags_judgement import GLOBAL_SPACE

    if type(space_id) is str and space_id.strip():
        return space_id
    return GLOBAL_SPACE


def _percentage_fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden rich
    comparisons on a numeric subclass are not
    honoured -- registered narrowing."""
    if isinstance(value, bool):
        return {"kind": "bool", "num": str(int(value)), "den": "1"}
    if isinstance(value, int):
        num, den = int.as_integer_ratio(value)
        return {"kind": "int", "num": str(num), "den": str(den)}
    if isinstance(value, float):
        if math.isnan(value):
            return {"kind": "float", "cls": "nan",
                    "num": None, "den": None}
        if math.isinf(value):
            return {"kind": "float",
                    "cls": "inf" if value > 0 else "-inf",
                    "num": None, "den": None}
        num, den = float.as_integer_ratio(value)
        return {"kind": "float", "cls": "finite",
                "num": str(num), "den": str(den)}
    from decimal import Decimal
    from fractions import Fraction

    if isinstance(value, (Decimal, Fraction)):
        # Mutated stored percentage only; define still
        # refuses non-int kinds in the TS core.
        if isinstance(value, Decimal) and not value.is_finite():
            cls = ("nan" if value.is_nan()
                   else "inf" if value > 0 else "-inf")
            return {"kind": "float", "cls": cls,
                    "num": None, "den": None}
        num, den = value.as_integer_ratio()
        return {"kind": "float", "cls": "finite",
                "num": str(num), "den": str(den)}
    return {"kind": "other", "num": None, "den": None}


class FlagRegistry:
    """进程内 flag 定义注册表；持久化由调用方落既有存储后重放 define。"""

    def __init__(self) -> None:
        self._flags: dict[str, _Flag] = {}

    def define(self, key: str, *, spaces: set[str] | None = None,
               allowlist: set[str] | None = None, percentage: int = 0,
               approval_required: bool = False) -> None:
        # Probes staged in legacy order, stopping where
        # the old gates would have raised; TS decides.
        key_truthy = bool(key)
        key_is_str: bool | None = None
        percentage_fact: dict[str, Any] | None = None
        if key_truthy:
            key_is_str = isinstance(key, str)
            if key_is_str:
                percentage_fact = _percentage_fact(percentage)
        verdict = _judge(_envelope(None), {
            "phase": "define",
            "key_truthy": key_truthy,
            "key_is_str": key_is_str,
            "percentage": percentage_fact})
        action = verdict.get("action")
        if action == "refuse_key":
            raise ValueError("flag key required")
        if action == "refuse_percentage":
            raise ValueError("percentage must be int 0..100")
        self._flags[key] = _Flag(set(spaces or ()),
                                 set(allowlist or ()),
                                 percentage, bool(approval_required))

    def evaluate(self, key: str, *, space_id: str, subject: str) -> dict:
        flag = self._flags.get(key)
        flag_found = flag is not None
        approval_fact = False
        space_truthy: bool | None = None
        subject_truthy: bool | None = None
        subject_in_allowlist: bool | None = None
        spaces_truthy: bool | None = None
        space_in_spaces: bool | None = None
        percentage_fact: dict[str, Any] | None = None
        hash_prefix_text: str | None = None
        if flag_found:
            # Exact approval value refilled locally below;
            # only a plain bool crosses IPC as a fact.
            approval_fact = (flag.approval_required
                             if type(flag.approval_required) is bool
                             else False)
            space_truthy = bool(space_id)
            if space_truthy:
                subject_truthy = bool(subject)
                if subject_truthy:
                    subject_in_allowlist = bool(
                        subject in flag.allowlist)
                    if not subject_in_allowlist:
                        spaces_truthy = bool(flag.spaces)
                        if spaces_truthy:
                            space_in_spaces = bool(
                                space_id in flag.spaces)
                        if not spaces_truthy or space_in_spaces:
                            percentage_fact = _percentage_fact(
                                flag.percentage)
                            num = percentage_fact["num"]
                            den = percentage_fact["den"]
                            if percentage_fact.get("cls") == "nan" \
                                    or (num is not None
                                        and 0 < int(num)
                                        < 100 * int(den)):
                                # Hashing is Python probe work;
                                # only the prefix number crosses
                                # IPC, key/Space/subject text
                                # never does. Staged only where
                                # the legacy bucket branch ran.
                                digest = hashlib.sha256(
                                    f"{key}:{space_id}:{subject}"
                                    .encode()).hexdigest()
                                hash_prefix_text = str(
                                    int(digest[:8], 16))
        verdict = _judge(_envelope(space_id), {
            "phase": "evaluate",
            "flag_found": flag_found,
            "approval_required": approval_fact,
            "space_truthy": space_truthy,
            "subject_truthy": subject_truthy,
            "subject_in_allowlist": subject_in_allowlist,
            "spaces_truthy": spaces_truthy,
            "space_in_spaces": space_in_spaces,
            "percentage": percentage_fact,
            "hash_prefix_text": hash_prefix_text})
        if verdict.get("action") == "raise_percentage_compare":
            raise TypeError(
                "'>=' not supported between instances of "
                f"'{type(flag.percentage).__name__}' and 'int'")
        return {
            "enabled": verdict.get("enabled"),
            "reason": verdict.get("reason"),
            "approval_required": (flag.approval_required
                                  if flag_found else False),
        }
