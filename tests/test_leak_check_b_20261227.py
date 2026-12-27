"""leak-check 续批 b 守卫：厂商令牌/PGP/空用户 userinfo/Bearer 无空格。"""
from src.common.redaction import redact_text, leak_violations
from src.common.leak_scan import scan_text

VENDOR = [
    "SG." + "a" * 22 + "." + "b" * 43,
    "shpat_" + "a" * 32,
    "sq0atp-" + "a" * 22,
    "sq0csp-" + "a" * 43,
    "EAACEdEose0cBA" + "a" * 20,
    "1//0" + "a" * 30,
    "SK" + "1" * 32,
]

def test_vendor_tokens_redacted_and_flagged():
    for tok in VENDOR:
        assert tok not in redact_text("x " + tok + " y"), tok
        assert leak_violations(tok), tok
        assert scan_text(tok), tok

def test_pgp_private_key_block():
    s = "-----BEGIN PGP PRIVATE KEY BLOCK-----\nabcsecret\n-----END PGP PRIVATE KEY BLOCK-----"
    assert "abcsecret" not in redact_text(s)
    assert leak_violations(s)
    assert scan_text(s)

def test_empty_user_userinfo():
    for s in ["redis://:secretpass@host:6379/0", "rediss://:secretpass@h"]:
        assert "secretpass" not in redact_text(s), s
        assert leak_violations(s), s
        assert scan_text(s), s

def test_bearer_and_apikey_scheme():
    for s in ["Bearer:secretvalue123456", "Authorization: ApiKey abcdef123456"]:
        assert "secretvalue" not in redact_text(s) and "abcdef123456" not in redact_text(s), s
        assert leak_violations(s), s
        assert scan_text(s), s

def test_benign_not_flagged():
    for s in ["SG. hello world", "Bearer of good news today", "redis://host:6379/0"]:
        assert not scan_text(s), s
