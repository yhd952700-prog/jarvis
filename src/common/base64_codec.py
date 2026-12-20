"""Base64 编解码唯一权威（backend-five17 分片 B）。

此前 _b64/_unb64 逐字散在 cli.backup / gateway.account_backup /
gateway.auth / kernels.identity._backup / security.evidence
interfaces+local_provider 六处。各处保留原名别名。
identity._backup._unb64 刻意分离：validate=True + BundleError
错误契约（凭据包面），不并入本权威。
"""
from __future__ import annotations

import base64


def b64_encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64_decode(text: str) -> bytes:
    return base64.b64decode(text)


__all__ = ["b64_decode", "b64_encode"]
