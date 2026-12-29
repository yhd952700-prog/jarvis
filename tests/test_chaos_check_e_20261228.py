"""chaos-check-e: labelled PII / hyphen synonym secret / homoglyph
+ namespace + leet evidence keys / duplicate history cap / wrapped
status vocab."""
import copy
from datetime import datetime, timedelta, timezone

from src.common.simulation_value import (
    CHAOS_SCENARIOS, chaos_error_text, chaos_evidence_or_none,
    chaos_passed_evidence_or_none, chaos_report_or_none,
    chaos_text_or_none, judged_chaos_history)


def _report(did, fin):
    return {
        "schema": "jarvis.chaos-drill/v1", "drill_id": did,
        "started_at": (fin - timedelta(seconds=5)).isoformat(),
        "finished_at": fin.isoformat(), "isolated": True,
        "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": [{
            "id": sid, "label": label, "status": "passed",
            "detail": "ok detail", "evidence": {"rows": 2},
            "duration_ms": 10} for sid, label in CHAOS_SCENARIOS],
        "counts": {"total": 4, "passed": 4, "failed": 0},
        "tier": "ready"}


def test_labelled_pii_refused():
    for text in ("身份证号：110101199001011234", "手机号：13800138000",
                 "voter id: ABC123456"):
        assert chaos_text_or_none(text, 512) is None
        assert chaos_evidence_or_none({"note": text}) is None
        assert chaos_error_text("failed " + text) == "Error: [redacted]"
    assert chaos_text_or_none("ok detail", 512) == "ok detail"


def test_hyphen_space_synonym_secret_refused():
    for text in ("magic-link abcdefgh12345678",
                 "magic link abcdefgh12345678",
                 "invite-code abcdefgh12345678"):
        assert chaos_text_or_none(text, 512) is None
        assert chaos_error_text("failed " + text) == "Error: [redacted]"
    assert chaos_text_or_none("password manager ok", 512)
    assert chaos_text_or_none("token count is 3", 512)


def test_evidence_key_second_identities_refused():
    assert chaos_evidence_or_none({"author": "a", "аuthor": "b"}) is None
    assert chaos_evidence_or_none({"author": "a", "4uthor": "b"}) is None
    assert chaos_evidence_or_none({"subject:alice": "x"}) is None
    assert chaos_evidence_or_none({"login:alice": "x"}) is None
    assert chaos_passed_evidence_or_none({"rows": 2}) == {"rows": 2}
    assert chaos_evidence_or_none({"author": "a"}) == {"author": "a"}


def test_history_duplicates_do_not_eat_cap():
    now = datetime.now(timezone.utc) - timedelta(hours=1)
    hist = [_report("%016x" % i, now - timedelta(hours=2))
            for i in range(1, 6)]
    hist += [_report("f" * 16, now) for _ in range(100)]
    ids = [row["drill_id"] for row in judged_chaos_history(hist)]
    assert ids == ["%016x" % i for i in range(1, 6)] + ["f" * 16]


def test_wrapped_status_and_tier_read_true():
    now = datetime.now(timezone.utc) - timedelta(hours=1)
    report = _report("a" * 16, now)
    wrapped = copy.deepcopy(report)
    wrapped["scenarios"][0]["status"] = "[passed]"
    wrapped["tier"] = "[ready]"
    judged = chaos_report_or_none(wrapped)
    assert judged is not None
    assert judged["scenarios"][0]["status"] == "passed"
    assert judged["tier"] == "ready"
    garbage = copy.deepcopy(report)
    garbage["scenarios"][0]["status"] = "unknown"
    assert chaos_report_or_none(garbage) is None
