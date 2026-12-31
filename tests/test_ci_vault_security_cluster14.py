"""cluster14: ticket/assertion/verifier/salt/hash/macaroon/keytab/pass/
mnemonic+response code/security Q&A/biometric/certificate labels + CN
证书/签名/生物特征/密保问题/安全问题, three mirrors."""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"
EN = ["ticket", "kerberos ticket", "service ticket", "assertion",
      "saml assertion", "client assertion", "code verifier", "verifier",
      "salt", "password salt", "hash", "password hash", "macaroon",
      "keytab", "pass", "access pass", "mnemonic code", "response code",
      "security question", "security answer", "biometric", "fingerprint",
      "face id", "voiceprint", "certificate", "digital signature"]
CN = ["证书", "数字证书", "签名", "数字签名", "指纹", "人脸", "声纹",
      "虹膜", "生物特征", "密保问题", "安全问题"]


def test_en_labels_masked_and_scanned():
    for label in EN:
        for sep in [" ", ": ", "="]:
            s = f"{label}{sep}{V}"
            assert V not in redact_text(s), s
            assert leak_violations(s), s
            assert total_hits(scan_text(s)), s
    for label in ["mnemonic code", "response code"]:
        s = f"{label} 123456"
        assert "123456" not in redact_text(s), s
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
    for s in ["ticket to ride", "response code 200 ok", "hash browns recipe",
              "salt and pepper", "certificate of completion ceremony",
              "security question settings page", "public key fingerprint",
              "证书 颁发仪式", "签名 活动现场", "密保问题 设置页面"]:
        assert redact_text(s) == s, s
    assert REDACTION_VERSION == "53"
    out = redact_text(f"ticket {V} 证书 {V}")
    assert not leak_violations(out) and not total_hits(scan_text(out))
