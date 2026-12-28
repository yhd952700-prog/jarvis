"""mfa-check guards: MFA residual new shapes.

totp first batch, code-check and totp-check-b surfaces are not
redone. This batch covers residual shapes probe-proven
2026-12-28: tampered MfaManager containers crashing verify /
disable / get_backup_codes, substring and evil-eq membership
fabricating an enabled user, a giant provider step pinning
replay bookkeeping forever, duplicate minted backup codes in
the in-memory manager, get_backup_codes echoing tampered
secret/huge rows, garbage default_method accepted and unused,
and shadow sms/recovery-code keys bypassing the MFA posture
rejection (duplicate/zero recovery hashes reading ready).
"""
import time

import pytest


def _mgr():
    from src.security.authentication import MfaManager, MfaMethod

    mgr = MfaManager()
    mgr._enabled_users.add("alice")
    mgr._user_secrets["alice"] = {
        MfaMethod.TOTP: "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"}
    mgr._backup_codes["alice"] = ["ABCD-EFGH-IJKL-MNOP"]

    class _NoMatch:
        _period = 30

        def verify_code_step(self, secret, code):
            return None

    mgr._providers[MfaMethod.TOTP] = _NoMatch()
    return mgr


def test_tampered_containers_no_crash_no_fabricated_enabled():
    from src.security.authentication import MfaMethod

    mgr = _mgr()
    mgr._enabled_users = "alicebob"  # substring membership
    assert mgr.is_enabled("ali") is False
    assert mgr.verify("ali", "ABCD-EFGH-IJKL-MNOP") is False

    class EvilEq:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("mallory")

    mgr = _mgr()
    mgr._enabled_users = {EvilEq()}
    assert mgr.is_enabled("mallory") is False

    for attr in ("_user_secrets", "_backup_codes", "_failures",
                 "_last_used_step", "_enabled_users"):
        mgr = _mgr()
        setattr(mgr, attr, "garbage")
        # No surface crashes on a tampered container.
        assert mgr.verify("alice", "000000") is False, attr
        assert mgr.is_enabled("alice") is (
            attr != "_enabled_users"), attr
        assert mgr.get_backup_codes("alice") == [] or attr in (
            "_user_secrets", "_failures", "_last_used_step"), attr
        assert mgr.disable_mfa("alice") in (True, False), attr

    # Enable still works after tampering (fresh exact state).
    mgr = _mgr()
    mgr._user_secrets = "garbage"
    mgr._enabled_users = "garbage"
    mgr._backup_codes = "garbage"
    mgr._failures = "garbage"
    mgr._last_used_step = "garbage"

    class Provider:
        def generate_secret(self):
            return "JBSWY3DPEHPK3PXP"

        def get_provisioning_uri(self, secret, user, issuer):
            return "otpauth://totp/alice"

    mgr._providers = {MfaMethod.TOTP: Provider()}
    secret, uri = mgr.enable_mfa("alice")
    assert secret and uri.startswith("otpauth://")
    assert mgr.is_enabled("alice") is True
    assert len(mgr.get_backup_codes("alice")) == 10


def test_giant_step_and_tampered_last_used_refuse():
    from src.common.totp_value import step_or_none
    from src.security.authentication import MfaMethod

    now = time.time()
    assert step_or_none(int(now // 30), now, 30) == int(now // 30)
    assert step_or_none(10 ** 18, now, 30) is None
    assert step_or_none(int(now // 30) + 100, now, 30) is None
    assert step_or_none(True, now, 30) is None
    assert step_or_none(-1, now, 30) is None

    mgr = _mgr()
    mgr._backup_codes["alice"] = []

    class GiantStep:
        _period = 30

        def verify_code_step(self, secret, code):
            return 10 ** 18

    mgr._providers[MfaMethod.TOTP] = GiantStep()
    assert mgr.verify("alice", "000000") is False
    assert mgr._last_used_step.get("alice") is None

    # A tampered giant last_used must not pin replay forever
    # nor silently reset to -1 (reopening the spent step):
    # verification refuses until re-enrolled.
    mgr = _mgr()
    mgr._backup_codes["alice"] = []

    class StepProvider:
        _period = 30

        def verify_code_step(self, secret, code):
            return int(time.time() // 30)

    mgr._providers[MfaMethod.TOTP] = StepProvider()
    mgr._last_used_step["alice"] = 10 ** 18
    assert mgr.verify("alice", "000000") is False


def test_mint_unique_and_backup_echo_judged(monkeypatch):
    import src.security.authentication as auth

    monkeypatch.setattr(auth.secrets, "token_hex",
                        lambda n: "ab" * 8)
    # A degenerate RNG must not mint ten copies of one code;
    # bounded retries then an honest failure, never duplicates.
    with pytest.raises(ValueError):
        auth.MfaManager._mint_backup_codes()

    mgr = _mgr()
    mgr._backup_codes["alice"] = [
        "sk-live-secret", "x" * 100000, "ABCD1234ABCD1234",
        "abcd1234abcd1234", 12345, None]
    codes = mgr.get_backup_codes("alice")
    assert codes == ["ABCD1234ABCD1234"]


def test_default_method_judged_and_used():
    from src.security.authentication import MfaManager, MfaMethod

    with pytest.raises(ValueError):
        MfaManager(default_method="garbage")
    with pytest.raises(ValueError):
        MfaManager(default_method=12345)
    # Shadow spelling is the same method; enable without an
    # explicit method uses the judged default (backup_code
    # has no provider, so it refuses instead of silently
    # enrolling TOTP).
    mgr = MfaManager(default_method="ｂａｃｋｕｐ_code")
    assert mgr._default_method is MfaMethod.BACKUP_CODE
    with pytest.raises(ValueError):
        mgr.enable_mfa("alice")


def test_posture_shadow_keys_and_hash_shapes():
    from src.security.identity20 import assess_mfa_posture

    good = {"totp_enabled": True, "rate_limited": True,
            "recovery_code_hashes": ["a" * 64, "b" * 64]}
    assert assess_mfa_posture(dict(good))["ready"] is True
    # Shadow/camel sms and plaintext recovery keys bypassed
    # the rejection: only the exact spelling was checked.
    for extra in ({"ｓｍｓ_enabled": True}, {"smsEnabled": True},
                  {"ｒｅｃｏｖｅｒｙ_codes": ["PLAIN"]},
                  {"recoveryCodes": ["PLAIN"]}):
        result = assess_mfa_posture({**good, **extra})
        assert result["ready"] is False, extra
    # Duplicate hashes are one recovery code, not many; the
    # all-zero placeholder is not a recovery hash.
    for hashes in (["a" * 64] * 10, ["a" * 64, "A" * 64],
                   ["0" * 64]):
        result = assess_mfa_posture(
            {**good, "recovery_code_hashes": hashes})
        assert result["ready"] is False, hashes
