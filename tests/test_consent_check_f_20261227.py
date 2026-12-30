import os
import time

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/consent-check-f-audit.db")

SECRET = "sk-" + "a" * 36
NB = "\u00a0"
IDEO = "\u3000"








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




def test_duplicate_consent_id_presented_once():
    now = time.time()
    cm = _cm([
        _rec(consent_id="c1", granted_at=now - 100),
        _rec(consent_id="c1", granted_at=now - 90),
    ])
    assert len(cm.get_consent_history("alice")) == 1
    assert len(cm.get_active_consents("alice")) == 1
    assert cm.get_consent_history("alice")[0].granted_at == now - 90
