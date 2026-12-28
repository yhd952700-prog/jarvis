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
予 honoured。Python 侧形状（key/Space/subject 身份、spaces/
allowlist 集合、approval 布尔、存量篡改行读面）判定归唯一
权威 ``src/common/feature_value.py``（feature-check）：裸串
名单不拆字、evil 子类钩子不冒充、secret/bidi/无界不存不骑
行、垃圾 Space/subject 读缺上下文、垃圾存量作用域不扩宽。
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from typing import Any

from src.common import feature_value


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

    return feature_value.identity(space_id) or GLOBAL_SPACE


_DEFINE_ACTIONS = frozenset(
    {"refuse_key", "refuse_percentage", "define_ok"})
_EVALUATE_ACTIONS = frozenset({"verdict", "raise_percentage_compare"})
_REASONS = frozenset({
    "undefined_flag", "missing_context", "allowlist",
    "space_out_of_scope", "full_rollout", "space_scope",
    "percentage_bucket", "outside_bucket", "default_off"})
# feature-check-b: reason -> enabled is one consistency fact;
# a fabricated verdict cannot pair True with default_off.
_ENABLED_REASONS = frozenset({
    "allowlist", "full_rollout", "space_scope",
    "percentage_bucket"})
MAX_FLAGS = 10000


def _verdict_action(verdict: Any, allowed: frozenset) -> str:
    """Exact TS verdict action; garbage verdict fails closed.

    Exact key set per action (feature-check-b): extra keys
    riding a verdict are fabrication, never ignored.
    """
    if type(verdict) is not dict:
        raise RuntimeError("feature flag core verdict is not a mapping")
    if any(type(key) is not str for key in verdict):
        raise RuntimeError("feature flag core verdict keys garbage")
    action = dict.get(verdict, "action")
    if type(action) is not str or action not in allowed:
        raise RuntimeError("feature flag core verdict action unknown")
    expected = ({"action", "enabled", "reason",
                 "approval_required"}
                if action == "verdict" else {"action"})
    if set(verdict) != expected:
        raise RuntimeError("feature flag core verdict shape garbage")
    return action


def _percentage_fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden rich
    comparisons on a numeric subclass are not
    honoured -- registered narrowing."""
    if type(value) is bool:
        return {"kind": "bool", "num": str(int(value)), "den": "1"}
    if type(value) is int:
        # feature-check-b: a tampered astronomical int crashed
        # str() conversion; beyond exact range it classifies
        # by bound (define still refuses, evaluate full/off).
        if value.bit_length() > 64:
            return {"kind": "float",
                    "cls": "inf" if value > 0 else "-inf",
                    "num": None, "den": None}
        num, den = int.as_integer_ratio(value)
        return {"kind": "int", "num": str(num), "den": str(den)}
    if type(value) is float:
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

    if type(value) in (Decimal, Fraction):
        # Mutated stored percentage only; define still
        # refuses non-int kinds in the TS core.
        if type(value) is Decimal and not value.is_finite():
            cls = ("nan" if value.is_nan()
                   else "inf" if value > 0 else "-inf")
            return {"kind": "float", "cls": cls,
                    "num": None, "den": None}
        # feature-check-b: astronomical Decimal/Fraction ratios
        # crashed/unbounded the fact text. Classify by bound
        # first; inside (0, 100) only the integer bucket
        # comparison matters, so floor (+1/2 when fractional)
        # preserves every TS comparison exactly.
        if value >= 100:
            return {"kind": "float", "cls": "inf",
                    "num": None, "den": None}
        if value <= 0:
            return {"kind": "float", "cls": "-inf",
                    "num": None, "den": None}
        floor = int(value)
        if value == floor:
            return {"kind": "float", "cls": "finite",
                    "num": str(floor), "den": "1"}
        return {"kind": "float", "cls": "finite",
                "num": str(2 * floor + 1), "den": "2"}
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
        # Shape facts are judged first (feature_value):
        # a garbage/secret/evil key reads as no key.
        judged_key = feature_value.identity(key)
        key_truthy = bool(judged_key)
        key_is_str: bool | None = None
        percentage_fact: dict[str, Any] | None = None
        if key_truthy:
            key_is_str = True
            percentage_fact = _percentage_fact(percentage)
        verdict = _judge(_envelope(None), {
            "phase": "define",
            "key_truthy": key_truthy,
            "key_is_str": key_is_str,
            "percentage": percentage_fact})
        action = _verdict_action(verdict, _DEFINE_ACTIONS)
        if (action == "refuse_key") is key_truthy:
            raise RuntimeError(
                "feature flag core verdict is garbage")
        if action == "refuse_key":
            raise ValueError("flag key required")
        if action == "refuse_percentage":
            raise ValueError("percentage must be int 0..100")
        if type(self._flags) is not dict:
            raise ValueError("flag registry storage is not a mapping")
        if judged_key not in self._flags \
                and len(self._flags) >= MAX_FLAGS:
            raise ValueError("flag registry is full")
        self._flags[judged_key] = _Flag(
            feature_value.identity_set(spaces, "spaces"),
            feature_value.identity_set(allowlist, "allowlist"),
            percentage, feature_value.approval(approval_required))

    def evaluate(self, key: str, *, space_id: str, subject: str) -> dict:
        # Judged identities only: evil eq/hash never
        # impersonates, containers/secret/blank read
        # missing, tampered stored rows read judged.
        judged_key = feature_value.identity(key)
        judged_space = feature_value.identity(space_id)
        judged_subject = feature_value.identity(subject)
        flag = None
        if judged_key and type(self._flags) is dict:
            stored = dict.get(self._flags, judged_key)
            if type(stored) is _Flag:
                flag = stored
        flag_found = flag is not None
        # feature-check-b: a tampered evil __dict__ subclass
        # get() hook must never run; exact dict or no fields.
        fields = vars(flag) if flag_found else {}
        if type(fields) is not dict:
            fields = {}
        approval_fact = feature_value.stored_approval(
            dict.get(fields, "approval_required"))
        space_truthy: bool | None = None
        subject_truthy: bool | None = None
        subject_in_allowlist: bool | None = None
        spaces_truthy: bool | None = None
        space_in_spaces: bool | None = None
        percentage_fact: dict[str, Any] | None = None
        hash_prefix_text: str | None = None
        if flag_found:
            space_truthy = bool(judged_space)
            if space_truthy:
                subject_truthy = bool(judged_subject)
                if subject_truthy:
                    allowlist = feature_value.stored_set(
                        dict.get(fields, "allowlist"))
                    subject_in_allowlist = bool(
                        allowlist is not None
                        and judged_subject in allowlist)
                    if not subject_in_allowlist:
                        spaces = feature_value.stored_set(
                            dict.get(fields, "spaces"))
                        # Garbage stored scope (None) is a
                        # scope that matches no Space; it
                        # never widens to unrestricted.
                        spaces_truthy = spaces is None or bool(spaces)
                        if spaces_truthy:
                            space_in_spaces = bool(
                                spaces is not None
                                and judged_space in spaces)
                        if not spaces_truthy or space_in_spaces:
                            percentage_fact = _percentage_fact(
                                dict.get(fields, "percentage"))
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
                                    f"{judged_key}:{judged_space}:"
                                    f"{judged_subject}"
                                    .encode()).hexdigest()
                                hash_prefix_text = str(
                                    int(digest[:8], 16))
        verdict = _judge(_envelope(judged_space), {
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
        action = _verdict_action(verdict, _EVALUATE_ACTIONS)
        if action == "raise_percentage_compare":
            raise TypeError(
                "'>=' not supported between instances of "
                f"'{type(dict.get(fields, 'percentage')).__name__}' and 'int'")
        enabled = dict.get(verdict, "enabled")
        reason = dict.get(verdict, "reason")
        if type(enabled) is not bool or type(reason) is not str \
                or reason not in _REASONS \
                or enabled is not (reason in _ENABLED_REASONS) \
                or (reason == "undefined_flag") is flag_found \
                or dict.get(verdict, "approval_required") \
                is not (approval_fact if flag_found else False):
            raise RuntimeError("feature flag core verdict is garbage")
        return {
            "enabled": enabled,
            "reason": reason,
            "approval_required": approval_fact if flag_found else False,
        }
