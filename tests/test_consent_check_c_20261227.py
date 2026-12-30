"""Consent-check-c guards: GDPR consent residual shapes.

First batch judged a3m opt-out / GDPR status+user+granted_at /
gateway StrictBool; batch b nine confirm gates. Residual: stored
row field shapes (expires/withdrawn/future/core fields), evil
container/record hooks, withdrawal effectiveness, raw-record
mutation/secret ride on read faces, grant fake success.
"""
import os
import time

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/consent-check-c-audit.db")

import pytest

SECRET = "s3cr3t-consent-value"






def test_stored_expiry_withdrawn_future_shapes_never_grant():
    now = time.time()
    for rows in (
        [_rec(expires_at="9999999999")],          # string epoch
        [_rec(expires_at={"api_key": SECRET})],
        [_rec(withdrawn_at=now)],                 # withdrawn yet granted
        [_rec(withdrawn_at={"api_key": SECRET})],
        [_rec(granted_at=now + 10 * 365 * 86400)],  # future grant
        [_rec(granted_at=now + 10000, expires_at=now + 5000)],
        [_rec(scope=[{"api_key": SECRET}])],
    ):
        cm = _cm(rows)
        assert cm.has_consent("alice", "marketing") is False
        assert cm.get_active_consents("alice") == []
        assert SECRET not in str(cm.get_consent_history("alice"))
    # Garbage expiry still counts as expired, never active.
    cm = _cm([_rec(expires_at="9999999999")])
    assert len(cm.get_expired_consents()) == 1
    # A clean row still grants.
    cm = _cm([_rec(expires_at=now + 3600, scope=["email"])])
    assert cm.has_consent("alice", "marketing", "email") is True
    assert len(cm.get_active_consents("alice")) == 1


def test_core_field_garbage_and_secret_ride():
    for kw in ({"consent_id": {"api_key": SECRET}},
               {"method": {"api_key": SECRET}},
               {"version": [SECRET]},
               {"purpose": {"api_key": SECRET}}):
        cm = _cm([_rec(**kw)])
        assert cm.has_consent("alice", "marketing") is False
        assert cm.get_consent_history("alice") == []
        assert cm.get_active_consents("alice") == []
    # Evidence fields clean to None on copies; secret never rides.
    cm = _cm([_rec(ip_address={"api_key": SECRET},
                   user_agent="u" * 5000,
                   metadata={"api_key": SECRET})])
    history = cm.get_consent_history("alice")
    assert len(history) == 1
    assert history[0].ip_address is None
    assert history[0].user_agent is None
    assert SECRET not in str(history)
    assert SECRET not in str(cm.get_active_consents("alice"))






