"""evidence-check c 20261226: compliance evidence residual shapes.

evidence-check covered evidence-chain source/claim shapes and
evidence-check-b covered HD-05 bundle shapes; residual surface is
compliance registry evidence (add/review/list/report) plus framework
mark-implemented evidence appends. Garbage must fail closed: a bare
string control_ids must not split per character and promote single
character controls, "false" must not approve evidence, containers
must not ride in as repr evidence, tampered rows must not crash or
inflate the report.
"""
import pytest

from src.compliance.hipaa import SecurityRuleChecker
from src.compliance.pci_dss import PciDssControls
from src.compliance.registry import (
    ComplianceFramework,
    ComplianceRegistry,
    ControlStatus,
    EvidenceStatus,
)


def _reg():
    reg = ComplianceRegistry()
    reg.register_framework(ComplianceFramework.GDPR)
    for cid in ("a", "b", "c1"):
        reg.register_control(cid, "T", "D", ComplianceFramework.GDPR, cid)
    return reg


def test_bare_string_control_ids_not_split():
    reg = _reg()
    ev = reg.add_evidence("T", control_ids="ab")
    assert ev.control_ids == ["ab"]
    assert reg.get_control("a").status is ControlStatus.NOT_STARTED
    assert reg.get_control("a").evidence_ids == []
    ev2 = reg.add_evidence("T", control_ids=["c1", "c1", 123, {"x": 1}, ""])
    assert ev2.control_ids == ["c1"]
    assert reg.get_control("c1").status is ControlStatus.EVIDENCE_COLLECTED


def test_container_evidence_fields_refused():
    reg = _reg()
    with pytest.raises(ValueError):
        reg.add_evidence({"token": "s"}, control_ids=["c1"])
    with pytest.raises(ValueError):
        reg.add_evidence("T", description=["x"])
    with pytest.raises(ValueError):
        reg.add_evidence("T", location={"path": "/x"})
    assert reg.list_evidence() == []
    assert "token" not in repr(reg.get_activity_log())


def test_review_false_string_never_approves():
    reg = _reg()
    ev = reg.add_evidence("T", control_ids=["c1"])
    for approved in ("false", "true", 1, ["yes"], None):
        assert reg.review_evidence(ev.evidence_id, "rev", approved) is True
        assert ev.status is EvidenceStatus.NEEDED
    assert reg.review_evidence(ev.evidence_id, "rev", True) is True
    assert ev.status is EvidenceStatus.APPROVED
    # garbage reviewer / id fail closed, no state change
    assert reg.review_evidence(ev.evidence_id, ["rev"], False) is False
    assert ev.status is EvidenceStatus.APPROVED and ev.reviewer == "rev"
    assert reg.review_evidence([], "rev", True) is False
    assert reg.get_evidence([]) is None
    assert reg.get_control([]) is None


def test_registration_garbage_fail_closed():
    reg = ComplianceRegistry()
    with pytest.raises(ValueError):
        reg.register_framework("banana")
    with pytest.raises(ValueError):
        reg.register_framework(["gdpr"])
    reg.register_framework("gdpr")
    assert reg.is_framework_active(ComplianceFramework.GDPR) is True
    assert reg.is_framework_active(["gdpr"]) is False
    with pytest.raises(ValueError):
        reg.register_control([], "T", "D", ComplianceFramework.GDPR, "x")
    with pytest.raises(ValueError):
        reg.register_control("x", "T", "D", "banana", "x")
    reg.register_control("x", "T", "D", "gdpr", "x", priority={"p": 1},
                         owner=["o"])
    assert reg.get_control("x").priority == "medium"
    assert reg.get_control("x").owner is None
    # re-register must not wipe collected evidence linkage
    reg.add_evidence("E", control_ids=["x"])
    with pytest.raises(ValueError):
        reg.register_control("x", "T2", "D", ComplianceFramework.GDPR, "x")
    assert reg.get_control("x").evidence_ids


def test_report_tampered_rows_skipped_not_crash():
    reg = _reg()
    ev = reg.add_evidence("T", control_ids=["c1"])
    ev.status = "approved"  # tampered legacy row
    reg.get_control("a").status = "implemented"
    reg.get_control("b").framework = "gdpr"
    report = reg.generate_report(frameworks="gdpr")
    assert report.total_controls == 2  # a + c1; b tampered framework skipped
    assert report.evidence_status == {}
    assert report.overall_compliance_score == 50.0  # only c1 evidence
    dash = reg.get_dashboard_data()
    assert dash.evidence_collected == 0
    with pytest.raises(ValueError):
        reg.generate_report(frameworks=["banana"])


def test_activity_log_limit_judged():
    reg = _reg()
    assert reg.get_activity_log(limit="x")
    assert reg.get_activity_log(limit=-1) == []
    assert len(reg.get_activity_log(limit=2)) == 2
    assert reg.list_evidence(control_id=[]) == []


def test_framework_mark_evidence_container_refused():
    hipaa = SecurityRuleChecker()
    cid = next(iter(hipaa._controls))
    assert hipaa.mark_control_implemented(cid, evidence={"token": "s"}) is False
    assert hipaa._controls[cid]["implemented"] is False
    assert hipaa.mark_control_implemented([], evidence="ok") is False
    assert hipaa.mark_control_implemented(cid, evidence="policy doc") is True
    assert hipaa._controls[cid]["evidence"] == ["policy doc"]

    pci = PciDssControls()
    rid = next(iter(pci._controls))
    assert pci.mark_implemented(rid, details=["x"], evidence="e") is False
    assert pci._controls[rid].implemented is False
    assert pci.mark_implemented(rid, evidence=["e"]) is False
    assert pci.mark_implemented(rid, details="done", evidence="scan") is True
    assert pci._controls[rid].evidence == ["scan"]
