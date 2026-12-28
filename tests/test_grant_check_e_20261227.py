"""Grant check e 20261227 guards: huge-int/unicode-digit crashes,
secret reason/evidence riding, consent-map alias, disabled space
grant visibility, enum-member canonical values."""
import enum
import os
import sqlite3

import pytest

os.environ.setdefault("AUDIT_DB_PATH", "/tmp/grant-check-e-audit.db")

SECRET = "sk-" + "a" * 40


def test_grant_value_numeric_and_text_shapes():
    from src.common import grant_value as gv

    assert gv.consent_epoch_or_none(10 ** 400) is None
    assert gv.expires_seconds_or_none(10 ** 400) is None
    assert gv.consent_epoch_or_none(1700000000) == 1700000000.0
    assert gv.lease_grant_id_or_none("\u00b2") is None
    assert gv.lease_grant_id_or_none("\u0661\u0662\u0663") is None
    assert gv.lease_grant_id_or_none("\uff11\uff12") is None
    assert gv.lease_grant_id_or_none("123") == 123
    assert gv.grant_reason_or_none(SECRET) is None
    assert gv.grant_reason_or_none("ok\u202eevil") is None
    assert gv.grant_reason_or_none("owner approved") == "owner approved"
    assert gv.consent_evidence_or_none(SECRET, 128) is None
    assert gv.consent_evidence_or_none("203.0.113.7", 128) == "203.0.113.7"


def test_consent_map_cleaned_copy():
    from src.common import grant_value as gv

    src = {"alice": True, "bob": "false", "carol": 1,
           " dave ": True, SECRET: True, "x" * 5000: True}
    out = gv.consent_map_or_empty(src)
    assert out == {"alice": True, "dave": True}
    out["mallory"] = True
    assert "mallory" not in src
    # stored ids: huge set never materialised whole, cap holds
    assert len(gv.stored_grant_ids(
        {f"id{i}" for i in range(50000)})) <= 1000


def _svc(tmp_path):
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    svc = ConnectAppsService(
        center, space_validator=lambda m, owners=None: None,
        agent_in_space=lambda a, s: True,
        upstream_verifier=lambda s, k: True)
    acc = svc.create_account("notion", label="x",
                             owner_principal="hughes",
                             space_id="space-a", company_id="comp-a")
    svc.connect_api_key(acc["account_id"], api_key="k123456789")
    return svc, acc["account_id"], str(tmp_path / "cc.db")


def test_disabled_space_grant_not_visible(tmp_path):
    svc, aid, db = _svc(tmp_path)
    svc.set_space_grant(aid, space_id="space-b", max_access="read",
                        enabled=True)
    assert aid in [a["account_id"]
                   for a in svc.list_accounts(space_id="space-b")]
    svc.set_space_grant(aid, space_id="space-b", max_access="read",
                        enabled=False)
    assert aid not in [a["account_id"]
                       for a in svc.list_accounts(space_id="space-b")]
    svc.set_space_grant(aid, space_id="space-b", max_access="none",
                        enabled=True)
    assert aid not in [a["account_id"]
                       for a in svc.list_accounts(space_id="space-b")]
    con = sqlite3.connect(db)
    con.execute("UPDATE connection_space_grants SET enabled='false',"
                " max_access='read' WHERE space_id='space-b'")
    con.commit()
    con.close()
    assert aid not in [a["account_id"]
                       for a in svc.list_accounts(space_id="space-b")]
    assert svc.list_accounts(space_id=["space-b"]) == []


def test_enum_member_grants_canonical(tmp_path):
    class Acc(enum.Enum):
        READ = "read"
        WRITE = "write"

    class Pol(enum.Enum):
        ALLOW = "allow"

    svc, aid, _db = _svc(tmp_path)
    got = svc.set_tool_grant(aid, agent_id="bot1", tool_id="t1",
                             access=Acc.WRITE, policy=Pol.ALLOW)
    assert got["access"] == "write" and got["policy"] == "allow"
    assert type(got["access"]) is str
    got2 = svc.set_space_grant(aid, space_id="space-a",
                               max_access=Acc.READ, enabled=True)
    assert got2["max_access"] == "read"
    assert type(got2["max_access"]) is str
    svc.set_space_grant(aid, space_id="space-a", max_access="write",
                        enabled=True)
    d = svc.authorize(aid, agent_id="bot1", tool_id="t1",
                      operation=Acc.READ, space_id="space-a",
                      principal="hughes")
    assert d["allowed"] is True and d["operation"] == "read"
    assert type(d["operation"]) is str


def test_gdpr_consent_evidence_and_huge_expiry():
    from src.compliance.gdpr import ConsentManager

    cm = ConsentManager()
    with pytest.raises(ValueError):
        cm.grant_consent("u1", "marketing", expires_in=10 ** 400)
    with pytest.raises(ValueError):
        cm.grant_consent("u1", "marketing", ip_address=SECRET)
    with pytest.raises(ValueError):
        cm.grant_consent("u1", "marketing",
                         user_agent="ua " + SECRET)
    rec = cm.grant_consent("u1", "marketing", scope=["email"],
                           ip_address="203.0.113.7",
                           user_agent="Mozilla/5.0")
    assert rec.ip_address == "203.0.113.7"
    # tampered stored evidence cleans on read, never rides history
    cm._consents["u1"][0].ip_address = SECRET
    cm._consents["u1"][0].user_agent = "ua " + SECRET
    hist = cm.get_consent_history("u1")
    assert hist[0].ip_address is None
    assert hist[0].user_agent is None
