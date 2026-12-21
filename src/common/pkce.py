"""PKCE（RFC 7636）S256 code_challenge 唯一权威单出口。

全球扩展第十三批分片 B 真替换：此前 src/model_hub/oauth 手写
hashlib.sha256 + base64.urlsafe_b64encode().rstrip("=")，且对
非法 code_verifier（空/过短/超长/非法字符）照算不拒。现委托
Authlib（BSD-3-Clause，随包锁 authlib==1.9.5，此前仅 fastmcp-slim
传递依赖、src 零 import）的 authlib.oauth2.rfc7636
create_s256_code_challenge 为唯一 S256 计算权威，本模块只做
RFC 7636 verifier 形状门（43-128 字符 unreserved 集）fail-closed
校验与 verifier 生成，不再手写哈希/编码。

契约：
- 合法 verifier 的 challenge 与旧手写公式逐字等价（含 RFC 7636
  附录 B 向量）；
- 非法 verifier 抛 ValueError，绝不产出 challenge 进授权请求；
- generate_code_verifier 产出恒为合法 verifier。
"""

from __future__ import annotations

import re
import secrets

from authlib.oauth2.rfc7636 import create_s256_code_challenge

__all__ = ["generate_code_verifier", "code_challenge_s256"]

# RFC 7636 §4.1：code_verifier = 43*128unreserved，
# unreserved = ALPHA / DIGIT / "-" / "." / "_" / "~"
_VERIFIER_RE = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")


def generate_code_verifier() -> str:
    """生成 RFC 7636 合法 code_verifier（96 字符 unreserved 集）。"""
    return secrets.token_urlsafe(64)[:96]


def code_challenge_s256(code_verifier: str) -> str:
    """S256 code_challenge；非法 verifier fail-closed 抛 ValueError。"""
    if not isinstance(code_verifier, str) or not _VERIFIER_RE.match(code_verifier):
        raise ValueError(
            "code_verifier 不符合 RFC 7636（43-128 字符 unreserved 集），"
            "拒绝生成 code_challenge。"
        )
    return create_s256_code_challenge(code_verifier)
