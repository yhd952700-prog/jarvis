"""soc-check-b guards: SOC2 consistency surfaces fail closed."""
import time

from src.compliance.soc2 import (
    ControlCategory, EvidenceManager, EvidenceType, Soc2ComplianceManager,
    Soc2Control, Soc2ControlsFramework, Soc2ControlStatus, TrustPrinciple,
)

CID = "CC6.1"


def test_deleted_or_tampered_controls_never_shrink_denominator():
    m = Soc2ComplianceManager()
    base = m.generate_report()
    ids = [c.control_id for c in m.framework.list_controls()]
    m.framework.update_control_status(
        ids[0], Soc2ControlStatus.OPERATING_EFFECTIVELY)
    for cid in ids[1:]:
        m.framework._controls.pop(cid, None)
    report = m.generate_report()
    assert report.total_controls == base.total_controls
    assert report.operating_effectively == 1
    assert report.not_started == base.total_controls - 1
    assert report.overall_score < 10
    # deleted canonical control reads not_started, never vanishes
    assert m.framework.get_control(ids[1]).status is (
        Soc2ControlStatus.NOT_STARTED)
    # tampered canonical map cannot mint a fake control
    m.framework._canonical["FAKE.1"] = (
        "Fake", "d", TrustPrinciple.SECURITY,
        ControlCategory.CC1_CONTROL_ENVIRONMENT, ())
    m.framework._controls["FAKE.1"] = Soc2Control(
        "FAKE.1", "Fake", "d", TrustPrinciple.SECURITY,
        ControlCategory.CC1_CONTROL_ENVIRONMENT,
        status=Soc2ControlStatus.OPERATING_EFFECTIVELY)
    assert m.framework.get_control("FAKE.1") is None
    assert m.generate_report().operating_effectively == 1
    # tampered title/points never ride; canonical text restored
    row = m.framework._controls[ids[0]]
    canonical_title = m.framework.get_control(ids[0]).title
    row.title = "Totally Legit Renamed"
    row.points_of_focus = ["bogus point"]
    cleaned = m.framework.get_control(ids[0])
    assert cleaned.title == canonical_title
    assert "bogus point" not in cleaned.points_of_focus


def test_test_exceptions_consistent_with_status():
    m = Soc2ComplianceManager()
    test = m.testing.create_test(CID, "proc", sample_size=10)
    assert m.testing.complete_test(
        test.test_id, "operating_effectively", exceptions=10) is False
    assert m.testing.complete_test(
        test.test_id, "implemented", exceptions=999) is False
    assert m.testing.get_test(test.test_id).status is (
        Soc2ControlStatus.NOT_STARTED)
    assert m.testing.complete_test(
        test.test_id, "failed", exceptions=10) is True
    assert m.testing.get_test(test.test_id).exceptions_found == 10
    empty = m.testing.create_test("CC6.2", "proc", sample_size=0)
    assert m.testing.complete_test(
        empty.test_id, "operating_effectively", exceptions=1) is False
    assert m.testing.complete_test(
        empty.test_id, "operating_effectively", exceptions=0) is True
    # tampered sample-0 exceptions never presented
    row = m.testing._tests[empty.test_id]
    row.exceptions_found = 999
    assert m.testing.get_test(empty.test_id).exceptions_found == 0


def test_gaps_resolve_with_control_and_scope_to_report():
    m = Soc2ComplianceManager()
    gaps = m.identify_gaps()
    assert gaps
    privacy = m.generate_report([TrustPrinciple.PRIVACY])
    assert privacy.open_gaps == sum(
        1 for g in gaps
        if m.framework.get_control(g.control_id).principle
        is TrustPrinciple.PRIVACY)
    for control in m.framework.list_controls():
        m.framework.update_control_status(
            control.control_id, Soc2ControlStatus.OPERATING_EFFECTIVELY)
    assert m.get_open_gaps() == []
    assert m.generate_report().open_gaps == 0
    # manual gap on an operating control stays open until closed
    manual = m.add_gap(CID, "d", severity="critical")
    assert [g.gap_id for g in m.get_open_gaps()] == [manual.gap_id]
    m2 = Soc2ComplianceManager()
    # closed_at without closed never presented
    gap = m2.add_gap(CID, "d")
    m2._gaps[gap.gap_id].closed_at = time.time()
    presented = [g for g in m2.get_open_gaps() if g.gap_id == gap.gap_id]
    assert presented and presented[0].closed_at is None


def test_report_principles_and_na_score():
    m = Soc2ComplianceManager()
    assert m.generate_report([]).total_controls == 0
    assert m.generate_report([]).trust_principles == []
    ids = [c.control_id for c in m.framework.list_controls(
        principle=TrustPrinciple.SECURITY)]
    for cid in ids:
        m.framework.update_control_status(
            cid, Soc2ControlStatus.NOT_APPLICABLE)
    m.framework.update_control_status(
        ids[0], Soc2ControlStatus.OPERATING_EFFECTIVELY)
    report = m.generate_report([TrustPrinciple.SECURITY])
    assert report.overall_score == 100.0  # NA leaves the denominator


def test_manager_managers_bound_to_own_framework():
    m = Soc2ComplianceManager()
    other = Soc2ControlsFramework()
    m._evidence = EvidenceManager(other)
    record = m.evidence.add_evidence(CID, EvidenceType.POLICY_DOCUMENT, "t")
    assert record.evidence_id
    assert m.framework.get_control(CID).evidence
    assert other.get_control(CID).evidence == []


def test_future_dates_never_ride():
    m = Soc2ComplianceManager()
    future = time.time() + 10 ** 7
    m.set_audit_period(future, future + 100, "auditor")
    assert m._audit_period_start is None
    record = m.evidence.add_evidence(CID, EvidenceType.REPORT, "t")
    m.evidence._evidence[record.evidence_id].collected_at = future
    assert m.evidence.get_evidence(record.evidence_id).collected_at == 0.0
