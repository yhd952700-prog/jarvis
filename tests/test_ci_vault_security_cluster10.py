"""Phrase/code/key label families + multiword seed space form.

Cluster9 covered joined/single-word labels, but the phrase/code/key
families (``recovery key`` / ``license key`` / ``signing secret`` /
``backup phrase`` ...), short-code labels (``pin/auth/login/access/
otp code 123456``), Chinese ``校验/登录/访问/激活码`` and
``助记词/种子短语`` labels, and the multiword seed space form
(``seed phrase w1 ... w12``, no ``=``) rode redact_text,
leak_violations and leak_scan untouched.  All three mirrors now
judge the same shapes; prose keeps.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    REDACTION_VERSION, contains_secret, leak_violations, redact_text)

VALUE = "abcdef123456"
BAD = (
    f"recovery key {VALUE}", f"recovery_key {VALUE}",
    f"seed phrase {VALUE}", f"mnemonic {VALUE}",
    f"wallet seed {VALUE}", f"private seed {VALUE}",
    f"backup phrase {VALUE}", f"restore phrase {VALUE}",
    f"secret phrase {VALUE}", f"service account key {VALUE}",
    f"ssh key {VALUE}", f"signing secret {VALUE}",
    f"shared secret {VALUE}", f"consumer secret {VALUE}",
    f"client key {VALUE}", f"consumer key {VALUE}",
    f"license key {VALUE}", f"activation key {VALUE}",
    f"product key {VALUE}", f"serial key {VALUE}",
    f"decryption key {VALUE}",
    f"backup_phrase={VALUE}", f"restore_phrase={VALUE}",
    f"secret_phrase={VALUE}", f"login_code={VALUE}",
    f"access_code={VALUE}",
    "pin code 123456", "auth code 123456", "login code 123456",
    "access code 123456", "otp code 123456",
    "校验码 123456", "登录码 123456", "访问码 123456", "激活码 123456",
    f"助记词 {VALUE}", f"种子短语 {VALUE}", f"钱包种子 {VALUE}",
    f"私钥短语 {VALUE}", f"备份短语 {VALUE}",
    f"种子短语：{VALUE}", f"校验码：{VALUE}",
    "seed phrase alpha bravo charlie delta echo foxtrot golf "
    "hotel india juliet kilo lima",
    "mnemonic alpha bravo charlie delta echo foxtrot",
    "助记词 甲 乙 丙 丁 戊 己 庚 辛",
)
GOOD = (
    "the seed phrase is a concept, community=general discussion",
    "seed phrase explained in the guide",
    "mnemonic device helps memory",
    "recovery key rotation scheduled",
    "license key features explained",
    "product key management guide",
    "ssh key fingerprint shown",
    "signing secret rotation policy",
    "shared secret management guide",
    "consumer key explained here",
    "serial key lookup page",
    "pin code required for entry",
    "auth code flow explained",
    "login code generation notes",
    "access code policy document",
    "助记词 管理说明", "种子短语 备份说明", "校验码 生成说明",
)


def test_phrase_code_key_labels_redacted_and_scanned():
    assert REDACTION_VERSION == "58"
    for bad in BAD:
        assert VALUE not in redact_text(bad), bad
        assert "123456" not in redact_text(bad) or VALUE in bad, bad
        assert scan_text(bad), bad
        assert leak_violations(bad), bad
        assert contains_secret(bad), bad


def test_redacted_output_scans_clean():
    for bad in BAD:
        out = redact_text(bad)
        assert scan_text(out) == {}, (bad, out)
        assert leak_violations(out) == [], (bad, out)


def test_prose_keeps():
    for good in GOOD:
        assert redact_text(good) == good, good
        assert scan_text(good) == {}, good
        assert leak_violations(good) == [], good
