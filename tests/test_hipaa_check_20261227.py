"""hipaa-check guards: medical residual surfaces.

Probe-proven 2026-12-27: evil-eq log filters leaked every PHI
access log, tampered log rows rode containers/secrets and live
aliases, evil stores/subclass records fabricated authorization,
unauthorized access updated record metadata, secret control ids
rode Security Rule status, bogus implementations read implemented,
breach pending vanished before individuals were notified and
post-notification reclassification cleared the duty.
"""
from src.compliance.hipaa import (
    AccessType, BreachClassification, HipaaBreachManager,
    PhiAccessLog, PhiAccessManager, PhiDataRecord, PhiType,
    SecurityRuleChecker,
)

SECRET = "sk-proj-" + "A" * 40


class EvilEq(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash(str(self))


class EvilBool:
    def __bool__(self):
        raise RuntimeError(SECRET)


def _pam():
    pam = PhiAccessManager()
    rec = pam.create_phi_record(PhiType.DIAGNOSIS, "patient1", "creator")
    pam.authorize_user("doctor1", rec.record_id, "admin")
    pam.record_access("doctor1", rec.record_id, AccessType.VIEW)
    pam.record_access(
        "stranger", rec.record_id, AccessType.VIEW, authorized=False)
    return pam, rec


def test_log_filters_judged_and_rows_sanitized_copies():
    pam, rec = _pam()
    assert pam.get_access_logs(user_id=EvilEq("nobody")) == []
    assert pam.get_access_logs(user_id=EvilBool()) == []
    assert pam.get_access_logs(access_type=EvilEq("view")) == []
    assert pam.get_access_logs(start_time="yesterday") == []
    assert len(pam.get_access_logs(user_id="doctor1")) == 1
    log = pam._access_logs[0]
    log.user_id = {"api_key": SECRET}
    log.purpose = SECRET
    log.metadata = {"k": SECRET}
    out = pam.get_access_logs()
    assert SECRET not in repr(out)
    out[1].authorized = True
    assert pam._access_logs[1].authorized is False
    assert pam.get_unauthorized_attempts(start_time=EvilBool()) == []
    pam._access_logs = [
        PhiAccessLog(
            log_id=str(i), user_id="u", phi_type=PhiType.NAME,
            phi_id=rec.record_id, access_type=AccessType.VIEW,
            authorized=False)
        for i in range(20000)]
    assert len(pam.get_unauthorized_attempts()) == 10000


def test_record_store_exact_identity_no_fabrication():
    pam, rec = _pam()

    class EvilRecord(PhiDataRecord):
        def __getattribute__(self, name):
            if name == "authorized_users":
                raise RuntimeError(SECRET)
            return super().__getattribute__(name)

    rec.__class__ = EvilRecord
    assert pam.check_access(
        "doctor1", rec.record_id, AccessType.VIEW)[0] is False
    rec.__class__ = PhiDataRecord
    pam._records["other-id"] = rec
    assert pam.check_access(
        "doctor1", "other-id", AccessType.VIEW)[0] is False

    class EvilDict(dict):
        def get(self, key, default=None):
            return rec

    pam._records = EvilDict()
    assert pam.check_access(
        "doctor1", "anything", AccessType.VIEW)[0] is False


def test_unauthorized_access_does_not_update_record():
    pam = PhiAccessManager()
    rec = pam.create_phi_record(PhiType.NAME, "patient1", "creator")
    pam.record_access(
        "stranger", rec.record_id, AccessType.EXPORT, authorized=False)
    assert rec.access_count == 0
    assert rec.last_accessed_by is None
    pam.authorize_user("doctor1", rec.record_id, "admin")
    pam.record_access("doctor1", rec.record_id, AccessType.VIEW)
    assert rec.access_count == 1
    assert rec.last_accessed_by == "doctor1"
    for i in range(2000):
        pam.authorize_user(f"u{i}", rec.record_id, "admin")
    assert len(rec.authorized_users) <= 1000


def test_security_rule_secret_id_and_bogus_implementation():
    sr = SecurityRuleChecker()
    sr._controls[SECRET] = {
        "standard": "x", "category": "technical", "required": True,
        "implementations": [], "implemented": True, "evidence": []}
    status = sr.get_compliance_status()
    assert SECRET not in repr(status)
    assert sr.mark_control_implemented(
        "access_control", "ev",
        implementation="not_a_real_impl") is False
    assert sr.list_controls()["access_control"]["implemented"] is False
    assert sr.mark_control_implemented(
        "access_control", "ev",
        implementation="unique_user_identification") is True


def test_breach_pending_until_both_notified_no_downgrade():
    bm = HipaaBreachManager()
    breach = bm.report_breach("desc", [PhiType.NAME], 600)
    assert bm.notify_hhs(breach.breach_id) is True
    assert bm.get_pending_notifications() == [breach]
    assert bm.classify_breach(
        breach.breach_id, BreachClassification.NOT_A_BREACH) is False
    assert breach.notification_required is True
    assert bm.notify_individuals(breach.breach_id) is True
    assert bm.get_pending_notifications() == []
    other = bm.report_breach(
        "desc", [PhiType.NAME], 10, unsecured_phi=False)
    assert other.notification_required is False
    assert bm.notify_hhs(other.breach_id) is False
    assert bm.notify_individuals(other.breach_id) is False


def test_breach_window_evil_store_and_deadline():
    bm = HipaaBreachManager()
    breach = bm.report_breach("desc", [PhiType.NAME], 10)

    class EvilDict(dict):
        def get(self, key, default=None):
            return breach

    bm._breaches = EvilDict()
    assert bm.is_within_60day_window("anything") is False
    assert bm.is_within_60day_window({"x": 1}) is False

    class EvilBreach(type(breach)):
        def __getattribute__(self, name):
            if name == "notification_deadline":
                raise RuntimeError(SECRET)
            return super().__getattribute__(name)

    breach.__class__ = EvilBreach
    bm._breaches = {breach.breach_id: breach}
    assert bm.is_within_60day_window(breach.breach_id) is True
