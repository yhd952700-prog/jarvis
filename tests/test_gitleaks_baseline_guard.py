"""gitleaks audit guard: baseline fingerprint suppression judgement."""
from src.common.scan_value import (
    judged_leak_suppression,
    leak_finding_may_suppress,
)

FP = "cd5226711335c68be1e720b318b7bc3135a30eb2:cmd/rules/sidekiq.go:sidekiq-secret:23"


def test_exact_baseline_fingerprint_with_owner_approval_suppresses():
    assert judged_leak_suppression(FP, [FP], True, "baseline") == "suppress_baseline"
    assert leak_finding_may_suppress(FP, [FP], True, "baseline") is True


def test_new_finding_never_suppressed():
    other = "a" * 40 + ":src/app.py:generic-api-key:7"
    assert judged_leak_suppression(other, [FP], True, "baseline") == "report_new"
    assert leak_finding_may_suppress(other, [FP], True, "baseline") is False


def test_no_owner_approval_no_suppression():
    assert judged_leak_suppression(FP, [FP], False, "baseline") == "refuse_no_owner_approval"
    assert judged_leak_suppression(FP, [FP], "yes", "baseline") == "refuse_no_owner_approval"


def test_inline_allow_alone_never_suppresses():
    assert judged_leak_suppression(FP, [FP], True, "inline_allow") == "refuse_inline_allow"
    assert judged_leak_suppression(FP, [FP], True, "allowlist_path") == "refuse_blanket_allowlist"


def test_blanket_or_wildcard_baseline_entries_refused():
    for bad in ["*", "cmd/rules/*", "cmd/rules/sidekiq.go", ".*secret.*"]:
        assert judged_leak_suppression(FP, [bad], True, "baseline") is None


def test_garbage_reads_none_never_suppresses():
    for args in [(None, [FP], True, "baseline"), (FP, None, True, "baseline"),
                 ("not-a-fingerprint", [FP], True, "baseline"),
                 (FP, [FP], True, None), (123, [FP], True, "baseline"),
                 (FP, "baseline", True, "baseline")]:
        assert judged_leak_suppression(*args) is None
        assert leak_finding_may_suppress(*args) is False
