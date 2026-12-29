"""Executor-check-e residual guards (2026-12-28).

Probe-proven: injection-separator labels rode as second executor
identities; encoded scope/plan/enum vocabulary read phantom;
encoded capability read as not-listed (hard side effect
unjournalled); encoded/filler failed status contradicted a
success verdict; variant-slash/dot artifact traversal rode as
proof; encoded shadow input keys rode as two inputs; garbage
prefixes hid claimed artifacts and criteria; a huge int crashed
mismatch_detail; ancient stamps and pure-filler text read real.
"""
import enum
from datetime import datetime, timezone

from src.common import executor_value as ev


class _Status(enum.Enum):
    DONE = "completed"
    PEND = "pending"


def test_injection_labels_refuse_and_encoded_vocabulary_reads_true():
    for label in ("alice;bob", "alice|bob", "alice,bob",
                  "alice?bob", "alice#bob"):
        assert ev.executor_label_or_none(label) is None, label
    for label in ("AT&T", "llama3:8b", "read:docs", "mary-ann",
                  "café", "alice.bob", "a=b"):
        assert ev.executor_label_or_none(label) == label, label
    assert ev.scope_or_none("L&#49;") == "L1"
    assert ev.scope_or_none("%4c1") == "L1"
    assert ev.scope_or_none("=4c1") == "L1"
    assert ev.scope_or_none("Lㅤ1") == "L1"
    assert ev.scope_or_none("L9") is None
    assert ev.plan_mode_or_default("parall&#101;l") == "parallel"
    assert ev.plan_mode_or_default("parallㅤel") == "parallel"
    assert ev.plan_mode_or_default("bogus") == "sequential"
    assert ev.enum_or_default(
        "compl&#101;ted", _Status, _Status.PEND) is _Status.DONE
    assert ev.enum_or_default(
        "complㅤeted", _Status, _Status.PEND) is _Status.DONE
    assert ev.enum_or_default(
        "bogus", _Status, _Status.PEND) is _Status.PEND
    assert ev.capability_in_list(
        "network&#95;bus", ["network_bus"]) is True
    assert ev.capability_in_list(
        "networkㅤ_bus", ["network_bus"]) is True
    assert ev.capability_in_list(
        "network_bus", ["network_bus"]) is True
    assert ev.capability_in_list(
        "other_bus", ["network_bus"]) is False


def test_encoded_status_never_contradicts_verdict():
    for status in ("f&#97;iled", "fail=65d", "fㅤailed",
                   "failed。", "error;"):
        out = ev.reconcile_output_status({"status": status}, True)
        assert out["status"] == "executed", status
    for status in ("execut&#101;d", "executㅤed", "done。"):
        out = ev.reconcile_output_status({"status": status}, False)
        assert out["status"] == "failed", status
    out = ev.reconcile_output_status({"status": "partial"}, True)
    assert out["status"] == "partial"


def test_variant_artifact_traversal_refuses():
    for path in ("..⁄evil", "。。/evil", "..／evil",
                 "%252e%252e%252fevil", "alice&ampbob.txt",
                 "docs/..⁄secret.txt"):
        assert ev.artifact_path_or_none(path) is None, path
    for path in ("/tmp/café.txt", "报告/最终版.txt",
                 "docs/a=b.txt", "docs/100%.txt"):
        assert ev.artifact_path_or_none(path) == path, path


def test_encoded_shadow_input_keys_refuse():
    assert ev.inputs_or_none({"PATH": "a", "P&#65;TH": "b"}) is None
    assert ev.inputs_or_none({"PATH": "a", "=50ATH": "b"}) is None
    assert ev.inputs_or_none({"naㅤme": "a"}) is None
    assert ev.inputs_or_none({"name": "a", "count": 2}) == {
        "name": "a", "count": 2}


def test_garbage_prefix_never_hides_claim_or_criteria():
    big = {f"k{i}": i for i in range(10001)}
    big["written"] = "/nope/missing.txt"
    assert ev.claimed_artifact(big) == "/nope/missing.txt"
    big2 = {f"k{i}": i for i in range(10001)}
    big2["content"] = "hello"
    criteria = ev.criteria_or_empty(big2)
    assert criteria.get("content") == "hello"
    assert ev.label_list_or_empty([None] * 20000 + ["alice"]) == [
        "alice"]


def test_huge_int_ancient_stamp_and_pure_filler_fail_closed():
    detail = ev.mismatch_detail(10 ** 100000, 1)
    assert "mismatch" in detail and len(detail) < 200
    assert ev.datetime_or_none(
        datetime(1, 1, 1, tzinfo=timezone.utc)) is None
    assert ev.datetime_or_none(
        datetime(1999, 1, 1, tzinfo=timezone.utc)) is None
    now = datetime.now(timezone.utc)
    assert ev.datetime_or_none(now) == now
    assert ev.bounded_text_or_empty("ㅤㅤ") == ""
    assert ev.error_text_or_none("ㅤㅤ") is None
    assert ev.bounded_text_or_empty("中文结果 ✅") == "中文结果 ✅"
