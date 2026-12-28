"""compliance-check-c: registry residual exact/secret shapes.

Prior batches judged GDPR/SOC2/ISO/HIPAA/PCI surfaces; residual was
the registry + old compliance_* helpers delegating to isinstance
judgement: evil strip hooks fabricated frameworks/titles, secret and
bidi text rode into controls/evidence/gaps, evil-eq tampered rows
counted in reports, duplicate-identity rows double-counted, and a
tampered "false" framework flag read active.
"""
import pytest

from src.common.compliance_value import (
    compliance_epoch,
    compliance_limit,
    compliance_optional_text,
    compliance_priority,
    compliance_text_dict,
)
from src.compliance.registry import (
    ComplianceFramework,
    ComplianceRegistry,
)

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return "gdpr"


class EvilTitle(str):
    def strip(self, *a, **k):
        return SECRET


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


class EvilList(list):
    def __iter__(self):
        return iter(["c1", SECRET])


class EvilDict(dict):
    def items(self):
        return [("k", SECRET)]

    def values(self):
        return list(dict.values(self))


def _reg():
    reg = ComplianceRegistry()
    reg.register_framework("gdpr")
    reg.register_control("c1", "T", "D", "gdpr", "A1",
                         category="cat", owner="o1")
    return reg


def test_evil_and_secret_write_shapes_refused():
    reg = ComplianceRegistry()
    with pytest.raises(ValueError):
        reg.register_framework(EvilStr("bogus"))
    assert reg.list_active_frameworks() == []
    for bad_title in (SECRET, EvilTitle("x"), "ok\u202e", "x" * 10001):
        with pytest.raises(ValueError):
            reg.register_control("c1", bad_title, "D", "gdpr", "A1")
    with pytest.raises(ValueError):
        reg.register_control(SECRET, "T", "D", "gdpr", "A1")
    reg.register_control("c1", "T", "D", "gdpr", "A1", owner=SECRET)
    assert reg.get_control("c1").owner is None
    with pytest.raises(ValueError):
        reg.add_evidence("E", location=SECRET)
    with pytest.raises(ValueError):
        reg.add_evidence("E", collected_by="a\u202e")
    ev = reg.add_evidence("E", control_ids=EvilList())
    assert ev.control_ids == []
    assert reg.get_control("c1").evidence_ids == []


def test_old_helpers_exact():
    assert compliance_epoch(10 ** 400) is None
    assert compliance_epoch(1e308) is None
    assert compliance_limit(EvilEq()) == 50
    assert compliance_priority(EvilEq()) == "medium"
    assert compliance_priority("critical") == "critical"
    assert compliance_text_dict(EvilDict()) == {}
    assert compliance_text_dict({"k": SECRET}) == {}
    with pytest.raises(ValueError):
        compliance_optional_text(EvilEq(), "x")
    assert compliance_optional_text("", "x") == ""
    assert compliance_optional_text(None, "x") == ""


def test_tampered_rows_never_count_or_fabricate():
    reg = _reg()
    gap = reg.add_gap("c1", "gap", "critical")
    gap.status = EvilEq()
    gap.severity = EvilEq()
    report = reg.generate_report()
    assert (report.open_gaps, report.critical_gaps) == (0, 0)
    assert reg.get_open_gaps() == []
    # duplicate identity under a second key never double-counts
    reg._controls["other"] = reg.get_control("c1")
    assert reg.generate_report().total_controls == 1
    assert len(reg.list_controls()) == 1
    # evil store fabricates nothing
    reg._controls = EvilDict(reg._controls)
    assert reg.list_controls() == []
    assert reg.get_control("c1") is None


def test_filters_and_active_exact():
    reg = _reg()
    assert len(reg.list_controls(framework=EvilEq())) == 0
    assert len(reg.list_controls(category=EvilEq())) == 0
    assert len(reg.list_controls(framework="gdpr")) == 1
    assert len(reg.list_controls(status="not_started")) == 1
    assert len(reg.list_controls(category="cat", owner="o1")) == 1
    reg._frameworks = {ComplianceFramework.GDPR: "false"}
    assert reg.is_framework_active("gdpr") is False
    assert reg.list_active_frameworks() == []
    assert reg.generate_report().total_controls == 0


def test_mapped_and_gap_text_judged():
    reg = _reg()
    reg.register_control("c2", "T2", "D", "gdpr", "A2")
    assert reg.map_controls("c1", "c2") is True
    assert [c.control_id for c in reg.get_mapped_controls("c1")] == ["c2"]
    reg.get_control("c1").mapped_controls = EvilList()
    assert reg.get_mapped_controls("c1") == []
    # tampered secret title never rides into an identified gap
    reg.get_control("c2").title = SECRET
    reg.get_control("c2").description = SECRET
    gaps = reg.identify_gaps()
    assert gaps and all(SECRET not in g.description
                        and SECRET not in " ".join(g.remediation_steps)
                        for g in gaps)
    with pytest.raises(ValueError):
        reg.add_gap("c1", SECRET)


def test_activity_log_bounded_and_judged():
    reg = _reg()
    reg._activity_log = [{"action": SECRET}] * 20000
    log = reg.get_activity_log(limit=10 ** 9)
    assert len(log) <= 10000
    reg._activity_log = EvilList([{"action": "x"}])
    assert reg.get_activity_log() == []
    assert reg.get_dashboard_data().recent_activities == []
