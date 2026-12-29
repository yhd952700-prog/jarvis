"""pyotp TOTP 唯一权威等价/负测（全球扩展第十九批分片 A）。

旧面三套并存：gateway/totp 手写 RFC 6238、security/authentication
pyotp 受保护导入 + 手写 _verify_manual 回退、两处各一份密钥生成与
otpauth URI 拼接。探针实测旧缺陷（基线 e3fc076b）：

* gateway verify 把非数字全剥掉，``abc996554xyz`` 照样通过；
* counter >= 2**64 抛 struct.error、digits=0/-1 返回怪值；
* 1 字节弱密钥（``MY======``）照收；
* URI 中 principal 的 ``/`` 未转义，label 结构可被打穿。

pyotp 已声明（[security] extra pyotp>=2.9.0）、锁 2.10.0。本批升
基础依赖，收 src/common/totp_core.py 单出口为唯一权威，两处调用方
全委托、删手写 HMAC/动态截断；合法密钥/验证码数值契约不变（RFC
6238 向量），坏密钥/坏参数/带字母验证码一律 fail-closed。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.totp_core import (
    code_at_counter,
    generate_secret,
    provisioning_uri,
    verify_code_at,
)
from src.gateway.totp import provisioning_uri as gateway_uri
from src.gateway.totp import totp_code_at, verify_totp_code
from src.security.authentication import TotpMfaProvider

REPO_ROOT = Path(__file__).resolve().parents[1]
SECRET = "JBSWY3DPEHPK3PXP"  # "Hello!\xde\xad\xbe\xef" 的 Base32，10 字节


def test_pyotp_is_sole_totp_authority() -> None:
    common = (REPO_ROOT / "src/common/totp_core.py").read_text(encoding="utf-8")
    assert "import pyotp" in common
    for rel in ("src/gateway/totp.py", "src/security/authentication.py"):
        source = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "src.common.totp_core" in source, rel
        # 手写 HMAC 动态截断必须删净，不留第二实现/回退。
        for marker in ("struct.pack(\">Q\"", "0x7FFFFFFF", "_verify_manual",
                       "import pyotp"):
            assert marker not in source, (rel, marker)


@pytest.mark.parametrize(
    "counter,expected",
    [(0, "282760"), (1, "996554"), (2, "602287"), (37037036, "071271")],
)
def test_code_at_counter_matches_rfc6238(counter: int, expected: str) -> None:
    assert code_at_counter(SECRET, counter) == expected
    assert totp_code_at(SECRET, counter) == expected


def test_lowercase_and_padded_secret_equivalent() -> None:
    assert code_at_counter(SECRET.lower(), 1) == "996554"
    assert code_at_counter(f"  {SECRET}  ", 1) == "996554"


def test_generate_secret_shape() -> None:
    secret = generate_secret()
    assert len(secret) == 32
    assert code_at_counter(secret, 1) is not None
    assert generate_secret() != secret


def test_verify_window_and_replay_step() -> None:
    # now=59 -> step 1；±1 窗口内 step 0/2 的码也通过并回报其步。
    assert verify_code_at(SECRET, "996554", now=59) == 1
    assert verify_code_at(SECRET, "282760", now=59) == 0
    assert verify_code_at(SECRET, "602287", now=59) == 2
    assert verify_code_at(SECRET, "000000", now=59) is None
    assert verify_totp_code(SECRET, "996 554", now=59) == 1
    # Shadow digits fold at the presented-code authority
    # (code-check-b); pyotp still computes the OTP itself.
    assert verify_code_at(SECRET, "９９６５５４", now=59) == 1


@pytest.mark.parametrize(
    "code",
    ["abc996554xyz", "99655", "9965544", "", "99655a"],
)
def test_verify_rejects_malformed_code(code: str) -> None:
    assert verify_code_at(SECRET, code, now=59) is None
    assert verify_totp_code(SECRET, code, now=59) is None


@pytest.mark.parametrize(
    "secret,counter,digits",
    [
        ("", 1, 6),
        ("!!!!", 1, 6),
        ("MY======", 1, 6),  # 1 字节弱密钥
        ("JBSWY3DP EHPK3PXP", 1, 6),  # 内部空格
        (SECRET, -1, 6),
        (SECRET, 2**64, 6),
        (SECRET, 1, 0),
        (SECRET, 1, -1),
        (SECRET, 1, 9),
        (SECRET, True, 6),
        (None, 1, 6),
    ],
)
def test_code_at_counter_fail_closed(secret, counter, digits) -> None:
    assert code_at_counter(secret, counter, digits=digits) is None


def test_provisioning_uri_escapes_label_and_keeps_params() -> None:
    uri = provisioning_uri(SECRET, "a/b:c?d", issuer="Jarvis")
    assert uri.startswith("otpauth://totp/Jarvis:a%2Fb%3Ac%3Fd?")
    assert f"secret={SECRET}" in uri
    assert "issuer=Jarvis" in uri
    assert "algorithm=SHA1" in uri
    assert "digits=6" in uri
    assert "period=30" in uri
    assert gateway_uri(SECRET, "alice") == provisioning_uri(SECRET, "alice")


def test_security_provider_delegates() -> None:
    provider = TotpMfaProvider()
    secret = provider.generate_secret()
    assert len(secret) == 32
    uri = provider.get_provisioning_uri(SECRET, "alice", "Jarvis AI OS")
    assert uri.startswith("otpauth://totp/")
    assert f"secret={SECRET}" in uri
    # 坏参数构造即 fail-closed，不静默回退手写。
    with pytest.raises(ValueError):
        TotpMfaProvider(digits=0)
    with pytest.raises(ValueError):
        TotpMfaProvider(period=0)
    assert provider.verify_code(SECRET, "abc996554xyz") is False
    assert provider.verify_code("", "996554") is False
