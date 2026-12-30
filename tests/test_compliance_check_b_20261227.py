"""compliance-check-b guards: HIPAA residual surfaces.

Probe-proven 2026-12-27: garbage shapes crashed managers, rode in
containers/secrets, false-strings read true, terminated BAAs
resurrected, tampered rows crashed/inflated reports.
"""
import time

import pytest

from src.compliance.hipaa import (
    BaaManager, BaaStatus, BreachClassification, HipaaBreachManager,
    MinimumNecessityEnforcer, PhiType, SecurityRuleChecker,
)

SECRET = "sk-probe-secret-1234567890abcdef"


def test_minimum_necessity_garbage_never_compliant_or_crash():
    m = MinimumNecessityEnforcer()
    assert m.evaluate_request(
        "doc", "physician", PhiType.DIAGNOSIS, "treatment",
        ["name"]).is_compliant is True
    for args in [
        ("doc", ["physician"], PhiType.DIAGNOSIS, "treatment", []),
        ("doc", {"k": SECRET}, PhiType.DIAGNOSIS, "treatment", []),
        ("doc", "physician", "banana", "treatment", []),
        ("doc", "physician", PhiType.SSN, "treatment", []),
    ]:
        ev = m.evaluate_request(*args)
        assert ev.is_compliant is False
        assert SECRET not in repr(ev)
    ev = m.evaluate_request(
        {"api_key": SECRET}, "physician", PhiType.DIAGNOSIS,
        "treatment", "name")
    assert ev.requested_fields == ["name"]
    assert ev.approved_fields == ["name"]
    assert SECRET not in repr(ev)
    m.add_role_profile({"k": SECRET}, [PhiType.SSN])
    m.add_role_profile("physician", {"k": SECRET})
    assert PhiType.DIAGNOSIS in m.get_allowed_phi_types(
        "physician", "treatment")
    m._role_profiles["physician"] = "diagnosis"
    assert m.evaluate_request(
        "doc", "physician", PhiType.DIAGNOSIS, "treatment",
        []).is_compliant is False


def test_baa_lifecycle_and_tampered_rows():
    bm = BaaManager()
    with pytest.raises(ValueError):
        bm.create_baa({"api_key": SECRET}, "BA", [PhiType.NAME], ["svc"])
    baa = bm.create_baa("Acme", "BA", "name", "hosting")
    assert baa.phi_types_involved == [PhiType.NAME]
    assert baa.services_provided == ["hosting"]
    assert bm.get_baa(["x"]) is None
    now = time.time()
    assert bm.sign_baa(baa.baa_id, now - 10, now + 1000) is True
    assert bm.has_baa("Acme") is True
    assert bm.sign_baa(baa.baa_id, now - 10, now + 2000) is False
    assert bm.terminate_baa(baa.baa_id, {"api_key": SECRET}) is False
    assert baa.status is BaaStatus.SIGNED
    assert bm.terminate_baa(baa.baa_id, "done") is True
    assert bm.terminate_baa(baa.baa_id, "again") is False
    assert bm.sign_baa(baa.baa_id, now - 10, now + 1000) is False
    assert baa.status is BaaStatus.TERMINATED
    bm._baas["junk"] = "hello"
    baa.status = "signed"
    assert bm.get_active_baas() == []
    assert bm.list_baas() == [baa]
    assert bm.has_baa({"api_key": SECRET}) is False
    assert SECRET not in repr(baa)


def test_security_rule_tampered_rows_never_inflate_or_crash():
    s = SecurityRuleChecker()
    assert s.mark_control_implemented(
        "access_control", "rbac") is True
    s._controls["junk"] = "hello"
    s._controls["bad"] = {"category": {"api_key": SECRET},
                          "implemented": "false", "evidence": []}
    s._controls["audit_controls"]["implemented"] = "false"
    s._controls["integrity"]["evidence"] = "tampered"
    status = s.get_compliance_status()
    assert status["implemented_controls"] == 1
    assert SECRET not in repr(status)
    assert list(s.list_controls(implemented_only=True)) == [
        "access_control"]
    assert s.list_controls(category={"k": SECRET}) == {}
    assert s.mark_control_implemented("integrity", "hash") is True
    assert s._controls["integrity"]["evidence"] == ["hash"]


def test_hipaa_breach_garbage_and_notify_once():
    h = HipaaBreachManager()
    with pytest.raises(ValueError):
        h.report_breach({"api_key": SECRET}, [PhiType.NAME], 10)
    with pytest.raises(ValueError):
        h.report_breach("desc", [PhiType.NAME], 10,
                        detected_at="yesterday")
    with pytest.raises(ValueError):
        h.report_breach("desc", [PhiType.NAME], 10,
                        detected_at=time.time() + 10 * 365 * 86400)
    br = h.report_breach("desc", "name", "600", unsecured_phi="false")
    assert br.phi_types_affected == [PhiType.NAME]
    assert br.individuals_affected == 0
    assert br.unsecured_phi is True
    assert br.classification is BreachClassification.BREACH
    assert h.classify_breach(br.breach_id, "not_a_breach",
                             {"k": {"api_key": SECRET}}) is False
    assert br.classification is BreachClassification.BREACH
    assert h.classify_breach(
        br.breach_id, BreachClassification.BREACH,
        {"note": "assessed"}) is True
    assert h.notify_hhs(["x"]) is False
    assert h.notify_hhs(br.breach_id) is True
    notified_at = br.hhs_notified_at
    assert h.notify_hhs(br.breach_id) is False
    assert br.hhs_notified_at == notified_at
    h._breaches["junk"] = "x"
    br.notification_required = "false"
    br.hhs_notified = "false"
    assert h.get_pending_notifications() == [br]
    assert SECRET not in repr(br)
