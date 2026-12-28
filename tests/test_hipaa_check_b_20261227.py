"""hipaa-check-b guards: medical residual consistency surfaces.

Probe-proven 2026-12-27: a stranger could self-authorize PHI
access, record_access trusted a caller-asserted authorized=True
for a stranger (fake authorized log + metadata update), the
record creator was denied VIEW while _can_modify trusted them,
breaches could be reclassified not-a-breach / RCE with no risk
assessment and unsecured PHI (clearing the notification duty),
a tampered notification_required=False hid a confirmed breach
from pending while a tampered True let an RCE record notify,
media notification fired at exactly 500 (rule: more than 500),
already-expired BAAs signed and not-yet-effective BAAs read
expiring, a string status re-terminated a BAA, duplicate
normalized Security Rule ids overwrote the real control and an
implemented row with no implementations counted, and profile /
evaluation / log storage grew unbounded.
"""
import time

from src.compliance.hipaa import (
    AccessType, BaaManager, BaaStatus, BreachClassification,
    HipaaBreachManager, MinimumNecessityEnforcer, PhiAccessManager,
    PhiType, SecurityRuleChecker,
)


def test_no_self_authorize_and_record_access_derives_authorized():
    pam = PhiAccessManager()
    rec = pam.create_phi_record(PhiType.DIAGNOSIS, "patient1", "creator")
    assert pam.authorize_user("mallory", rec.record_id, "mallory") is False
    assert pam.check_access(
        "mallory", rec.record_id, AccessType.VIEW)[0] is False
    log = pam.record_access(
        "mallory", rec.record_id, AccessType.EXPORT, authorized=True)
    assert log.authorized is False
    assert rec.access_count == 0
    assert rec.last_accessed_by is None
    assert len(pam.get_unauthorized_attempts()) == 1
    # Creator is a legitimate accessor; admin grant still works.
    assert pam.check_access(
        "creator", rec.record_id, AccessType.VIEW)[0] is True
    assert pam.authorize_user("doctor1", rec.record_id, "admin") is True
    log = pam.record_access("doctor1", rec.record_id, AccessType.VIEW)
    assert log.authorized is True
    assert rec.access_count == 1
    # View-only grant does not fake an authorized export.
    log = pam.record_access(
        "doctor1", rec.record_id, AccessType.EXPORT, authorized=True)
    assert log.authorized is False
    assert rec.access_count == 1


def test_breach_reclassification_needs_basis_and_pending_derived():
    hb = HipaaBreachManager()
    br = hb.report_breach("desc", [PhiType.SSN], 500)
    assert br.media_notification_required is False
    br501 = hb.report_breach("desc", [PhiType.SSN], 501)
    assert br501.media_notification_required is True
    # No risk assessment / unsecured PHI: duty cannot be cleared.
    assert hb.classify_breach(
        br.breach_id, BreachClassification.NOT_A_BREACH) is False
    assert hb.classify_breach(
        br.breach_id, BreachClassification.LOW_PROBABILITY) is False
    assert hb.classify_breach(
        br.breach_id, BreachClassification.RCE_EXCEPTION) is False
    assert br.classification is BreachClassification.BREACH
    assert br.notification_required is True
    # With a judged risk assessment, low-probability is allowed.
    assert hb.classify_breach(
        br.breach_id, BreachClassification.LOW_PROBABILITY,
        {"note": "assessed"}) is True
    assert br.notification_required is False
    # Tampered flag cannot hide a confirmed breach from pending,
    # nor make an RCE record notify.
    br2 = hb.report_breach("desc", [PhiType.NAME], 10)
    br2.notification_required = False
    assert br2 in hb.get_pending_notifications()
    assert hb.notify_hhs(br2.breach_id) is True
    rce = hb.report_breach(
        "desc", [PhiType.NAME], 10, unsecured_phi=False)
    rce.notification_required = True
    assert rce not in hb.get_pending_notifications()
    assert hb.notify_hhs(rce.breach_id) is False
    assert hb.notify_individuals(rce.breach_id) is False


def test_baa_sign_expiry_and_exact_status():
    bm = BaaManager()
    now = time.time()
    expired = bm.create_baa("Old Co", "BA", [PhiType.NAME], ["Hosting"])
    assert bm.sign_baa(expired.baa_id, now - 1000, now - 10) is False
    assert expired.status is BaaStatus.PENDING
    future = bm.create_baa("Future Co", "BA", [PhiType.NAME], ["Hosting"])
    assert bm.sign_baa(
        future.baa_id, now + 86400, now + 90000) is True
    assert bm.has_baa("Future Co") is False
    assert future not in bm.get_expiring_baas(30)
    live = bm.create_baa("Live Co", "BA", [PhiType.NAME], ["Hosting"])
    assert bm.sign_baa(live.baa_id, now - 10, now + 1000) is True
    assert live in bm.get_expiring_baas(30)
    live.status = "terminated"
    assert bm.terminate_baa(live.baa_id, "again") is False
    assert live.termination_date is None


def test_security_duplicate_id_and_empty_implementations():
    sr = SecurityRuleChecker()
    sr._controls[" access_control "] = {
        "standard": "x", "category": "technical", "required": True,
        "implementations": [], "implemented": True, "evidence": []}
    status = sr.get_compliance_status()
    assert status["total_controls"] == 18
    assert status["implemented_controls"] == 0
    assert status["controls"]["access_control"]["implemented"] is False
    sr._controls["access_control"]["implemented"] = True
    sr._controls["access_control"]["implementations"] = []
    assert sr.get_compliance_status()["implemented_controls"] == 0


def test_storage_bounded_profiles_evaluations_logs():
    mn = MinimumNecessityEnforcer()
    for i in range(3000):
        mn.add_role_profile(f"role{i}", [PhiType.NAME])
    assert len(mn._role_profiles) <= 1000
    for _ in range(11000):
        mn.evaluate_request(
            "r", "physician", PhiType.NAME, "treatment", ["name"])
    assert len(mn._evaluations) <= 10000
    pam = PhiAccessManager()
    rec = pam.create_phi_record(PhiType.NAME, "p", "c")
    for _ in range(11000):
        pam.record_access(
            "u", rec.record_id, AccessType.VIEW, authorized=False)
    assert len(pam._access_logs) <= 10000
