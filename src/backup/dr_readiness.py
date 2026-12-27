"""异地灾备就绪评估（安全组候选，2026-12-23；140cov B39）。

唯一备份权威不变：src.backup（restic BSD-2-Clause + age
BSD-3-Clause 已登记）。本模块只读评估 auto_backup_status 的
状态面：本地备份新鲜度/加密/恢复演练是否过关；异地目标涉及
花费与数据出境，只登记触发（hughes_approval_required），
绝不擅自上云、绝不上传、绝不花钱。Litestream（Apache-2.0）
RPO 明确时才触发评估。

判定唯一权威是 TS 核心
``sidecar/src/dr-readiness-judgement.ts``（双引擎 210A
真移植，判定形态 Paperclip MIT validators，IPC
``dr.readiness``，global_legacy 信封）：status dict 门、
无本地备份/陈旧/未加密 high、local_ready、恢复演练未验
与异地未配 medium、ready=local 且异地已配。此前 Python
判定已删，本模块只做分阶段探针适配保旧序短路：
isinstance 门先行，非 dict 不探 now；float(now) 次之
（时钟 time.time 留本地数据面）；status.get("latest")
与真值；timestamp get/真值-or-零/float 转换；年龄比较
与陈旧详情格式化（格式化探针仍在 encrypted 探针之前）；
encrypted get 与真值；offsite 真值探针按旧序
（finding/ready/configured/action，ready 探针只在
local_ready 时跑）。typed facts 进 IPC（种类、探针结果、
float 精确位模式、max_age_hours 精确存储值），status
原文不进 IPC，陈旧详情本地回填。核心不可用上抛
fail-closed，绝不本地编造就绪判定。冷路径
（gateway/security_cluster 安全总览 DR 节）。

怪癖保：latest 假值即无备份且不探 timestamp/encrypted；
timestamp 假值按 epoch 0；年龄 max(0.0, ...) 折叠 NaN/
未来备份为 0 不陈旧；陈旧为严格大于精确比较（NaN 上限
不陈旧、Decimal NaN 上限抛 InvalidOperation、不可比
类型抛旧 TypeError 文案）；restore_drill_ok 恰为 True
才算验过（1 不算）；offsite 多探针结果各用其位。
收窄登记：max_age_hours 读精确存储值（Decimal/Fraction
用未绑定 as_integer_ratio/as_tuple），数值子类重写的
rich-comparison 或自定义比较器对象不复现。
"""
from __future__ import annotations

import math
import struct
import time
from decimal import Decimal
from fractions import Fraction
from typing import Any


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.dr_readiness_judgement import judge

    from src.common.backup_value import dr_verdict_or_none

    verdict = dr_verdict_or_none(
        judge("dr_readiness_judgement", params),
        params.get("phase"))
    if verdict is None:
        raise ValueError(
            "dr readiness core refused: malformed verdict")
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"dr readiness probe {source} failed "
            "without a captured error")
    return verdict


def _float_fact(value: float) -> dict[str, Any]:
    """Converted float as typed fact: class + exact
    IEEE-754 bit pattern (decimal string)."""
    if math.isnan(value):
        cls = "nan"
    elif math.isinf(value):
        cls = "inf" if value > 0 else "-inf"
    else:
        cls = "finite"
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    return {"cls": cls, "bits": str(bits)}


def _limit_fact(value: Any) -> dict[str, Any]:
    """max_age_hours exact stored value as typed fact.

    Hex encoding keeps a huge int limit clear of
    Python's int-to-string digit cap, which the
    legacy comparison never hit; Decimal crosses as
    sign/digits/exponent so a huge exponent never
    materialises a giant integer.
    """
    if isinstance(value, bool):
        return {"kind": "bool", "value": bool(value)}
    if isinstance(value, int):
        return {"kind": "int",
                "hex": int.__format__(value, "x")}
    if isinstance(value, float):
        return {"kind": "float",
                "value": _float_fact(
                    float.__float__(value))}
    if isinstance(value, Decimal):
        if value.is_nan():
            return {"kind": "decimal_nan"}
        if value.is_infinite():
            return {"kind": "decimal_inf",
                    "sign": -1 if value.is_signed() else 1}
        sign, digits, exponent = Decimal.as_tuple(value)
        return {
            "kind": "decimal",
            "sign": sign,
            "digits": "".join(str(d) for d in digits),
            "exponent": exponent,
        }
    if isinstance(value, Fraction):
        num, den = Fraction.as_integer_ratio(value)
        return {
            "kind": "rational",
            "num_hex": int.__format__(num, "x"),
            "den_hex": int.__format__(den, "x"),
        }
    return {"kind": "other",
            "type_name": type(value).__name__}


def assess_dr_readiness(status: Any, *, now: float | None = None,
                        max_age_hours: float = 48.0,
                        restore_drill_ok: bool | None = None,
                        offsite_configured: bool = False) -> dict[str, Any]:
    """只读就绪评估。status 形状同 auto_backup_status 返回。

    判定唯一权威是 TS 核心；本函数只提取事实与适配
    结果。核心不可用上抛（fail-closed）。
    """
    verdict = _judge(
        {"phase": "gate",
         "status_is_dict": isinstance(status, dict)}, {})
    if verdict.get("action") == "refuse_status":
        raise ValueError("dr readiness needs a status dict")

    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {
        "phase": "now", "error_source": None, "now": None}
    try:
        now_value = float(
            now if now is not None else time.time())
        params["now"] = _float_fact(now_value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["now_probe"] = exc
        params["error_source"] = "now_probe"
    _judge(params, errors)
    now_fact = params["now"]

    errors = {}
    params = {"phase": "latest", "error_source": None,
              "latest_truthy": None}
    latest = None
    try:
        latest = status.get("latest")
        params["latest_truthy"] = bool(latest)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["latest_probe"] = exc
        params["error_source"] = "latest_probe"
    verdict = _judge(params, errors)

    branch = "no_backup"
    stale: bool | None = None
    encrypted: bool | None = None
    stale_detail: str | None = None
    if verdict.get("action") == "probe_timestamp":
        branch = "has_latest"
        errors = {}
        params = {"phase": "timestamp",
                  "error_source": None, "timestamp": None}
        try:
            raw_ts = latest.get("timestamp")
            chosen = raw_ts if bool(raw_ts) else 0
            params["timestamp"] = _float_fact(float(chosen))
        except BaseException as exc:  # noqa: BLE001
            errors["timestamp_probe"] = exc
            params["error_source"] = "timestamp_probe"
        _judge(params, errors)

        verdict = _judge(
            {"phase": "age", "now": now_fact,
             "timestamp": params["timestamp"],
             "max_age": _limit_fact(max_age_hours)}, {})
        action = verdict.get("action")
        if action == "raise_decimal_nan":
            from decimal import InvalidOperation

            raise InvalidOperation([InvalidOperation])
        if action == "raise_type":
            raise TypeError(str(verdict.get("message")))
        stale = bool(verdict.get("stale"))
        if stale:
            age = struct.unpack(
                ">d",
                struct.pack(">Q", int(verdict["age_bits"])),
            )[0]
            stale_detail = (
                f"最近备份已 {age:.1f} 小时"
                f"（上限 {max_age_hours} 小时）")

        errors = {}
        params = {"phase": "encrypted",
                  "error_source": None,
                  "encrypted_truthy": None}
        try:
            params["encrypted_truthy"] = bool(
                latest.get("encrypted"))
        except BaseException as exc:  # noqa: BLE001
            errors["encrypted_probe"] = exc
            params["error_source"] = "encrypted_probe"
        _judge(params, errors)
        encrypted = params["encrypted_truthy"]

    facts: dict[str, Any] = {
        "branch": branch,
        "stale": stale,
        "encrypted_truthy": encrypted,
        "restore_is_true": restore_drill_ok is True,
    }
    verdict = _judge({"phase": "local", **facts}, {})
    local_ready = bool(verdict.get("local_ready"))

    # Offsite truthiness probes in legacy sequence:
    # finding, ready (only when local_ready),
    # configured, action; stop at the first error
    # exactly where legacy raised it.
    errors = {}
    probes: dict[str, Any] = {
        "offsite_p1": None, "offsite_p2": None,
        "offsite_p3": None, "offsite_p4": None,
        "error_source": None,
    }
    sequence = ["offsite_p1"]
    if local_ready:
        sequence.append("offsite_p2")
    sequence += ["offsite_p3", "offsite_p4"]
    for key in sequence:
        try:
            probes[key] = bool(offsite_configured)
        except BaseException as exc:  # noqa: BLE001
            errors[key] = exc
            probes["error_source"] = key
            break
    verdict = _judge(
        {"phase": "final", **facts, **probes}, errors)

    findings = []
    for finding in verdict.get("findings") or []:
        detail = finding.get("detail")
        if detail is None:
            detail = stale_detail
        findings.append({
            "kind": finding.get("kind"),
            "severity": finding.get("severity"),
            "detail": detail,
        })
    offsite = verdict.get("offsite") or {}
    return {
        "local_ready": bool(verdict.get("local_ready")),
        # 异地未批/未配之前，完整灾备不冒充就绪。
        "ready": bool(verdict.get("ready")),
        "findings": findings,
        "offsite": {
            "configured": bool(offsite.get("configured")),
            "uploaded": False,
            "action": offsite.get("action"),
            "trigger": offsite.get("trigger"),
        },
    }
