"""Base64 编解码唯一权威（backend-five17 分片 B）。

此前 _b64/_unb64 逐字散在 cli.backup / gateway.account_backup /
gateway.auth / kernels.identity._backup / security.evidence
interfaces+local_provider 六处。各处保留原名别名。
identity._backup._unb64 刻意分离：validate=True + BundleError
错误契约（凭据包面），不并入本权威。

encoding-sweep2（2026-12-26）：全仓直调 b64decode/urlsafe_b64decode
统一走本权威（唯一例外 ai/host_command 检测扫描面，宽松解码是
检测语义）。默认 validate=False 会静默丢弃非字母表字符，损坏的
salt/hash/签名会被当完好解码；urlsafe 面另拒标准字母表 +/ 与
尾部多余数据，缺失 padding 仍容忍（JWT/VAPID 形态）。
"""
from __future__ import annotations

import base64
import binascii
import re

from .codec_value import codec_b64_compact_or_none, codec_b64_raw_or_none

_URLSAFE_RE = re.compile(r"^[A-Za-z0-9_-]*={0,2}$")


def b64_encode(raw: bytes) -> str:
    judged = codec_b64_raw_or_none(raw)
    if judged is None:
        raise TypeError("a bytes-like object is required")
    return base64.b64encode(judged).decode("ascii")


def _compact(text: str | bytes) -> str:
    # codec-check 20261227: exact text/bytes only, ASCII whitespace
    # only stripped; garbage (None/int/container, unicode
    # whitespace) is refused, never stringified into decodable text.
    compact = codec_b64_compact_or_none(text)
    if compact is None:
        raise binascii.Error("Only base64 data is allowed")
    return compact


def b64_decode(text: str | bytes) -> bytes:
    # validate=True: default mode silently discards non-alphabet
    # characters, so a corrupted salt/hash/signature ("AP8=!!!")
    # decoded as if intact.
    return base64.b64decode(_compact(text), validate=True)


def b64_decode_urlsafe(text: str | bytes) -> bytes:
    compact = _compact(text)
    if not _URLSAFE_RE.match(compact) or len(compact.rstrip("=")) % 4 == 1:
        raise binascii.Error("Only base64url data is allowed")
    compact += "=" * (-len(compact) % 4)
    return base64.b64decode(compact, altchars=b"-_", validate=True)


__all__ = ["b64_decode", "b64_decode_urlsafe", "b64_encode"]
