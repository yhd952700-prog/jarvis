"""email-validator 真替换等价/负测（全球扩展第八批分片 A）。

InputValidator.validate_email 的邮箱语法判定唯一权威是 email-validator
（check_deliverability=False：只验语法，不做 DNS、不出网），手写正则
_EMAIL_PATTERN 已删。保契约：ValidationResult 形状、3-254 长度门、
XSS 警告、"Invalid email format" 文案。

与旧手写正则的差异是刻意的：
- 收紧（旧误收 -> 拒绝）：尾随换行（旧 $ 匹配）、双点、本地部首尾点、
  域标签连字符首尾、超 63 字符域标签、域首点。
- 拓宽（旧误拒 -> 接受）：RFC 合法的 unicode 本地部/域、!# 等 atext
  字符、单字符 TLD。
脱敏/PII 扫描正则（common/redaction、knowledge/pii）是扫描面不是校验
面，不在本替换范围。
"""

import pytest

from src.security.input_sanitizer import InputValidator, ValidationStatus


@pytest.fixture()
def validator():
    return InputValidator()


VALID = [
    "user@example.com",
    "first.last+tag@sub.example.co.uk",
    "user_name@example-domain.com",
    "a@b.co",
    "USER@EXAMPLE.COM",
    "user%name@example.com",
    # 拓宽：RFC 合法、旧正则误拒
    "user@example.c",
    "用户@example.com",
    "user@例子.com",
    "user!name@example.com",
    "user#name@example.com",
]

INVALID = [
    "plainaddress",
    "@example.com",
    "user@",
    "user@example",
    "user@@example.com",
    "user@exam_ple.com",
    "user name@example.com",
    "user@exam ple.com",
    "user@[127.0.0.1]",
    '"user name"@example.com',
    "user@exam!ple.com",
    "user@example.com.",
    " user@example.com",
    "user@example.com ",
    "a@b",
    "user@localhost",
    "user@example.123",
    # 收紧：旧正则误收
    "user@example..com",
    ".user@example.com",
    "user.@example.com",
    "us..er@example.com",
    "user@-example.com",
    "user@example-.com",
    "user@.example.com",
    "user@example.com\n",
    "user@" + "a" * 64 + ".com",
]


@pytest.mark.parametrize("email", VALID)
def test_valid_emails_accepted(validator, email):
    result = validator.validate_email(email)
    assert result.is_valid, (email, result.errors)
    assert result.sanitized_value == email
    assert result.errors == []


@pytest.mark.parametrize("email", INVALID)
def test_invalid_emails_rejected(validator, email):
    result = validator.validate_email(email)
    assert not result.is_valid, email
    assert result.status == ValidationStatus.INVALID
    assert "Invalid email format" in result.errors


def test_length_gate_preserved(validator):
    # 254 上限先于语法判定（validate_string 契约不变）
    too_long = "u" * 243 + "@example.com"
    assert len(too_long) > 254
    result = validator.validate_email(too_long)
    assert not result.is_valid
    assert any("too long" in e for e in result.errors)


def test_non_string_rejected(validator):
    result = validator.validate_email(None)  # type: ignore[arg-type]
    assert not result.is_valid
    assert result.status == ValidationStatus.INVALID


def test_no_deliverability_dns(validator):
    # 不存在的域只验语法：check_deliverability=False，不出网不查 DNS
    result = validator.validate_email("user@nonexistent-domain-xyz-12345.com")
    assert result.is_valid, result.errors


def test_email_validator_is_the_authority():
    # 权威钉：手写正则已删，判定走 email_validator 库
    assert not hasattr(InputValidator, "_EMAIL_PATTERN")
    import src.common.email_check as exit_module
    import src.security.input_sanitizer as module

    # 单出口收敛 (wiring146): sanitizer 不再直引库, 判定走 email_check
    assert not hasattr(module, "validate_email_address")
    assert exit_module.validate_email.__module__.startswith("email_validator")
