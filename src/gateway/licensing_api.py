"""商业化技术脚手架端点（E19）：授权校验 + 收款/分发预留口。

边界（W9）：定价、收款、授权模式、分发渠道、给客户时间全部等 Hughes
定。本模块只做 plumbing：
- GET  /v1/license/status   当前授权状态（默认关时明示 disabled）
- POST /v1/license/verify   校验一份许可证载荷（valid/expired/revoked/invalid）
- GET  /v1/commerce/reserved 收款/分发技术预留口状态（未接真实收款、
  未定价、未开放购买——字段如实写 false/null，绝不冒充已上线）
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Body

from src.licensing.license import license_status, verify_license_payload

router = APIRouter(tags=["licensing"])


@router.get("/v1/license/status")
def get_license_status() -> Dict[str, Any]:
    return license_status()


@router.post("/v1/license/verify")
def post_license_verify(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    return verify_license_payload(payload)


@router.get("/v1/commerce/reserved", deprecated=True)
def get_commerce_reserved() -> Dict[str, Any]:
    return {
        "payment": {"enabled": False, "provider": None, "note": "未接真实收款（等 W9 定价/收款决定）"},
        "distribution": {"enabled": False, "channel": None, "note": "未定分发渠道（等 W9）"},
        "pricing": {"enabled": False, "plans": None, "note": "未定价，不展示任何价格"},
        "licensing": license_status(),
    }
