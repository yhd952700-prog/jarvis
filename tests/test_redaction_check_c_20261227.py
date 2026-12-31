"""redaction-check 续批 c 守卫：带前缀凭据/标注形态/厂商令牌/隐形规避/无界形状。

探针假值、临时目录；脱敏、自检、导出闸三面同判，良性文本不误伤。
"""
import time

from src.common.leak_scan import scan_text
from src.common.redaction import (
    leak_violations,
    log_fingerprint,
    pii_violations,
    redact_pii_obj,
    redact_secrets,
    redact_text,
)

V = "FakeSecretValue12345"


def test_prefixed_env_credential_kv_three_surfaces():
    for text in (f"OPENAI_API_KEY={V}", f"DATABASE_PASSWORD={V}",
                 f"MY_TOKEN={V}", f"FOO_KEY={V}", f"export APP_SECRET={V}",
                 f"my-password: {V}"):
        assert V not in redact_text(text), text
        assert leak_violations(text), text
        assert scan_text(text), text
    # 良性近形不误伤；状态词不算导出闸命中
    benign = "monkey=banana hotkey=ctrl key_fp=sha256:abc token_count=5"
    assert redact_text(benign) == benign
    assert not leak_violations(benign)
    assert not scan_text("OPENAI_API_KEY=configured DATABASE_PASSWORD=unset")


def test_fragment_verification_cn_xml_arrow_labels():
    for text in (f"https://app.example/cb#access_token={V}&token_type=bearer",
                 f"verification_code={V}", "security_code=1234", "cvv=123",
                 "验证码：123456", "验证码是 123456",
                 f"<password>{V}</password>", f"password => {V}"):
        out = redact_text(text)
        assert V not in out and "123456" not in out, text
        assert leak_violations(text), text
        assert scan_text(text), text
    assert redact_secrets({"verification_code": "123456", "cvv": "123"}) == {
        "verification_code": "[REDACTED]", "cvv": "[REDACTED]"}


VENDOR_TOKENS = [
    "pplx-0123456789abcdefghijklmnopqrstuv",
    "sbp_0123456789abcdefghijklmnopqrstuv",
    "tskey-api-0123456789abcdefghijklmnopqrstuv",
    "tskey-auth-0123456789abcdefghijklmnopqrstuv",
    "AGE-SECRET-KEY-1QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ",
    "sntrys_eyJ0123456789abcdefghijklmnopqrstuv",
    "phx_0123456789abcdefghijklmnopqrstuv",
    "lsv2_pt_0123456789abcdefghijklmnopqrstuv",
    "pcsk_0123456789abcdefghijklmnopqrstuv",
    "fw_0123456789abcdefghijklmnopqrstuv",
    "ops_eyJ0123456789abcdefghijklmnopqrstuv",
]


def test_vendor_tokens_three_surfaces():
    for token in VENDOR_TOKENS:
        assert token not in redact_text(f"tok {token} end"), token
        assert leak_violations(f"tok {token} end"), token
        assert scan_text(f"tok {token} end"), token
    assert redact_text("perplexity is a metric") == "perplexity is a metric"
    assert not scan_text("age secret key rotation policy")


def test_invisible_format_evasion():
    for text in ("pass\u00adword=" + V, "pass\u034fword=" + V,
                 "pass\u061cword=" + V, "pass\ufe0fword=" + V,
                 "sk-\u00ad0123456789abcdefghijklmnopqrstuv"):
        assert V not in redact_text(text), repr(text)
        assert "0123456789abcdefghij" not in redact_text(text), repr(text)
        assert leak_violations(text), repr(text)
        assert scan_text(text), repr(text)


def test_giant_int_breadth_and_long_token_bounds():
    assert log_fingerprint(10**5000).startswith("sha256:")
    assert redact_pii_obj({"a": 10**5000}) == {"a": "***REDACTED***"}
    assert redact_pii_obj({10**5000: 1}) == {"***REDACTED***": 1}
    assert redact_secrets({"a": 10**5000}) == {"a": "[REDACTED]"}
    assert redact_secrets({"a": float("nan")}) == {"a": "[REDACTED]"}
    big = {f"k{i}": "v" for i in range(20000)}
    assert len(redact_secrets(big)) <= 10001
    assert len(redact_pii_obj(big)) <= 10001
    # 合法形状保活
    assert redact_secrets({"note": "hello", "n": 3}) == {"note": "hello", "n": 3}
    assert redact_pii_obj({"note": "hello", "n": 3}) == {"note": "hello", "n": 3}
    digits = "1" * 100000
    start = time.monotonic()
    assert redact_text(digits) == digits
    assert leak_violations(digits) == []
    assert pii_violations(digits) == []
    assert time.monotonic() - start < 5
