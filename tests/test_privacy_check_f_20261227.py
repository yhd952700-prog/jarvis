"""privacy-check-f 20261227: shadow identity / split secret / bounds."""
import time

import pytest

from src.common import privacy_value as pv
from src.common.screen_privacy import (
    PrivacyReport, mask_sensitive_lines, mask_sensitive_text,
)
from src.security.data_protection20 import (
    audit_chain_append, audit_chain_verify, key_rotation_plan,
)

FAKE = "sk-" + "A" * 40


def test_identity_shadow_spellings_one_identity():
    assert pv.judged_space_id("cafe\u0301") == pv.judged_space_id("caf\u00e9")
    assert pv.judged_space_id("a\u00a0b") == pv.judged_space_id("a b")
    assert pv.judged_space_id("a\u3000b") == pv.judged_space_id("a b")
    assert pv.judged_key_id("a  b") == pv.judged_key_id("a b")
    # Noncharacters / pure combining marks are not an identity.
    assert pv.judged_space_id("a\ufdd0b") is None
    assert pv.judged_space_id("a\ufffeb") is None
    assert pv.judged_space_id("\u0301\u0301") is None
    # Legitimate accented name kept (canonical form).
    assert pv.judged_space_id("caf\u00e9") == "caf\u00e9"
    # Space-split secret must not ride as an identity.
    assert pv.judged_space_id("sk- " + "A" * 40) is None
    assert pv.judged_key_id("sk - " + "A" * 40) is None


def test_record_split_secret_nonchar_and_dup_canonical_keys():
    assert pv.judged_record(
        {"space_id": "s", "note": "sk- " + "A" * 40}) is None
    assert pv.judged_record(
        {"space_id": "s", "note": "a\ufdd0b"}) is None
    assert pv.judged_record(
        {"space_id": "s", "caf\u00e9": 1, "cafe\u0301": 2}) is None
    assert pv.judged_record(
        {"space_id": "s", "a b": 1, "a\u00a0b": 2}) is None
    # Emoji variation selector in prose is legitimate.
    assert pv.judged_record(
        {"space_id": "s", "note": "love \u2764\ufe0f"}) is not None


def test_plaintext_field_homoglyph_fullwidth_and_aliases():
    for field in ("ｐａｓｓｗｏｒｄ", "p\u0430ssword", "密码", "口令",
                  "passphrase", "passcode", "pin", "otp", "cookie",
                  "session", "jwt", "key", "seed", "passwort",
                  "mot_de_passe", "contraseña", "senha", "wachtwoord",
                  "hasło", "parola", "şifre", "jelszó", "heslo"):
        assert pv.has_plaintext_key_field({field: "x"}), field
    assert pv.has_plaintext_key_field({"key_id": "k1"}) is False
    assert pv.has_plaintext_key_field({"created_at": 0}) is False


def test_rotation_shadow_and_identical_none_rows_dedupe():
    plan = key_rotation_plan([
        {"space_id": "s", "key_id": "caf\u00e9", "created_at": 0,
         "ttl_days": 1},
        {"space_id": "s", "key_id": "cafe\u0301", "created_at": 0,
         "ttl_days": 1},
        {"space_id": "s", "created_at": 0, "ttl_days": 1},
        {"space_id": "s", "created_at": 0, "ttl_days": 1},
    ], space_id="s", now=200000)
    assert len(plan["due"]) == 2


def test_bounds_hmac_report_and_spent_total():
    assert pv.judged_hmac_key(b"k" * 100000) is None
    assert pv.judged_hmac_key(b"k" * 32) == b"k" * 32
    with pytest.raises(ValueError):
        PrivacyReport(phone=10 ** 30)
    assert pv.judged_spent_map({"a": 0.5}, float("nan")) is None
    assert pv.judged_spent_map({"a": 0.5}, -1.0) is None
    assert pv.judged_spent_map({"a": 0.5}, 1.0) == {"a": 0.5}


def test_screen_large_text_bounded_not_quadratic():
    start = time.time()
    masked, _ = mask_sensitive_text("1" * 1_000_000)
    assert time.time() - start < 10
    assert masked == ""  # over cap reads blank, never unmasked
    lines = ["x" * 100000] * 10 + ["密码: hunter22"]
    out, report = mask_sensitive_lines(lines)
    assert "hunter22" not in out[-1]
    assert report.password_field >= 1


def test_chain_total_size_bounded():
    big = [{"space_id": "s", "pad": "x" * 100000,
            "prev_hash": "0" * 64, "hash": "0" * 64}] * 200
    start = time.time()
    with pytest.raises(ValueError):
        audit_chain_append(big, {"space_id": "s", "v": 1})
    assert time.time() - start < 10
    huge = [{"space_id": "s", "pad": "x" * 1000000,
             "prev_hash": "0" * 64, "hash": "0" * 64}] * 100
    assert audit_chain_verify(huge)["ok"] is False
    # Normal chain still works.
    chain = audit_chain_append([], {"space_id": "s", "v": 1})
    chain = audit_chain_append(chain, {"space_id": "s", "v": 2})
    assert audit_chain_verify(chain)["ok"] is True
