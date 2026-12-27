"""totp-check guards: dynamic-code residual judgement.

Prior totp_core shell gates (secret/digits/period/counter/code
shape, TS sole authority) are not redone. This batch covers the
residual surfaces probe-proven 2026-12-26: garbage ``now``
raising instead of refusing, container/empty labels riding into
otpauth URIs, backup-code count/canonical garbage, malformed
record ``enabled`` false-strings read as enabled, and
MfaManager replay / unlimited guessing / unhashable user ids.
"""
import math

import pytest

from src.common.totp_core import provisioning_uri, verify_code_at
from src.common.totp_value import (
    backup_code_canonical_or_none,
    backup_count_or_none,
    label_or_none,
    moment_or_none,
    user_id_or_none,
)
from src.gateway import totp
from src.security.authentication import MfaManager, MfaMethod

SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def test_moment_judgement():
    assert moment_or_none(1700000000) == 1700000000.0
    assert moment_or_none(1700000000.5) == 1700000000.5
    for bad in ("banana", "1700000000", math.nan, math.inf,
                -math.inf, True, False, None, {"x": 1}, [1], -1):
        assert moment_or_none(bad) is None, bad
    for bad in ("banana", math.nan, math.inf, True, {"x": 1}):
        assert verify_code_at(SECRET, "123456", now=bad) is None, bad


def test_label_judgement_and_uri():
    assert label_or_none("alice") == "alice"
    assert label_or_none(" Jarvis AI OS ") == "Jarvis AI OS"
    for bad in (None, "", "   ", {"x": "y"}, ["alice"], 123,
                "a\x00b", "a\u202eb", "x" * 129):
        assert label_or_none(bad) is None, bad
    for principal, issuer in ((None, "Jarvis"), ("", "Jarvis"),
                              ("alice", {"x": "y"}),
                              ("alice", ""), (["alice"], "Jarvis")):
        with pytest.raises(ValueError):
            provisioning_uri(SECRET, principal, issuer=issuer)
    assert provisioning_uri(SECRET, "alice").startswith(
        "otpauth://totp/Jarvis:alice?")


def test_backup_count_and_canonical():
    assert backup_count_or_none(8) == 8
    for bad in ("8", -3, 0, True, 100000, None, [8]):
        assert backup_count_or_none(bad) is None, bad
        with pytest.raises(ValueError):
            totp.generate_backup_codes(bad)
    assert len(totp.generate_backup_codes(8)) == 8
    assert backup_code_canonical_or_none(
        "abcd-efgh ijkl-mnop") == "ABCDEFGHIJKLMNOP"
    for bad in ("!!abcd-efgh-ijkl-mnop!!", "abcd", None, 123,
                ["ABCD-EFGH-IJKL-MNOP"], "ABCD_EFGH_IJKL_MNOP",
                "ABCD-EFGH-IJKL-MNO\u202eP"):
        assert backup_code_canonical_or_none(bad) is None, bad
    hashes = [totp._hash_backup_code("ABCD-EFGH-IJKL-MNOP")]
    assert totp._backup_code_index(
        hashes, "!!ABCD-EFGH-IJKL-MNOP!!") is None
    assert totp._backup_code_index(
        [123, None] + hashes, "ABCD-EFGH-IJKL-MNOP") == 2


def test_record_enabled_false_string_not_enabled(monkeypatch):
    for enabled in ("false", "true", 1, 0, None, ["yes"]):
        record = totp._empty_record()
        record.update({"enabled": enabled, "secret_enc": "enc",
                       "backup_hashes": [123, None]})
        monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
        with pytest.raises(totp.TotpStoreError):
            totp.is_totp_enabled("jarvis")
        assert totp.backup_codes_remaining("jarvis") == 0
        with pytest.raises(totp.TotpStoreError):
            totp.disable_totp_after_recovery("jarvis")
    record = totp._empty_record()
    record.update({"enabled": True, "backup_hashes": 123})
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    monkeypatch.setattr(totp, "_delete_record", lambda p: None)
    monkeypatch.setattr(totp, "_audit_totp", lambda **k: True)
    assert totp.disable_totp_after_recovery("jarvis")["disabled"] is True


def test_user_id_judgement():
    assert user_id_or_none("user1") == "user1"
    for bad in (None, "", "  ", ["x"], {"x": 1}, 123, "a\x00b"):
        assert user_id_or_none(bad) is None, bad


def _manager_with_stub():
    mgr = MfaManager()
    mgr._enabled_users.add("u1")
    mgr._user_secrets["u1"] = {MfaMethod.TOTP: SECRET}
    mgr._backup_codes["u1"] = ["ABCD1234EFGH5678"]

    class _Provider:
        def verify_code(self, secret, code):
            return code == "123456"

        def verify_code_step(self, secret, code):
            return 4242 if code == "123456" else None

    mgr._providers[MfaMethod.TOTP] = _Provider()
    return mgr


def test_mfa_manager_replay_and_rate_limit():
    mgr = _manager_with_stub()
    assert mgr.verify("u1", "123456") is True
    assert mgr.verify("u1", "123456") is False  # replay same step
    mgr2 = _manager_with_stub()
    for _ in range(5):
        assert mgr2.verify("u1", "000000") is False
    assert mgr2.verify("u1", "123456") is False  # rate limited


def test_mfa_manager_backup_canonical_and_shapes():
    mgr = _manager_with_stub()
    assert mgr.verify("u1", "!!ABCD1234EFGH5678!!") is False
    assert mgr.verify("u1", "abcd-1234 efgh-5678") is True
    assert mgr.verify("u1", "ABCD1234EFGH5678") is False  # consumed
    for bad_user in (["x"], {"x": 1}, None, "", 123):
        assert mgr.verify(bad_user, "123456") is False
        assert mgr.is_enabled(bad_user) is False
        assert mgr.disable_mfa(bad_user) is False
        assert mgr.get_backup_codes(bad_user) == []
        with pytest.raises(ValueError):
            mgr.enable_mfa(bad_user)
        with pytest.raises(ValueError):
            mgr.regenerate_backup_codes(bad_user)
    assert mgr.verify("u1", "123456", method="banana") is False
    with pytest.raises(ValueError):
        mgr.enable_mfa("u2", method="banana")
