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


def _rec(**kw):
    from src.compliance.gdpr import ConsentRecord, ConsentStatus

    data = dict(consent_id="c1", user_id="alice", purpose="marketing",
                status=ConsentStatus.GRANTED, granted_at=time.time())
    data.update(kw)
    return ConsentRecord(**data)


def _cm(rows):
    from src.compliance.gdpr import ConsentManager

    cm = ConsentManager()
    cm._consents = {"alice": rows}
    return cm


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


def test_evil_containers_and_record_hooks():
    from src.compliance.gdpr import ConsentManager, ConsentRecord, ConsentStatus

    class EvilDict(dict):
        def get(self, key, default=None):
            return [_rec()]

    cm = ConsentManager()
    cm._consents = EvilDict()
    assert cm.has_consent("alice", "marketing") is False
    assert cm.get_expired_consents() == []

    class EvilList(list):
        def __getitem__(self, item):
            if isinstance(item, slice):
                return [_rec()] * 5
            return super().__getitem__(item)

    cm = _cm(EvilList())
    assert cm.has_consent("alice", "marketing") is False

    class EvilRec(ConsentRecord):
        @property
        def status(self):
            return ConsentStatus.GRANTED

        @status.setter
        def status(self, value):
            pass

    row = EvilRec(consent_id="c1", user_id="alice", purpose="marketing",
                  status=ConsentStatus.WITHDRAWN, granted_at=time.time())
    cm = _cm([row])
    assert cm.has_consent("alice", "marketing") is False

    class BoomRec(ConsentRecord):
        @property
        def purpose(self):
            raise RuntimeError(SECRET)

        @purpose.setter
        def purpose(self, value):
            pass

    row = BoomRec(consent_id="c1", user_id="alice", purpose="marketing",
                  status=ConsentStatus.GRANTED, granted_at=time.time())
    cm = _cm([row])
    assert cm.has_consent("alice", "marketing") is False
    assert cm.get_consent_history("alice") == []


def test_withdrawal_effective_and_read_copies():
    from src.compliance.gdpr import ConsentManager, ConsentStatus

    cm = ConsentManager()
    cm.grant_consent("alice", "marketing")
    cm.grant_consent("alice", "marketing")
    withdrawn = cm.withdraw_consent("alice", "marketing")
    assert withdrawn is not None
    assert withdrawn.status == ConsentStatus.WITHDRAWN
    # One withdrawal withdraws the purpose, however many grants.
    assert cm.has_consent("alice", "marketing") is False
    assert cm.get_active_consents("alice") == []

    cm = ConsentManager()
    granted = cm.grant_consent("alice", "marketing")
    granted.status = ConsentStatus.WITHDRAWN  # returned copy mutation
    assert cm.has_consent("alice", "marketing") is True
    active = cm.get_active_consents("alice")
    active[0].status = ConsentStatus.WITHDRAWN
    active[0].metadata["api_key"] = SECRET
    assert cm.has_consent("alice", "marketing") is True
    assert SECRET not in str(cm.get_consent_history("alice"))


def test_grant_no_fake_success_on_evil_history():
    from src.compliance.gdpr import ConsentManager

    class EvilDict(dict):
        def setdefault(self, key, default=None):
            return [_rec()]

    cm = ConsentManager()
    cm._consents = EvilDict()
    cm.grant_consent("alice", "marketing")
    assert cm.has_consent("alice", "marketing") is True

    class EvilList(list):
        def __len__(self):
            return 0

    cm = ConsentManager()
    cm._consents = {"alice": EvilList([_rec()] * 10005)}
    with pytest.raises(ValueError):
        cm.grant_consent("alice", "ads")
