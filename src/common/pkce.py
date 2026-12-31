"""PKCE（RFC 7636）S256 code_challenge 唯一权威单出口。

全球扩展第十三批分片 B 真替换：此前 src/model_hub/oauth 手写
hashlib.sha256 + base64.urlsafe_b64encode().rstrip("=")，且对
非法 code_verifier（空/过短/超长/非法字符）照算不拒。现委托
Authlib（BSD-3-Clause，随包锁 authlib==1.9.5，此前仅 fastmcp-slim
传递依赖、src 零 import）的 authlib.oauth2.rfc7636
create_s256_code_challenge 为唯一 S256 计算权威，本模块只做
verifier 生成；RFC 7636 verifier 形状门（43-128 字符
unreserved 集）判定已真移植到 TS 核心
``sidecar/src/pkce-verifier-judgement.ts``（IPC
``pkce.verifier``，双引擎 203A），本模块只按旧序提取 typed
facts（isinstance 种类、长度、字符类计数、尾换行旗）并按回码
放行/拒绝。verifier 原文绝不进 IPC。核心不可用抛错
fail-closed，绝不本地编造判定、绝不以编造的 accept 产出
challenge。

契约：
- 合法 verifier 的 challenge 与旧手写公式逐字等价（含 RFC 7636
  附录 B 向量）；
- 非法 verifier 抛 ValueError，绝不产出 challenge 进授权请求；
- generate_code_verifier 产出恒为合法 verifier。
"""

from __future__ import annotations

import secrets
from typing import Any

from authlib.oauth2.rfc7636 import create_s256_code_challenge

__all__ = ["generate_code_verifier", "code_challenge_s256"]


def generate_code_verifier() -> str:
    """生成 RFC 7636 合法 code_verifier（96 字符 unreserved 集）。"""
    return secrets.token_urlsafe(64)[:96]


def code_challenge_s256(code_verifier: str) -> str:
    """S256 code_challenge；非法 verifier fail-closed 抛 ValueError。

    形状判定在 TS 核心（dual203 A），本函数只提取探针事实：
    isinstance 种类在先，字符串才数底层存储的字符类计数
    （与旧正则读取的同一缓冲，子类 __len__/__iter__ 谎报不
    生效）；verifier 原文不进 IPC，Authlib 计算留在本地。
    """
    from src.dual_engine.pkce_verifier_judgement import judge

    # pkce-check-b: exact str only -- a subclass encode() lie
    # made Authlib hash different bytes than the verifier the
    # exchange later presents; subclasses judge as "other".
    # Counting is bounded: overlong input reports its true
    # length with all-other counts (sum == length) without
    # iterating/copying a giant string; the TS core still
    # decides accept/reject from the facts.
    plain = ""
    if type(code_verifier) is str:
        length = len(code_verifier)
        facts: dict[str, Any] = {
            "value_kind": "str",
            "length": length,
            "alpha": 0,
            "digit": 0,
            "dash": 0,
            "dot": 0,
            "underscore": 0,
            "tilde": 0,
            "other": 0,
            "trailing_newline": False,
            "distinct": 0,
            "period": 0,
            "predictable": 0,
        }
        if length > 129:
            facts["other"] = length
        else:
            plain = code_verifier
            facts["trailing_newline"] = plain.endswith("\n")
            # pkce-check-d/e: strength measurements only (distinct
            # count, repeated period, predictable run); TS decides
            # weak-verifier rejection, verifier never crosses IPC.
            from src.common.pkce_value import verifier_strength_facts

            distinct, period, run = verifier_strength_facts(plain)
            facts["distinct"] = distinct
            facts["period"] = period
            facts["predictable"] = run
            for char in plain:
                if "A" <= char <= "Z" or "a" <= char <= "z":
                    facts["alpha"] += 1
                elif "0" <= char <= "9":
                    facts["digit"] += 1
                elif char == "-":
                    facts["dash"] += 1
                elif char == ".":
                    facts["dot"] += 1
                elif char == "_":
                    facts["underscore"] += 1
                elif char == "~":
                    facts["tilde"] += 1
                else:
                    facts["other"] += 1
    else:
        facts = {"value_kind": "other"}
    verdict = judge("pkce_verifier_judgement", facts)
    # Verdict garbage (non-dict, evil-eq action) fails closed
    # as ValueError, never AttributeError, never accept.
    action = verdict.get("action") if type(verdict) is dict else None
    if type(action) is not str or action != "accept":
        raise ValueError(
            "code_verifier 不符合 RFC 7636（43-128 字符 unreserved 集），"
            "拒绝生成 code_challenge。"
        )
    return create_s256_code_challenge(plain)
