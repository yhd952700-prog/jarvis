"""Grant residual guards (grant-check-c 20261227).

Desktop auto-login consent, HIPAA PHI authorization and GDPR
consent tampered rows: a false-shaped consent never grants,
containers never ride or crash, a bare-string authorized list
never substring-grants, and one tampered consent row never
poisons the whole history.
"""
import pytest

SECRET = {"api_key": "SECRET123"}


def test_desktop_consent_only_true_bool_grants(tmp_path):
    from src.desktop.auto_login import AutoLogin

    store = AutoLogin(tmp_path)
    for garbage in ("false", "true", 1, 0, None, SECRET, ["x"]):
        with pytest.raises(ValueError):
            store.record_consent(garbage)
        assert store.consent() is None
    store.record_consent(False)
    assert store.consent() == "denied"
    store.record_consent(True)
    assert store.consent() == "granted"
    # Garbage after a real decision never flips it.
    with pytest.raises(ValueError):
        store.record_consent("false")
    assert store.consent() == "granted"


def test_hipaa_authorize_revoke_shapes():
    from src.compliance.hipaa import PhiAccessManager, PhiType

    pam = PhiAccessManager()
    record = pam.create_phi_record(PhiType.MEDICAL_RECORD, "patient1", "admin")
    assert pam.authorize_user(SECRET, record.record_id, "admin") is False
    assert pam.authorize_user("doc", SECRET, "admin") is False
    assert pam.authorize_user("doc", record.record_id, SECRET) is False
    assert record.authorized_users == []
    assert pam.authorize_user("doctor1", record.record_id, "admin") is True
    assert record.authorized_users == ["doctor1"]
    assert pam.revoke_access(SECRET, record.record_id) is False
    assert pam.revoke_access("doctor1", SECRET) is False
    assert pam.revoke_access("doctor1", record.record_id) is True
    assert record.authorized_users == []
    # Tampered bare-string list: one user, never substring, no crash.
    record.authorized_users = "doctor1"
    assert pam.revoke_access("doc", record.record_id) is False
    assert pam.revoke_access("doctor1", record.record_id) is True
    assert record.authorized_users == []


def test_hipaa_check_access_never_substring_grants():
    from src.compliance.hipaa import AccessType, PhiAccessManager, PhiType

    pam = PhiAccessManager()
    record = pam.create_phi_record(PhiType.MEDICAL_RECORD, "patient1", "admin")
    record.authorized_users = "doctor1"
    assert pam.check_access("doc", record.record_id, AccessType.VIEW)[0] is False
    assert pam.check_access("doctor1", record.record_id, AccessType.VIEW)[0] is True
    assert pam.check_access(SECRET, record.record_id, AccessType.VIEW)[0] is False
    assert pam.check_access("doctor1", SECRET, AccessType.VIEW)[0] is False
    assert pam.check_access("doctor1", record.record_id, SECRET)[0] is False
    assert pam.check_access("doctor1", record.record_id, "view")[0] is False
    # Tampered authorization map: bare string is one phi id set entry
    # for one user, garbage entries never grant.
    pam._user_authorizations[record.record_id] = "nurse1"
    assert pam.check_access("nurse", record.record_id, AccessType.VIEW)[0] is False
    assert pam.check_access("nurse1", record.record_id, AccessType.VIEW)[0] is True


def test_hipaa_create_and_record_shapes():
    from src.compliance.hipaa import AccessType, PhiAccessManager, PhiType

    pam = PhiAccessManager()
    for args in ((SECRET, "patient1", "admin"),
                 (PhiType.MEDICAL_RECORD, SECRET, "admin"),
                 (PhiType.MEDICAL_RECORD, "patient1", SECRET),
                 ("medical_record", "patient1", "admin")):
        with pytest.raises(ValueError):
            pam.create_phi_record(*args)
    assert pam._records == {}
    record = pam.create_phi_record(PhiType.MEDICAL_RECORD, "patient1", "admin")
    log = pam.record_access(SECRET, SECRET, SECRET, purpose=SECRET,
                            authorized="false",
                            minimum_necessary_compliant="false")
    assert log.user_id == "" and log.phi_id == ""
    assert log.access_type is AccessType.VIEW
    assert log.purpose == "" and log.authorized is False
    assert log.minimum_necessary_compliant is None
    assert "SECRET123" not in repr(log)
    assert pam.deidentify_record(SECRET) is False
    assert pam.deidentify_record(record.record_id) is True
    pam._access_logs.append(SECRET)
    assert pam.get_access_logs(limit=SECRET)
    assert pam.get_unauthorized_attempts()


def test_gdpr_tampered_rows_never_poison_consent():
    from src.compliance.gdpr import ConsentManager, ConsentRecord

    cm = ConsentManager()
    cm.grant_consent("u1", "marketing")
    cm._consents["u1"].append(SECRET)
    cm._consents["u1"].append("marketing")
    assert cm.has_consent("u1", "marketing") is True
    history = cm.get_consent_history("u1")
    assert len(history) == 1 and isinstance(history[0], ConsentRecord)
    assert len(cm.get_active_consents("u1")) == 1
    assert cm.get_expired_consents() == []
    # Garbage withdrawal reason refuses, consent stays granted.
    assert cm.withdraw_consent("u1", "marketing", reason=SECRET) is None
    assert cm.has_consent("u1", "marketing") is True
    withdrawn = cm.withdraw_consent("u1", "marketing", reason="no longer")
    assert withdrawn is not None
    assert cm.has_consent("u1", "marketing") is False


def test_gdpr_bare_string_history_and_metadata():
    from src.compliance.gdpr import ConsentManager

    cm = ConsentManager()
    cm._consents["u"] = "marketing"
    assert cm.has_consent("u", "marketing") is False
    assert cm.get_consent_history("u") == []
    assert cm.get_active_consents("u") == []
    assert cm.withdraw_consent("u", "marketing") is None
    with pytest.raises(ValueError):
        cm.grant_consent("u", "marketing")
    cm2 = ConsentManager()
    record = cm2.grant_consent("u2", "marketing")
    record.metadata = SECRET
    withdrawn = cm2.withdraw_consent("u2", "marketing", reason="stop")
    assert withdrawn is not None
    assert withdrawn.metadata == {"withdrawal_reason": "stop"}
