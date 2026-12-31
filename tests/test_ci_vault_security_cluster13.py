"""Code-label remainder family.

Cluster8-12 covered token/key/secret/phrase/code labels, but the
code-label remainder (activation/device/user/pairing/link/setup/
enrollment/provisioning/claim/redeem/redemption/promo/discount/
secret/entry/door/gate/lock/alarm/safe/vault/bank/card/temporary/
temp/signin/sign-in/two-step/step-up/challenge/unlock/verify/
email/sms/text/phone/mobile/whatsapp/telegram code), cvv/cvc and
recovery phrase still leaked credential-like space values (and
short numeric codes) on all three mirrors, as did Chinese 通行码/
门禁码/配对码/设备码/用户码/礼品码/优惠码/临时码/一次性码/
短信码/邮箱码/手机码/密令/暗号/暗语/通行证/密保.  Values must
look like credentials, prose keeps, public-key material stays
unmasked.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import (
    REDACTION_VERSION, contains_secret, leak_violations, redact_text)

VALUE = "Abcdef123456"
EN_CODE = (
    "activation", "device", "user", "pairing", "link", "setup",
    "enrollment", "provisioning", "claim", "redeem", "redemption",
    "promo", "discount", "secret", "entry", "door", "gate", "lock",
    "alarm", "safe", "vault", "bank", "card", "temporary", "temp",
    "signin", "sign-in", "two-step", "step-up", "challenge",
    "unlock", "verify", "email", "sms", "text", "phone", "mobile",
    "whatsapp", "telegram",
)
CN_CODE = (
    "通行码", "门禁码", "配对码", "设备码", "用户码", "礼品码",
    "优惠码", "临时码", "一次性码", "短信码", "邮箱码", "手机码",
)
CN_SPACE = ("密令", "暗号", "暗语", "通行证", "密保")
BAD = tuple(
    [f"{name} code {VALUE}" for name in EN_CODE]
    + [f"{name} code 123456" for name in EN_CODE]
    + [f"cvv {VALUE}", f"cvc {VALUE}", f"recovery phrase {VALUE}"]
    + [f"{name} {VALUE}" for name in CN_CODE + CN_SPACE]
    + [f"{name} 123456" for name in CN_CODE]
    + [f"通行码：{VALUE}", f"密令={VALUE}"]
)
GOOD = (
    "activation code required",
    "device code flow diagram",
    "user code expired",
    "pairing code instructions",
    "setup code guide",
    "promo code terms apply",
    "discount code policy",
    "secret code of conduct",
    "door code panel installed",
    "gate code reader broken",
    "lock code mechanism",
    "alarm code panel",
    "safe code dial",
    "vault code door",
    "bank code lookup table",
    "card code printed on back",
    "temporary code path removed",
    "challenge code review",
    "unlock code instructions",
    "email code template",
    "sms code provider",
    "phone code country list",
    "cvv field is required",
    "recovery phrase education",
    "public key fingerprint",
    "通行码使用说明",
    "门禁码保管须知",
    "配对码操作指南",
    "优惠码使用规则",
    "密保问题设置",
    "暗号 对不上",
    "通行证办理流程",
)


def test_code_label_remainder_redacted_and_scanned():
    assert REDACTION_VERSION == "45"
    for bad in BAD:
        assert VALUE not in redact_text(bad), bad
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
