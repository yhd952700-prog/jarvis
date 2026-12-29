"""code-check-b guards: presented/stored code spelling judgement.

Code-check first batch (shadow/grouped presented, dead
duplicate pairing row, duplicate backup spent once, future
last_used_step), invite a-f, totp a-b, pairing a-d, mfa are
not redone. This batch covers residual shapes probe-proven
2026-12-28: CI40/42 ascii_only reverted the code-check shadow
fold on the TOTP/pairing verify faces (code-check guard red
on integration, contradictory older assertions); encoded
(entity/percent/QP) presented digit/backup codes never
matched while the invite face decoded them; stored pairing/
device/backup/one-time hash spellings (upper/fullwidth/
encoded/padded) never matched the live code; MFA backup
garbage prefix hid the true row past the 10000 slice.
"""
import hashlib

from src.common.totp_value import (
    backup_code_canonical_or_none,
    digit_code_or_none,
)

SECRET = "JBSWY3DPEHPK3PXP"


def test_shadow_code_folds_on_verify_faces(monkeypatch):
    from src.common import totp_core
    from src.gateway.cross_device import PairClaim

    # Fullwidth TOTP is the code the authenticator showed;
    # pyotp still computes the OTP (stubbed here: no pyotp
    # locally), presented-code judgement is totp_value
    # (supersedes pyotp-equivalence shadow reject and
    # pairing-check-b shadow reject).
    monkeypatch.setattr(
        totp_core, "code_at_counter",
        lambda secret, counter, digits=6, period=30:
        "996554" if counter == 1 else "000000")
    assert totp_core.verify_code_at(
        SECRET, "９９６５５４", now=59) == 1
    assert totp_core.verify_code_at(SECRET, "996554", now=59) == 1
    assert PairClaim(code="１２３４５６７８").code == "12345678"
    assert PairClaim(code="١٢٣٤٥٦٧٨").code == "12345678"


def test_encoded_presented_codes_match():
    for variant in ("123&#52;56", "123%3456", "123=3456",
                    "123&#32;456", "123%20456"):
        assert digit_code_or_none(
            variant, min_len=6, max_len=6) == "123456", variant
    for variant in ("ABCD-EFGH-IJKL-MNO&#80;",
                    "ABCD-EFGH-IJKL-MNO%50",
                    "ABCD-EFGH-IJKL-MNO=50",
                    "ABCD&#45;EFGH-IJKL-MNOP"):
        assert backup_code_canonical_or_none(
            variant) == "ABCDEFGHIJKLMNOP", variant
    # Garbage still refuses, never stripped into a match.
    assert digit_code_or_none(
        "12345a", min_len=6, max_len=6) is None
    assert backup_code_canonical_or_none(
        "!!ABCD-EFGH-IJKL-MNOP!!") is None


def test_stored_device_hash_spellings_canonical():
    from src.common.device_value import secret_hash_or_none

    digest = hashlib.sha256(b"12345678").hexdigest()
    fullwidth = "".join(
        chr(0xFF41 + ord(c) - 97) if c.isalpha()
        else chr(0xFF10 + int(c)) for c in digest)
    variants = (
        digest, digest.upper(), fullwidth, " " + digest + " ",
        digest[:10] + "&#" + str(ord(digest[10])) + ";"
        + digest[11:],
        digest[:10] + "%" + format(ord(digest[10]), "02x")
        + digest[11:],
        digest[:10] + "=" + format(ord(digest[10]), "02X")
        + digest[11:],
    )
    for variant in variants:
        assert secret_hash_or_none(variant) == digest, variant
    assert secret_hash_or_none("sk-" + "x" * 24) is None


def test_stored_code_hash_encoded_colon_and_backup_rows(monkeypatch):
    from src.gateway import totp
    from src.kernels.identity._accounts import code_matches, hash_code

    code = "AC-ABCD-EFGH-IJKL-MNOP-QRST-UVWX"
    digest = hash_code(code)
    for spelling in (digest.replace(":", "&#58;"),
                     digest.replace(":", "%3a"),
                     digest.replace(":", "=3a")):
        assert code_matches(code, spelling) is True, spelling

    backup = "ABCD-EFGH-IJKL-MNOP"
    stored = totp._hash_backup_code(backup)
    rows = [stored, stored.upper(), " " + stored + " ",
            stored.replace(":", "&#58;"), "garbage"]
    # Every spelling of the same stored hash is the same
    # code: all burn together, garbage never counts.
    assert totp._backup_code_indices(rows, backup) == [0, 1, 2, 3]
    record = totp._empty_record()
    record.update({"enabled": True, "secret_enc": "enc",
                   "backup_hashes": rows, "backup_total": 5})
    saved = {}
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    monkeypatch.setattr(
        totp, "_put_record", lambda p, r: saved.update(r))
    monkeypatch.setattr(
        totp, "_decrypt_secret", lambda p, s: SECRET)
    assert totp.backup_codes_remaining("alice") == 1
    kind, remaining = totp.verify_login_second_factor(
        "alice", backup)
    assert (kind, remaining) == ("backup_code", 0)
    assert saved["backup_hashes"] == ["garbage"]


def test_mfa_backup_garbage_prefix_does_not_hide_true_row():
    from src.security.authentication import MfaManager, MfaMethod

    mgr = MfaManager()
    mgr._enabled_users.add("u1")
    mgr._user_secrets["u1"] = {MfaMethod.TOTP: SECRET}
    mgr._backup_codes["u1"] = (
        ["garbage"] * 10001 + ["ABCD1234EFGH5678"])

    class _Provider:
        def verify_code(self, secret, code):
            return False

        def verify_code_step(self, secret, code):
            return None

    mgr._providers[MfaMethod.TOTP] = _Provider()
    assert mgr.get_backup_codes("u1") == ["ABCD1234EFGH5678"]
    assert mgr.verify("u1", "ABCD1234EFGH5678") is True
    assert mgr.verify("u1", "ABCD1234EFGH5678") is False
