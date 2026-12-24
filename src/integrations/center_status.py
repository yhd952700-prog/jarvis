"""连接中心接通判定与状态字典唯一权威在 TS 核心
（双引擎 252A）。

github_digest / notion_connect / slack_status 此前逐字复制
``_center_<svc>_connected`` 与 ``*_status`` 状态字典骨架（仅
service_id、route_label、source、missing、setup_steps 不同），
后收敛为本模块 Python 判定；现判定（center None 不探针回
False、探针 Exception 塌缩 False、探针结果原样透传不强制
bool、状态字典骨架与 configured/not_configured 选取及固定
route/risk/字段序）已真移植到
``sidecar/src/center-status-judgement.ts``（IPC
``center.status``），本模块只按旧序探针提取 typed facts
（布尔；center 对象/service id/space 值/探针结果/标签/原文
列表/异常原文不进 IPC）并按回码本地回填（configured 与
missing/setup_steps 保身份）。给定 space_id 时走真 Space
信封、省略走 global_legacy 桶；跨 Space 连接不可见的判定
仍在探针 ``account_connected``。核心不可用抛错 fail-closed
（连 center None 的 False 也不本地编造）。本叶模块不导入
connection_center（避冷导入与凭证面），中心对象由调用方
注入；``_default_center`` 懒导入各模块保留（刻意分离）。
"""
from __future__ import annotations

from typing import Any

__all__ = ["center_connected", "connection_status_dict"]


def _judge(params: dict[str, Any],
           space_id: Any = None) -> dict[str, Any]:
    from src.dual_engine import center_status_judgement as contract

    return contract.judge(
        "center_status_judgement", params, space_id=space_id)


def center_connected(center: Any, service_id: str,
                     space_id: Any = None) -> bool:
    """连接中心某服务是否已连接。中心未传/不可用时 False。"""
    if center is None:
        verdict = _judge(
            {"phase": "connected", "center_is_none": True},
            space_id=space_id)
        result = None
    else:
        try:
            # B14：账号面判定（旧条目先等价迁入），不再读单条目状态。
            from .connect_apps import account_connected

            result = account_connected(center, service_id, space_id)
        except Exception:  # noqa: BLE001 - 探针不可用塌缩 False
            verdict = _judge(
                {"phase": "connected", "center_is_none": False,
                 "probe_error": True},
                space_id=space_id)
            result = None
        else:
            verdict = _judge(
                {"phase": "connected", "center_is_none": False,
                 "probe_error": False},
                space_id=space_id)
    if verdict.get("action") == "probe_result":
        return result
    return False


def connection_status_dict(configured: bool, *, route_label: str,
                           source: str, missing: list[str],
                           setup_steps: list[str]) -> dict[str, Any]:
    """接通状态字典骨架（给设置页与 ``/v1/connections`` 用）。"""
    verdict = _judge(
        {"phase": "status_dict",
         "configured_truthy": bool(configured)})
    values: dict[str, Any] = {
        "configured": configured,
        "status": verdict["status"],
        "route": verdict["route"],
        "route_label": route_label,
        "risk": verdict["risk"],
        "source": source,
        "missing": missing,
        "setup_steps": setup_steps,
    }
    return {key: values[key] for key in verdict["keys"]}
