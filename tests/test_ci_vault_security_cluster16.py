"""cluster16: credential/secret/identity/key file, keychain, bitlocker/
filevault/veracrypt, machine+ssh identity, provisioning profile, bare
service account, login/account/access/connection/server/database/ftp/smtp/
payment/bank/card/billing details, safe/lock/door/vault combination,
social security/ssn, passport number, driver license, tax id, vat number,
iban, swift code, routing/account/card number, credit/debit/payment card,
bank account, sort code, gift card number + CN 防伪码/会员卡号/卡号/密钥文件/
证书文件/私钥文件/银行账号/银行卡账号/支付账号/收款账号/账户号/身份证/护照/驾驶证/
社保号/医保号/纳税人识别号/统一社会信用代码/银行账户/支付账户/收款账户/账户信息/
银行信息/支付信息/证件信息, three mirrors."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ["credential file", "credentials file", "secret file", "identity file",
      "key file", "keyfile", "keychain", "bitlocker", "filevault",
      "veracrypt", "machine identity", "ssh identity",
      "provisioning profile", "service account", "login details",
      "account details", "access details", "connection details",
      "server details", "database details", "ftp details", "smtp details",
      "payment details", "bank details", "card details", "billing details",
      "safe combination", "lock combination", "door combination",
      "vault combination", "combination lock", "social security", "ssn",
      "passport number", "driver license", "drivers license", "tax id",
      "vat number", "iban", "swift code", "routing number",
      "account number", "card number", "credit card", "debit card",
      "payment card", "bank account", "sort code", "gift card number"]
CN = ["防伪码", "会员卡号", "卡号", "密钥文件", "证书文件", "私钥文件",
      "银行账号", "银行卡账号", "支付账号", "收款账号", "账户号", "身份证",
      "护照", "驾驶证", "社保号", "医保号", "纳税人识别号",
      "统一社会信用代码", "银行账户", "支付账户", "收款账户", "账户信息",
      "银行信息", "支付信息", "证件信息"]


def test_en_labels_masked_and_scanned():
    for label in EN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_cn_labels_masked_and_scanned():
    for label in CN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_prose_kept_and_rescan_clean():
    for s in ["credential file format guide", "keychain access prompt",
              "bitlocker recovery reminder", "service account naming policy",
              "login details page redesign", "bank details form layout",
              "safe combination lock product", "credit card payment options",
              "bank account opening guide", "public key fingerprint",
              "卡号 填写说明", "身份证 办理指南", "银行账户 开户流程",
              "证件信息 核对页面"]:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"keychain {V} 卡号 {V} bank account {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
