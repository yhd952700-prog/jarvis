"""code-check guards: presented verification-code judgement.

Invite a-e (one-time code shadow fold), totp (moment/label/
backup count+canonical), pairing a-d (liveness/attempts) are
not redone. This batch covers residual shapes probe-proven
2026-12-28: shadow-digit / grouped presented codes never
matching on the TOTP, pairing and backup faces; a dead
duplicate pairing-hash row shadowing a live one; duplicate
backup hashes letting one code be spent twice; a future
``last_used_step`` reading as replay forever.
"""
import time

import pytest

from src.common.totp_value import (
    backup_code_canonical_or_none,
    digit_code_or_none,
)


def test_digit_code_shadow_and_grouping():
    assert digit_code_or_none("123456", min_len=6, max_len=6) == "123456"
    # Fullwidth / Arabic-Indic / Devanagari digits are the
    # same code the authenticator showed, not a second one.
    assert digit_code_or_none("１２３４５６", min_len=6, max_len=6) == "123456"
    assert digit_code_or_none("١٢٣٤٥٦", min_len=6, max_len=6) == "123456"
    assert digit_code_or_none("१२३४५६", min_len=6, max_len=6) == "123456"
    # Grouping separators people copy: space, hyphen, tab, NBSP.
    for grouped in ("123 456", "123-456", "123\t456", "123\u00a0456"):
        assert digit_code_or_none(
            grouped, min_len=6, max_len=6) == "123456", grouped
    for bad in ("12345", "1234567", "12345a", "!!123456!!",
                "123_456", "", "      ", None, 123456, ["123456"],
                "123456\u202e", "-123456", "123456-", "12--3456"):
        assert digit_code_or_none(bad, min_len=6, max_len=6) is None, bad


def test_pair_claim_folds_shadow_code():
    from src.gateway.cross_device import PairClaim

    assert PairClaim(code="１２３４５６７８").code == "12345678"
    assert PairClaim(code="1234 5678").code == "12345678"
    with pytest.raises(Exception):
        PairClaim(code="1234abcd")


def test_backup_code_shadow_and_grouping():
    assert backup_code_canonical_or_none(
        "ＡＢＣＤ-ＥＦＧＨ-ＩＪＫＬ-ＭＮＯＰ") == "ABCDEFGHIJKLMNOP"
    assert backup_code_canonical_or_none(
        "ABCD\tEFGH\tIJKL\tMNOP") == "ABCDEFGHIJKLMNOP"
    assert backup_code_canonical_or_none(
        "ABCD\u00a0EFGH\u00a0IJKL\u00a0MNOP") == "ABCDEFGHIJKLMNOP"
    # Cyrillic homoglyph А is the issued A.
    assert backup_code_canonical_or_none(
        "\u0410BCD-EFGH-IJKL-MNOP") == "ABCDEFGHIJKLMNOP"
    # Casefold expansion (ß -> SS) must not mint a spelling
    # that was never issued.
    assert backup_code_canonical_or_none(
        "ABCD-EFGH-IJKL-MNOß") is None
    assert backup_code_canonical_or_none(
        "ABCD-EFGH-IJKL-MNOﬀ") is None


def _pairing_harness(monkeypatch, rows):
    from src.gateway import cross_device, device_registry

    data = {"pairing_codes": rows, "devices": []}
    monkeypatch.setattr(
        device_registry, "mutate", lambda fn: (fn(data), data)[1])
    monkeypatch.setattr(
        cross_device, "_require_local_or_relay", lambda request: None)
    monkeypatch.setattr(
        cross_device, "relay_authorized", lambda request: False)
    monkeypatch.setattr(
        cross_device, "_audit_device_event", lambda *a, **k: True)
    monkeypatch.setattr(
        cross_device.device_connection, "note_device_connected",
        lambda *a, **k: None)
    return cross_device, device_registry, data


def test_pairing_dead_duplicate_does_not_shadow_live(monkeypatch):
    from src.gateway import device_registry

    now = time.time()
    code_hash = device_registry.hash_value("12345678")
    rows = [
        {"code_hash": code_hash, "principal": "alice",
         "created_at": now - 600, "expires_at": now - 300,
         "attempts": 0, "used_at": None},
        {"code_hash": code_hash, "principal": "alice",
         "created_at": now, "expires_at": now + 300,
         "attempts": 0, "used_at": None},
    ]
    cross_device, _, _ = _pairing_harness(monkeypatch, rows)
    outcome = cross_device.claim_pairing_code(
        cross_device.PairClaim(code="１２３４５６７８"), request=None)
    assert outcome["principal"] == "alice"


def test_backup_duplicate_hash_spent_once(monkeypatch):
    from src.gateway import totp

    code = "ABCD-EFGH-IJKL-MNOP"
    digest = totp._hash_backup_code(code)
    record = totp._empty_record()
    record.update({"enabled": True, "secret_enc": "enc",
                   "backup_hashes": [digest, digest],
                   "backup_total": 2})
    saved = {}
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    monkeypatch.setattr(
        totp, "_put_record",
        lambda p, r: saved.update(r))
    monkeypatch.setattr(
        totp, "_decrypt_secret", lambda p, s: "JBSWY3DPEHPK3PXP")
    assert totp.backup_codes_remaining("alice") == 1
    kind, remaining = totp.verify_login_second_factor("alice", code)
    assert kind == "backup_code"
    assert remaining == 0
    assert saved["backup_hashes"] == []


def test_mfa_duplicate_backup_spent_once():
    from src.security.authentication import MfaManager, MfaMethod

    mgr = MfaManager()
    mgr._enabled_users.add("u1")
    mgr._user_secrets["u1"] = {MfaMethod.TOTP: "JBSWY3DPEHPK3PXP"}
    mgr._backup_codes["u1"] = ["ABCD1234EFGH5678", "ABCD1234EFGH5678"]

    class _Provider:
        def verify_code(self, secret, code):
            return False

        def verify_code_step(self, secret, code):
            return None

    mgr._providers[MfaMethod.TOTP] = _Provider()
    assert mgr.verify("u1", "ＡＢＣＤ1234EFGH5678") is True
    assert mgr.verify("u1", "ABCD1234EFGH5678") is False


def test_future_last_used_step_is_malformed(monkeypatch):
    from src.gateway import totp

    record = totp._empty_record()
    record.update({"enabled": True, "secret_enc": "enc",
                   "backup_hashes": [], "last_used_step": 10 ** 12})
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    monkeypatch.setattr(
        totp, "_decrypt_secret", lambda p, s: "JBSWY3DPEHPK3PXP")
    with pytest.raises(totp.TotpStoreError):
        totp.verify_login_second_factor("alice", "123456")
    record["last_used_step"] = -5
    with pytest.raises(totp.TotpStoreError):
        totp.verify_login_second_factor("alice", "123456")
