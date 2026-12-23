"""边缘计算就绪评估（TS 核心判定）。

判定唯一权威是 TS 核心
``sidecar/src/edge-readiness-judgement.ts``
（双引擎 219A 真移植，判定形态 Paperclip MIT
validators，IPC ``edge.readiness``）：target 门
（local / cloud_edge 须 Hughes 批准且 egress 恒
False / 未知拒绝）、模型权重许可白名单（代码
许可≠权重许可，NC/专有拒绝）、数值字段有效性、
磁盘与 RAM 1.5 倍余量门。此前 Python 判定已删，
本模块只做分阶段探针适配保旧序短路：target
相等探针、许可、size/ram/disk 取值。typed facts
进 IPC（探针结果、许可名 sha256、精确有理数），
许可名原文不进 IPC，reason 文案本地回填。公开
API 无 Space，信封走 global_legacy。核心不可用
上抛 fail-closed，绝不本地编造 ready 判定、
绝不擅自出网或下载权重。冷路径（tech cluster
就绪路由）。

怪癖保：cloud_edge 在探针 model/device 前短路；
许可精确匹配；缺失/bool/字符串/负数按 size、
ram、disk 序判无效，NaN 与 +Infinity 旧面有效
且 NaN 比较恒 False、-Infinity 无效；磁盘/RAM
门只在无更早 reason 时跑；RAM 门槛为 CPython
double ``size * 1.5``（int 先转 double、巨大 int
溢出 OverflowError）；探针错误只在旧判定抛出处
按旧序抛。数值子类重写不 honoured（精确存储值，
capacity-budget 模式登记收窄）。
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

__all__ = ["assess_edge_readiness"]


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.edge_readiness_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("assess_edge_readiness", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source == "ram_threshold_overflow":
            # Legacy size_mb * 1.5 on a huge int size.
            raise OverflowError(
                "int too large to convert to float")
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"edge readiness probe {source} failed "
            "without a captured error")
    return verdict


def _fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden
    __int__/__float__/rich-comparison on a numeric
    subclass is not honoured -- registered narrowing,
    the legacy comparisons read the stored value
    absent such overrides."""
    if value is None:
        return {"kind": "none", "cls": None,
                "num": None, "den": None, "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "cls": None,
                "num": None, "den": None, "value": None}
    if isinstance(value, int):
        num, den = int.as_integer_ratio(value)
        return {"kind": "int", "cls": "finite",
                "num": str(num), "den": str(den),
                "value": None}
    if isinstance(value, float):
        if math.isnan(value):
            cls = "nan"
        elif math.isinf(value):
            cls = "inf" if value > 0 else "-inf"
        else:
            num, den = float.as_integer_ratio(value)
            return {"kind": "float", "cls": "finite",
                    "num": str(num), "den": str(den),
                    "value": float.__repr__(value)}
        return {"kind": "float", "cls": cls,
                "num": None, "den": None,
                "value": float.__repr__(value)}
    return {"kind": "other", "cls": None,
            "num": None, "den": None, "value": None}


def assess_edge_readiness(*, model: dict, device: dict,
                          target: str = "local") -> dict:
    errors: dict[str, BaseException] = {}
    cloud_eq: bool | None = None
    local_neq: bool | None = None
    try:
        cloud_eq = bool(target == "cloud_edge")
        if not cloud_eq:
            local_neq = bool(target != "local")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["target_probe"] = exc
    verdict = _judge(
        {"phase": "target", "cloud_eq": cloud_eq,
         "local_neq": local_neq,
         "error_source": "target_probe" if errors else None},
        errors)
    action = verdict.get("action")
    if action == "cloud":
        return {"ready": False, "egress": False,
                "hughes_approval_required": True,
                "reasons": ["cloud edge involves spend "
                            "and data egress"]}
    if action == "unknown_target":
        raise ValueError(f"unknown target: {target!r}")

    errors = {}
    license_name = ""
    size = ram = disk = None
    stage = "license_probe"
    try:
        license_name = str(model.get("license") or "")
        stage = "size_probe"
        size = model.get("size_mb")
        stage = "ram_probe"
        ram = device.get("ram_mb")
        stage = "disk_probe"
        disk = device.get("disk_free_mb")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[stage] = exc
    params: dict[str, Any] = {
        "phase": "assess",
        "error_source": next(iter(errors), None),
        "license_sha256": hashlib.sha256(
            license_name.encode(
                "utf-8", "surrogatepass")).hexdigest(),
        "size": _fact(size),
        "ram": _fact(ram),
        "disk": _fact(disk),
    }
    verdict = _judge(params, errors)
    text = {
        "license_not_allowed":
            f"weight license not allowed: "
            f"{license_name or 'unknown'}",
        "size_invalid": "size_mb missing or invalid",
        "ram_invalid": "ram_mb missing or invalid",
        "disk_invalid": "disk_free_mb missing or invalid",
        "disk_insufficient":
            "insufficient disk for model weights",
        "ram_insufficient":
            "insufficient RAM headroom for local inference",
    }
    reasons = [text[str(code)]
               for code in verdict.get("reasons") or []]
    return {"ready": bool(verdict.get("ready")),
            "egress": False,
            "hughes_approval_required": False,
            "reasons": reasons}
