"""cluster15: nonce/attestation/keypair/key+secret material/backup+recovery
codes/authenticator/cert/thumbprint/jwk/xprv/chain code/entropy + code-prefix
family (check/control/safety/rescue/emergency/master/override/bypass/admin/
root/superuser/maintenance/service/technician/installer/dealer/factory/
engineering/debug/diagnostic) + CN 密匙/秘钥/恢复短语/备份码/密钥对/密钥库/
信任库/掌纹/生物识别/授权码/许可码/银行卡号/身份证号/护照号/证件号,
three mirrors."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ["nonce", "attestation", "keypair", "key pair", "key material",
      "secret material", "backup codes", "recovery codes", "authenticator",
      "cert", "cert chain", "thumbprint", "jwk", "xprv", "chain code",
      "entropy"]
CODE = ["check", "control", "safety", "rescue", "emergency", "master",
        "override", "bypass", "admin", "root", "superuser", "maintenance",
        "service", "technician", "installer", "dealer", "factory",
        "engineering", "debug", "diagnostic"]
CN = ["密匙", "秘钥", "恢复短语", "备份码", "密钥对", "密钥库", "信任库",
      "掌纹", "生物识别", "授权码", "许可码", "银行卡号", "身份证号",
      "护照号", "证件号"]


def test_en_labels_masked_and_scanned():
    for label in EN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s


def test_code_prefixes_masked_and_scanned():
    for prefix in CODE:
        for val in [V, "123456"]:
            s = f"{prefix} code {val}"
            assert val not in redact_text(s), s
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
    for s in ["nonce reuse warning", "cert renewal reminder",
              "entropy pool low", "admin code review meeting",
              "service code of conduct", "public key fingerprint",
              "授权码 使用说明", "身份证号 填写说明", "掌纹 识别功能介绍"]:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "58"
    out = redact_text(f"nonce {V} 密匙 {V} admin code 123456")
    assert not leak_violations(out) and not total_hits(scan_text(out))
