"""soc-check guards: SOC2 residual surfaces fail closed."""
import pytest

from src.compliance.soc2 import (
    ControlCategory, EvidenceType, Soc2ComplianceManager, Soc2Control,
    Soc2ControlStatus, Soc2EvidenceRecord, Soc2Gap, TrustPrinciple,
)

SECRET = "sk-proj-1234567890abcdefghij"
CID = "CC6.1"


def test_evidence_type_and_orphan_and_secret_refused():
    m = Soc2ComplianceManager()
    with pytest.raises(ValueError):
        m.evidence.add_evidence(CID, "banana", "t")  # no OTHER crash
    with pytest.raises(ValueError):
        m.evidence.add_evidence("ZZ9.9", "policy", "t")  # orphan
    with pytest.raises(ValueError):
        m.evidence.add_evidence(CID, "policy", SECRET)
    with pytest.raises(ValueError):
        m.evidence.add_evidence(CID, "policy", "t", location=SECRET)

    class EvilStr(str):
        def strip(self):
            return "policy"

    with pytest.raises(ValueError):
        m.evidence.add_evidence(CID, EvilStr("banana"), "t")
    rec = m.evidence.add_evidence(CID, "policy", "ok")
    assert m.evidence.archive_evidence(rec.evidence_id) is True
    assert m.evidence.archive_evidence(rec.evidence_id) is False


def test_fake_controls_never_inflate_report():
    m = Soc2ComplianceManager()
    base = m.generate_report([TrustPrinciple.SECURITY])
    for i in range(5):
        m.framework._controls[f"FAKE{i}"] = Soc2Control(
            f"FAKE{i}", "Fake", "d", TrustPrinciple.SECURITY,
            ControlCategory.CC6_LOGICAL_ACCESS,
            status=Soc2ControlStatus.OPERATING_EFFECTIVELY)
    # identity mismatch + tampered status/title read fail-closed
    m.framework._controls[CID].control_id = "CC9.9"
    c = m.framework._controls["CC6.2"]
    c.status = "operating_effectively"
    c.title = SECRET
    report = m.generate_report([TrustPrinciple.SECURITY])
    # soc-check-b: denominator is the canonical set; the tampered
    # row reads not_started, never vanishes and shrinks the total
    assert report.total_controls == base.total_controls
    assert report.operating_effectively == 0
    assert m.framework.get_control(CID).status is (
        Soc2ControlStatus.NOT_STARTED)
    cleaned = m.framework.get_control("CC6.2")
    assert cleaned.status is Soc2ControlStatus.NOT_STARTED
    assert SECRET not in cleaned.title
    # read copies: mutating them never rewrites the store
    cleaned.status = Soc2ControlStatus.OPERATING_EFFECTIVELY
    assert m.generate_report(
        [TrustPrinciple.SECURITY]).operating_effectively == 0
    # by_principle reconciles with totals
    m.framework.update_control_status("CC6.3", "failed")
    m.framework.update_control_status("CC6.4", "not_applicable")
    report = m.generate_report([TrustPrinciple.SECURITY])
    bucket = report.by_principle["security"]
    assert bucket["failed"] == 1 and bucket["not_applicable"] == 1
    assert sum(v for k, v in bucket.items() if k != "total") == bucket["total"]


def test_gaps_deduped_close_once_and_judged():
    m = Soc2ComplianceManager()
    first = m.identify_gaps()
    second = m.identify_gaps()
    assert len(first) == len(second) == len(m.get_open_gaps())
    # soc-check-b: report gaps scope to the reported principles
    assert m.generate_report().open_gaps == sum(
        1 for g in first
        if m.framework.get_control(g.control_id).principle in (
            TrustPrinciple.SECURITY, TrustPrinciple.AVAILABILITY,
            TrustPrinciple.CONFIDENTIALITY))
    gap = first[0]
    assert m.close_gap(gap.gap_id) is True
    closed_at = m._gaps[gap.gap_id].closed_at
    assert m.close_gap(gap.gap_id) is False
    assert m._gaps[gap.gap_id].closed_at == closed_at
    with pytest.raises(ValueError):
        m.add_gap("ZZ9.9", "d")
    with pytest.raises(ValueError):
        m.add_gap(CID, SECRET)
    # tampered gap rows never crash or ride
    m._gaps["x"] = Soc2Gap("y", CID, SECRET, severity={"k": 1},
                           closed="false")
    m._gaps["z"] = None
    open_gaps = m.get_open_gaps()
    assert all(g.gap_id != "y" for g in open_gaps)
    assert m.generate_report().open_gaps == sum(
        1 for g in open_gaps
        if m.framework.get_control(g.control_id).principle in (
            TrustPrinciple.SECURITY, TrustPrinciple.AVAILABILITY,
            TrustPrinciple.CONFIDENTIALITY))


def test_testing_lifecycle_and_counts_judged():
    m = Soc2ComplianceManager()
    with pytest.raises(ValueError):
        m.testing.create_test("ZZ9.9", "proc")
    with pytest.raises(ValueError):
        m.testing.create_test(CID, SECRET)
    test = m.testing.create_test(CID, "proc", sample_size=2)
    assert m.testing.complete_test(
        test.test_id, "not_started", exceptions=1) is False
    assert m.testing.complete_test(
        test.test_id, "operating_effectively", exceptions=999,
        findings=SECRET) is False  # secret refused, no state change
    assert m.testing.get_test(test.test_id).status is (
        Soc2ControlStatus.NOT_STARTED)
    # soc-check-b: exceptions beyond/throughout the sample never
    # complete as operating effectively
    assert m.testing.complete_test(
        test.test_id, "operating_effectively", exceptions=999) is False
    assert m.testing.complete_test(
        test.test_id, "operating_effectively", exceptions=2) is False
    assert m.testing.complete_test(
        test.test_id, "operating_effectively", exceptions=1) is True
    cleaned = m.testing.get_test(test.test_id)
    assert cleaned.exceptions_found == 1
    assert m.testing.complete_test(test.test_id, "failed") is False
    assert m.testing.get_test(test.test_id).status is (
        Soc2ControlStatus.OPERATING_EFFECTIVELY)
    # tampered test rows skipped, never crash
    m.testing._tests["a"] = "garbage"
    assert all(t.test_id != "a" for t in m.testing.list_tests())


def test_tampered_evidence_and_manager_attrs():
    m = Soc2ComplianceManager()
    m.evidence._evidence["x"] = Soc2EvidenceRecord(
        "y", CID, EvidenceType.REPORT, SECRET, is_archived="false")
    m.evidence._evidence["z"] = "garbage"
    assert m.evidence.list_evidence() == []
    assert m.evidence.archive_evidence("x") is False
    m.set_audit_period(2000, 1000, SECRET)
    assert m._audit_period_start is None and m._audit_period_end is None
    assert m._auditor is None
    m.set_audit_period(1000, 2000, "auditor")
    assert (m._audit_period_start, m._audit_period_end) == (1000.0, 2000.0)
    assert m._auditor == "auditor"
    m._framework = {"evil": 1}
    assert type(m.framework).__name__ == "Soc2ControlsFramework"
    m._evidence = {"evil": 1}
    assert type(m.evidence).__name__ == "EvidenceManager"
    # secret owner/details refused, no state change
    m2 = Soc2ComplianceManager()
    assert m2.framework.set_control_owner(CID, SECRET) is False
    assert m2.framework.get_control(CID).owner is None
    assert m2.framework.update_control_status(
        CID, "implemented", SECRET) is False
    assert m2.framework.get_control(CID).status is (
        Soc2ControlStatus.NOT_STARTED)


def test_stores_bounded():
    m = Soc2ComplianceManager()
    for _ in range(10000):
        m.add_gap(CID, "d")
    with pytest.raises(ValueError):
        m.add_gap(CID, "d")
