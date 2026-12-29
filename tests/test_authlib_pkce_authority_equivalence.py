"""Authlib PKCE S256 唯一权威等价/负测（全球扩展第十三批分片 B）。

旧面：src/model_hub/oauth.code_challenge_s256 手写
hashlib.sha256 + base64.urlsafe_b64encode().rstrip("=")。
探针实测旧缺陷：空串、过短（5 字符）、超长（129 字符）、含空格等
非 RFC 7636 code_verifier 一律照算 challenge，不 fail-closed——
非法 verifier 能进授权请求，服务端拒绝时只剩难懂的 OAuth 错误。

新契约（src/common/pkce 单出口，Authlib rfc7636 委托）：
- 合法 verifier（43-128 字符 unreserved 集）challenge 与旧公式
  逐字等价，含 RFC 7636 附录 B 向量；
- 非法 verifier（空/过短/超长/非法字符/非 ASCII/非 str）
  fail-closed 抛 ValueError，绝不产出 challenge；
- generate_code_verifier 产出恒合法且每次不同；
- model_hub.oauth 只 re-export 单出口，不再手写哈希/编码。
"""

from __future__ import annotations

import base64
import hashlib
import re
from pathlib import Path

import pytest

from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.model_hub import oauth as oauth_mod

RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
RFC_CHALLENGE = "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
UNRESERVED = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")


def _old_formula(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def test_rfc7636_appendix_b_vector():
    assert code_challenge_s256(RFC_VERIFIER) == RFC_CHALLENGE


@pytest.mark.parametrize(
    "verifier",
    [
        RFC_VERIFIER,
        # pkce-check-d/e: weak/predictable verifiers refused
        # (repeated halves, sequential runs included);
        # equivalence vectors are strong (distinct, aperiodic)
        # ci50: hand-made sequential tails (QwErTyUiOp/1234567890)
        # are predictable verifiers the strength gate rightly
        # refuses; equivalence vectors are hash-derived strong
        # strings instead. RFC7636/Authlib (BSD-3) is the mature
        # S256 authority already in use -- no local re-roll.
        "2KjZ86DtFbLgyf-a6Xz4kChiLc9NHMcu_LuvYN_ffgzCzPJksNRkHNndFZ9ZoFUoQC34QmbNqFUr13z32aPFVQ",  # 86
        ("2KjZ86DtFbLgyf-a6Xz4kChiLc9NHMcu_LuvYN_ffgzCzPJksNRkHNndFZ9ZoFUoQC34QmbNqFUr13z32aPFVQ"
         "5oAt9zozy5KUmwwy1PtL2jPiM4YpgVKzTlBc7puKxQpZ20biPhxoEsLKWTiswtkPXQNLe1xtzBBOJxQ76JCWwA")[:128],
        "xhTbmMddlbIohIVu3_RqhDk1eb5Br7EtgxFSRO6aCEU7UazOZhE",  # 50
        "aB3dF6hJ9kM2pQ5sT8vX1zC4eG7jL0nR3uW6yA9dF2hK5mP8sV1xZ4bE7gJ0",
    ],
)
def test_valid_verifiers_match_old_formula(verifier):
    assert UNRESERVED.match(verifier)
    assert code_challenge_s256(verifier) == _old_formula(verifier)
    # S256 challenge 恒为 43 字符 base64url 无填充
    assert re.fullmatch(r"[A-Za-z0-9\-_]{43}", code_challenge_s256(verifier))


@pytest.mark.parametrize(
    "verifier",
    [
        "",
        "short",
        "a" * 42,
        "a" * 129,
        "a b" * 20,  # 空格非法
        "a+b" * 20,  # '+' 不在 unreserved 集
        "a/b" * 20,  # '/' 不在 unreserved 集
        "a=b" * 20,  # '=' 填充符非法
        "é" * 50,  # 非 ASCII
        None,
        12345,
        b"a" * 50,
    ],
)
def test_invalid_verifiers_fail_closed(verifier):
    with pytest.raises(ValueError):
        code_challenge_s256(verifier)  # type: ignore[arg-type]


def test_generated_verifier_always_valid_and_unique():
    seen = {generate_code_verifier() for _ in range(64)}
    assert len(seen) == 64
    for verifier in seen:
        assert UNRESERVED.match(verifier)
        assert code_challenge_s256(verifier) == _old_formula(verifier)


def test_oauth_reexports_single_exit_without_handwritten_hash():
    assert oauth_mod.code_challenge_s256 is code_challenge_s256
    assert oauth_mod.generate_code_verifier is generate_code_verifier
    source = Path(oauth_mod.__file__).read_text(encoding="utf-8")
    assert "hashlib.sha256" not in source
    assert "urlsafe_b64encode" not in source
