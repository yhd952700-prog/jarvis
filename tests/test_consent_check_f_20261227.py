"""Consent-check-f guards: shadow/invisible/consistency shapes.

Batches a-c judged opt-out, StrictBool confirm gates and the
ConsentManager row shapes.  Residual: NBSP/ideographic-space
shadow identities (a withdrawal for the space spelling left the
NBSP grant alive), noncharacters and pure-mark/punctuation
identities, space/combining-split secrets in identity/evidence/
reason, reserved spellings split by spaces, -0.0 epochs, an older
grant resurrecting after a newer withdrawal, and duplicate
consent ids presented twice.
"""
import os
import time

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/consent-check-f-audit.db")

SECRET = "sk-" + "a" * 36
NB = "\u00a0"
IDEO = "\u3000"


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


def test_shadow_identity_one_consent():
    from src.common.grant_value import (
        consent_map_or_empty, consent_scope_or_none, grant_id_or_none)
    from src.compliance.gdpr import ConsentManager

    assert grant_id_or_none(f"alice{NB}smith") == "alice smith"
    assert grant_id_or_none(f"alice{IDEO}smith") == "alice smith"
    assert grant_id_or_none("alice  smith") == "alice smith"
    assert consent_scope_or_none(
        ["a b", f"a{NB}b", "a  b"]) == ["a b"]
    assert consent_map_or_empty(
        {"alice smith": True, f"alice{NB}smith": True}) == {
            "alice smith": True}
    # A withdrawal under the space spelling kills the NBSP grant.
    cm = ConsentManager()
    cm.grant_consent("alice", f"marketing{NB}emails")
    assert cm.has_consent("alice", "marketing emails") is True
    assert cm.withdraw_consent("alice", "marketing emails") is not None
    assert cm.has_consent("alice", f"marketing{NB}emails") is False
    # Legitimate names still judge.
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("alice@example.com") == "alice@example.com"
    assert grant_id_or_none("1.0") == "1.0"
    assert grant_id_or_none("human : alice") == "alice"


def test_invisible_and_reserved_shadow_refused():
    from src.common.grant_value import grant_id_or_none

    for bad in ("alice\ufdd0", "alice\ufffe", "\U0001fffealice",
                "\u0301\u0302", "!!!", "***",
                f"role{NB}:admin", "role : admin",
                f"principal{NB}:alice", "principal : alice"):
        assert grant_id_or_none(bad) is None, repr(bad)


def test_split_secret_never_rides():
    from src.common.grant_value import (
        consent_evidence_or_none, grant_id_or_none,
        grant_reason_or_none)

    split = "sk- " + "a" * 36
    assert grant_id_or_none(split) is None
    assert grant_id_or_none("sk-\u0301" + "a" * 36) is None
    assert consent_evidence_or_none(split, 128) is None
    assert consent_evidence_or_none("1.2.3.4\ufdd0", 128) is None
    assert grant_reason_or_none(f"ok {split}") is None
    assert grant_reason_or_none("user asked\ufdd0") is None
    # Clean evidence/reason still pass.
    assert consent_evidence_or_none("1.2.3.4", 128) == "1.2.3.4"
    assert grant_reason_or_none("user asked") == "user asked"


def test_epoch_canonical_and_withdrawal_supersedes():
    from src.common.grant_value import consent_epoch_or_none
    from src.compliance.gdpr import ConsentStatus

    assert str(consent_epoch_or_none(-0.0)) == "0.0"
    now = time.time()
    # Older grant must not resurrect after a newer withdrawal.
    cm = _cm([
        _rec(consent_id="c1", granted_at=now - 100),
        _rec(consent_id="c2", status=ConsentStatus.WITHDRAWN,
             granted_at=now - 50, withdrawn_at=now - 40),
    ])
    assert cm.has_consent("alice", "marketing") is False
    assert cm.get_active_consents("alice") == []
    # Re-grant after the withdrawal is active again.
    cm = _cm([
        _rec(consent_id="c1", granted_at=now - 100),
        _rec(consent_id="c2", status=ConsentStatus.WITHDRAWN,
             granted_at=now - 50, withdrawn_at=now - 40),
        _rec(consent_id="c3", granted_at=now - 10),
    ])
    assert cm.has_consent("alice", "marketing") is True
    assert [r.consent_id for r in cm.get_active_consents("alice")] == ["c3"]
    # Scope accumulation across grants still works.
    cm = _cm([
        _rec(consent_id="c1", granted_at=now - 100, scope=["email"]),
        _rec(consent_id="c2", granted_at=now - 50, scope=["sms"]),
    ])
    assert cm.has_consent("alice", "marketing", "email") is True
    assert cm.has_consent("alice", "marketing", "sms") is True
    # Withdrawn-at before granted-at reads clamped, never earlier.
    cm = _cm([_rec(status=ConsentStatus.WITHDRAWN,
                   granted_at=now - 50, withdrawn_at=now - 200)])
    hist = cm.get_consent_history("alice")
    assert hist[0].withdrawn_at == hist[0].granted_at


def test_duplicate_consent_id_presented_once():
    now = time.time()
    cm = _cm([
        _rec(consent_id="c1", granted_at=now - 100),
        _rec(consent_id="c1", granted_at=now - 90),
    ])
    assert len(cm.get_consent_history("alice")) == 1
    assert len(cm.get_active_consents("alice")) == 1
    assert cm.get_consent_history("alice")[0].granted_at == now - 90
