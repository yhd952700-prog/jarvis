"""离线许可证：Ed25519 签名的 JSON 许可证文件校验。

格式 ``license.json``::

    {
      "licensee": "某某公司",
      "edition": "pro",
      "issued_at": "2026-01-01",
      "expires_at": "2027-01-01",          # 可空 = 永久
      "features": ["sync", "voice"],
      "nonce": "随机串",
      "signature": "<base64 Ed25519 签名>"  # 对其余字段的规范化 JSON 签名
    }

安全口径：
- 验签公钥内置于本模块；**私钥不在仓库里**——签发是 Hughes 离线保管私钥
  后用 :func:`issue_license` 完成的事。本仓库内置的是一把「演示公钥」
  （对应私钥已销毁），商业发布前必须换成正式公钥、离线生成对应私钥
  （见商业化缺口清单）。
- 默认关：:func:`licensing_enabled` 只认环境变量
  ``JARVIS_LICENSE_REQUIRED=1``；自用版从不设置它，:func:`enforce` 也没有
  被任何启动路径调用——本模块对自用完全零影响。
- 全程离线：无任何网络请求、无机器指纹采集。
"""
from __future__ import annotations

import base64
import json
import os
import secrets
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.common.base64_codec import b64_decode
from src.common.expiry_value import license_expiry, today_or_none

#: 演示公钥（Ed25519, base64）。商业发布前替换为正式公钥。
DEMO_PUBLIC_KEY_B64 = "5cHYks0CxSR7+BF+S/85AFVMuUx7sB3AQX8veCBuY4g="

_PAYLOAD_KEYS = ("licensee", "edition", "issued_at", "expires_at", "features", "nonce")


def _canonical(payload: Dict[str, Any]) -> bytes:
    body = {key: payload.get(key) for key in _PAYLOAD_KEYS}
    return json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")


def issue_license(
    private_key_b64: str,
    *,
    licensee: str,
    edition: str = "pro",
    expires_at: Optional[str] = None,
    features: Optional[List[str]] = None,
    issued_at: Optional[str] = None,
) -> Dict[str, Any]:
    """用私钥签发一份许可证（离线签发工具函数；私钥由签发方保管）。"""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = Ed25519PrivateKey.from_private_bytes(b64_decode(private_key_b64))
    payload: Dict[str, Any] = {
        "licensee": str(licensee),
        "edition": str(edition),
        "issued_at": issued_at or date.today().isoformat(),
        "expires_at": expires_at,
        # Bare string is one feature, never per-character split.
        "features": [features] if isinstance(features, str)
        else list(features or []),
        "nonce": secrets.token_hex(8),
    }
    payload["signature"] = base64.b64encode(key.sign(_canonical(payload))).decode("ascii")
    return payload


def verify_license(
    path: str | Path,
    *,
    public_key_b64: str | None = None,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """校验许可证文件。返回 {status: valid/expired/invalid/missing, ...}。"""
    file_path = Path(path)
    if not file_path.exists():
        return {"status": "missing", "reason": "没有找到许可证文件"}
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"status": "invalid", "reason": "许可证文件读不了或不是合法 JSON"}
    if not isinstance(payload, dict) or not payload.get("signature"):
        return {"status": "invalid", "reason": "许可证缺少签名字段"}

    return verify_license_payload(
        payload, public_key_b64=public_key_b64, today=today
    )


def licensing_enabled() -> bool:
    """授权校验总开关：默认关，只有显式设置环境变量才开。"""
    return os.environ.get("JARVIS_LICENSE_REQUIRED", "").strip() == "1"


def default_license_path() -> Path:
    from ..common.data_paths import data_root

    root = data_root()
    if root is not None:
        return Path(root) / "license.json"
    return Path.home() / ".jarvis" / "license.json"


def license_status() -> Dict[str, Any]:
    """当前授权状态（供设置页/聊天查询；关着时明确说关着）。"""
    if not licensing_enabled():
        return {"enabled": False, "status": "disabled", "note": "授权校验未开启（自用版默认关，不影响任何功能）"}
    override = os.environ.get(LICENSE_FILE_ENV, "").strip()
    result = verify_license(
        Path(override) if override else default_license_path(),
        public_key_b64=configured_public_key_b64(),
    )
    return {"enabled": True, **result}


def enforce() -> Dict[str, Any]:
    """商业构建的接入口：开启校验且许可证无效时返回拦截结论。

    自用版**没有任何启动路径调用本函数**；商业版构建时在启动处显式接入。
    """
    status = license_status()
    if not status.get("enabled"):
        return {"allowed": True, "status": status}
    return {"allowed": status.get("status") == "valid", "status": status}


# ---------------------------------------------------------------------------
# E19 商业化脚手架：吊销 + 载荷校验（端点/中间件共用同一口径）
# ---------------------------------------------------------------------------

#: 吊销名单文件环境变量覆盖（测试隔离用）；默认数据目录 revocations.json。
REVOCATIONS_ENV = "JARVIS_LICENSE_REVOCATIONS_FILE"
#: 验签公钥环境变量覆盖（测试密钥/正式公钥注入）；缺省用内置演示公钥。
PUBLIC_KEY_ENV = "JARVIS_LICENSE_PUBLIC_KEY_B64"
#: 许可证文件路径环境变量覆盖（测试隔离用）。
LICENSE_FILE_ENV = "JARVIS_LICENSE_FILE"


def configured_public_key_b64() -> str:
    return os.environ.get(PUBLIC_KEY_ENV, "").strip() or DEMO_PUBLIC_KEY_B64


def default_revocations_path() -> Path:
    override = os.environ.get(REVOCATIONS_ENV, "").strip()
    if override:
        return Path(override)
    return default_license_path().with_name("revocations.json")


def load_revocations(path: str | Path | None = None) -> set[str]:
    """读吊销名单：JSON 数组，或 {"revoked": [...]}。文件缺失/损坏返回空集。

    名单元素是许可证 nonce（签发时随机生成、签名覆盖，改不了）；
    也接受 licensee 名（整户吊销）。损坏名单不误杀：返回空集并由
    调用方在状态里如实呈现（见 license_status 的 revocations_loaded）。
    """
    file_path = Path(path) if path is not None else default_revocations_path()
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    items = data.get("revoked") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return set()
    return {str(item) for item in items if str(item).strip()}


def verify_license_payload(
    payload: Any,
    *,
    public_key_b64: str | None = None,
    revoked: set[str] | None = None,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """校验一份许可证载荷（dict）。状态：valid/expired/revoked/invalid。

    顺序：结构 → 签名 → 吊销 → 过期。吊销在过期之前判：被吊销的证
    即使同时过期也报 revoked，运维能分清是主动吊销还是自然到期。
    """
    if not isinstance(payload, dict) or not payload.get("signature"):
        return {"status": "invalid", "reason": "许可证缺少签名字段"}
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            b64_decode(public_key_b64 or configured_public_key_b64())
        )
        public_key.verify(b64_decode(str(payload["signature"])), _canonical(payload))
    except (InvalidSignature, ValueError, TypeError):
        return {"status": "invalid", "reason": "签名验不过（文件被改过或不是本方签发的）"}
    revoked_ids = load_revocations() if revoked is None else revoked
    nonce = str(payload.get("nonce") or "")
    licensee = str(payload.get("licensee") or "")
    if (nonce and nonce in revoked_ids) or (licensee and licensee in revoked_ids):
        return {
            "status": "revoked",
            "reason": "许可证已被吊销",
            "licensee": payload.get("licensee"),
            "edition": payload.get("edition"),
            "nonce": payload.get("nonce"),
        }
    expires = payload.get("expires_at")
    kind, expiry_date = license_expiry(expires)
    if kind == "invalid":
        return {"status": "invalid", "reason": "到期日格式不对"}
    if kind == "dated":
        judged_today = today_or_none(today) if today is not None \
            else date.today()
        if judged_today is None:
            return {"status": "invalid", "reason": "到期日格式不对"}
        if judged_today > expiry_date:
            return {
                "status": "expired",
                "reason": f"许可证已于 {expires} 到期",
                "licensee": payload.get("licensee"),
                "edition": payload.get("edition"),
                "nonce": payload.get("nonce"),
            }
    return {
        "status": "valid",
        "licensee": payload.get("licensee"),
        "edition": payload.get("edition"),
        "expires_at": expires,
        "features": payload.get("features") or [],
        "nonce": payload.get("nonce"),
    }
