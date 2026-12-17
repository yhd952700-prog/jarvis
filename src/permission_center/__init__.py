"""权限中心（D 线第 3 步）：Permission Profile + Approval Policy 真实后端。

权限与审批双轴分离（SPEC §3.3）：权限 = 能不能执行，
审批 = 执行前是否须 Hughes 请示。保留边界 payment/purchase/
contract/spending/credential 始终须批、审批人只能是 Hughes，
不随「全部开放」取消。
"""

from .service import (
    CATEGORIES,
    RESERVED_OPERATIONS,
    PermissionCenterError,
    PermissionCenterService,
)

__all__ = [
    "CATEGORIES",
    "RESERVED_OPERATIONS",
    "PermissionCenterError",
    "PermissionCenterService",
]
