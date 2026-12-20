"""连接中心接通判定与状态字典唯一权威（backend-five19 分片 B）。

github_digest / notion_connect / slack_status 此前逐字复制
``_center_<svc>_connected`` 与 ``*_status`` 状态字典骨架（仅
service_id、route_label、source、missing、setup_steps 不同）。
本叶模块不导入 connection_center（避冷导入与凭证面），中心对象
由调用方注入；``_default_center`` 懒导入各模块保留（刻意分离）。
给定 space_id 时跨 Space 连接不可见，省略走 Owner 单连接旧路径。
"""
from __future__ import annotations

from typing import Any, Dict, List

__all__ = ["center_connected", "connection_status_dict"]


def center_connected(center: Any, service_id: str,
                     space_id: Any = None) -> bool:
    """连接中心某服务是否已连接。中心未传/不可用时 False。"""
    if center is None:
        return False
    try:
        entry = (center.get(service_id, space_id=space_id)
                 if space_id is not None else center.get(service_id))
    except Exception:
        return False
    return bool(entry) and entry.get("status") == "connected"


def connection_status_dict(configured: bool, *, route_label: str,
                           source: str, missing: List[str],
                           setup_steps: List[str]) -> Dict[str, Any]:
    """接通状态字典骨架（给设置页与 ``/v1/connections`` 用）。"""
    return {
        "configured": configured,
        "status": "configured" if configured else "not_configured",
        "route": "official_api",
        "route_label": route_label,
        "risk": "low",
        "source": source,
        "missing": missing,
        "setup_steps": setup_steps,
    }
