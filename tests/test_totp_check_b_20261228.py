"""totp-check-b guards: TOTP residual new shapes.

First batch (moment/label/backup count+canonical, record
enabled, MFA user/method) and code-check (shadow/grouped
presented codes, duplicate backup rows, future last_used_step)
are not redone. This batch covers residual shapes probe-proven
2026-12-28: giant/evil moment crashing or fabricating the
verification time, shadow user ids beside the canonical one,
secret-shaped otpauth labels, evil/huge secret facts, the
gateway key file read through symlink/FIFO at loose
permissions, shadow rate-limit buckets, duplicate minted
backup codes, garbage MFA method spending a backup code, and
tampered MFA internals crashing or pinning verification.
"""
import os
import signal
import stat
import time

import pytest

from src.common.totp_value import (
    backup_count_or_none,
    label_or_none,
    moment_or_none,
    user_id_or_none,
)


class _EvilInt(int):
    def __float__(self):
        return 1234567890.0


class _EvilFloat(float):
    def __float__(self):
        return 1234567890.0


def test_moment_and_count_exact_bounded():
    assert moment_or_none(1700000000) == 1700000000.0
    assert moment_or_none(1700000000.5) == 1700000000.5
    # Giant ints crashed float() instead of refusing; evil
    # subclasses fabricated a moment different from their value.
    for bad in (10 ** 400, -10 ** 400, _EvilInt(5), _EvilFloat(5),
                True, float("nan"), float("inf"), "1700000000"):
        assert moment_or_none(bad) is None, bad
    assert backup_count_or_none(8) == 8
    assert backup_count_or_none(_EvilInt(8)) is None


def test_user_and_label_shadow_secret():
    # Shadow/human: spellings are the same MFA user, not a
    # second account beside the canonical one.
    assert user_id_or_none("alice") == "alice"
    assert user_id_or_none("ａｌｉｃｅ") == "alice"
    assert user_id_or_none("human:alice") == "alice"
    assert user_id_or_none(" alice ") == "alice"
    for bad in ("role:admin", "sk-" + "a" * 30, "", None, 123,
                ["alice"]):
        assert user_id_or_none(bad) is None, bad
    assert label_or_none("alice") == "alice"
    assert label_or_none(" Jarvis AI OS ") == "Jarvis AI OS"
    assert label_or_none("alice@example.com") == "alice@example.com"
    # A secret-shaped label rode into the otpauth URI/QR.
    for bad in ("sk-" + "a" * 30, "ghp_" + "a" * 36, "", None,
                ["alice"]):
        assert label_or_none(bad) is None, bad


def test_secret_and_int_facts_exact_bounded():
    from src.common.totp_core import _int_facts, _secret_facts

    class EvilStr(str):
        def strip(self, *args):
            return "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"

        def upper(self):
            return "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"

    facts, _ = _secret_facts(EvilStr("!!!"))
    assert facts["secret_is_str"] is False
    facts, _ = _secret_facts("A" * 100000)
    assert facts["secret_is_str"] is False
    facts, body = _secret_facts("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP")
    assert facts["secret_is_str"] is True and facts["decode_ok"]
    assert body == "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"

    class EvilCmpInt(int):
        def __lt__(self, other):
            return True

        def __gt__(self, other):
            return False

    assert _int_facts("digits", 6) == {
        "digits_is_int": True, "digits_value": 6}
    assert _int_facts("digits", EvilCmpInt(6))["digits_is_int"] is False
    assert _int_facts("digits", 10 ** 400)["digits_value"] == 10 ** 9


def test_gateway_key_attempts_mint_decrypt(tmp_path, monkeypatch):
    from src.gateway import totp as gt

    key_file = tmp_path / "totp.key"
    monkeypatch.setenv(gt.TOTP_KEY_ENV, str(key_file))
    monkeypatch.setenv(gt.TOTP_STORE_ENV, str(tmp_path / "totp.json"))

    # Loose permissions are tightened on read, like the
    # subscription store; the key is not world-readable after.
    key_file.write_bytes(b"K" * 32)
    os.chmod(key_file, 0o644)
    assert gt._load_or_create_key() == b"K" * 32
    assert stat.S_IMODE(os.stat(key_file).st_mode) == 0o600

    # Symlink / FIFO key files are a broken deployment, never
    # read through (FIFO hung the login path).
    target = tmp_path / "target.key"
    target.write_bytes(b"T" * 32)
    key_file.unlink()
    key_file.symlink_to(target)
    with pytest.raises(gt.TotpStoreError):
        gt._load_or_create_key()
    key_file.unlink()
    os.mkfifo(key_file)

    def _alarm(signum, frame):
        raise TimeoutError("key read hung")

    old = signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(5)
    try:
        with pytest.raises(gt.TotpStoreError):
            gt._load_or_create_key()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)

    # Shadow spellings share the canonical rate-limit bucket:
    # the record lookup folds them, the bucket must too.
    gt.reset_rate_limit()
    try:
        for _ in range(gt.ATTEMPT_LIMIT):
            gt._reserve_attempt("alice")
        with pytest.raises(Exception):
            gt._reserve_attempt("ａｌｉｃｅ")
        with pytest.raises(Exception):
            gt._reserve_attempt("human:alice")
    finally:
        gt.reset_rate_limit()

    # Minted backup codes are unique within the batch: a
    # duplicate pair burns together and short-changes the user.
    seq = iter("ABCDEFGHJKLMNPQR" * 2 + "STUVWXYZ23456789")
    monkeypatch.setattr(
        gt.secrets, "choice", lambda alphabet: next(seq))
    codes = gt.generate_backup_codes(2)
    assert len(set(codes)) == 2

    # Stored secret material: non-text / oversize refuses
    # instead of str()-repr riding into the decoder.
    assert gt._decrypt_secret("alice", ["x"]) is None
    assert gt._decrypt_secret("alice", {"a": 1}) is None
    assert gt._decrypt_secret("alice", "A" * 100000) is None


def _mgr_with_backup():
    from src.security.authentication import MfaManager, MfaMethod

    mgr = MfaManager()
    mgr._enabled_users.add("alice")
    mgr._user_secrets["alice"] = {
        MfaMethod.TOTP: "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"}
    mgr._backup_codes["alice"] = ["ABCD-EFGH-IJKL-MNOP"]
    return mgr


def test_mfa_method_judged_before_backup_spend():
    from src.security.authentication import MfaMethod

    class EvilEq:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    mgr = _mgr_with_backup()
    # Garbage/evil method must not spend the backup code.
    assert mgr.verify(
        "alice", "ABCD-EFGH-IJKL-MNOP", method="garbage") is False
    assert mgr.verify(
        "alice", "ABCD-EFGH-IJKL-MNOP", method=EvilEq()) is False
    assert mgr._backup_codes["alice"] == ["ABCD-EFGH-IJKL-MNOP"]
    # Shadow spelling is the same method; backup_code method
    # spends backup codes but never verifies a TOTP code.
    assert mgr.verify(
        "alice", "ABCD-EFGH-IJKL-MNOP", method="ｔｏｔｐ") is True

    mgr = _mgr_with_backup()

    class StepProvider:
        def verify_code(self, secret, code):
            return True

        def verify_code_step(self, secret, code):
            return 100

    mgr._providers[MfaMethod.TOTP] = StepProvider()
    assert mgr.verify(
        "alice", "000000", method=MfaMethod.BACKUP_CODE) is False
    assert mgr.verify("alice", "000000", method="backup_code") is False
    assert mgr.verify("alice", "000000") is True
    # Replay of the spent step refuses.
    assert mgr.verify("alice", "000000") is False


def test_mfa_tampered_internals_do_not_crash_or_pin():
    from src.security.authentication import MfaMethod

    mgr = _mgr_with_backup()
    mgr._failures["alice"] = ["x", None, float("nan")]
    assert mgr.verify("alice", "ABCD-EFGH-IJKL-MNOP") is True

    mgr = _mgr_with_backup()
    # Future failure stamps pinned the account forever.
    mgr._failures["alice"] = [time.time() + 10 ** 9] * 5
    assert mgr.verify("alice", "ABCD-EFGH-IJKL-MNOP") is True

    mgr = _mgr_with_backup()
    mgr._backup_codes["alice"] = 12345
    assert mgr.get_backup_codes("alice") == []
    assert mgr.verify("alice", "ABCD-EFGH-IJKL-MNOP") is False

    mgr = _mgr_with_backup()

    class NoStepProvider:
        def verify_code(self, secret, code):
            return True

    # No step surface means no replay bookkeeping: refuse
    # instead of accepting the same code forever.
    mgr._providers[MfaMethod.TOTP] = NoStepProvider()
    mgr._backup_codes["alice"] = []
    assert mgr.verify("alice", "000000") is False
    assert mgr.verify("alice", "000000") is False
