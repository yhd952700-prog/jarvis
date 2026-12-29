"""Executor-check-f residual guards (2026-12-28).

Probe-proven: spaced-token/wrapped second identities rode
executor/capability labels beside the bare name; shadow input
keys (4uthor/wrapped author) rode as two inputs and shadow/
sensitive keys rode judged output; wrapped/leet/dot status,
scope, plan and enum vocabulary read phantom (failed beside
success, parallel read sequential, encoded capability read
not-listed); wrapped/spaced/glued artifact segments and
criteria keys rode beside the bare spelling.  Prose, bare
email, read:docs, llama3:8b, cafe, token_count keep.
"""
import enum

from src.common import executor_value as ev


class _Status(enum.Enum):
    DONE = "completed"
    PEND = "pending"


def test_spaced_wrapped_second_identity_labels_refused():
    for bad in ("teacher account:alice", "lead human\u5bc6alice",
                "team nu11", "team gl0bal_legacy",
                "\u3010alice\u3011", "\u300aalice\u300b"):
        assert ev.executor_label_or_none(bad) is None, bad
        assert ev.capability_label_or_none(bad) is None, bad
    assert ev.label_list_or_empty(
        ["alice", "teacher account:alice", "\u3010alice\u3011",
         "team nu11"]) == ["alice"]
    for good in ("Alice Smith", "read:docs", "llama3:8b",
                 "caf\u00e9", "alice@example.com", "network_bus"):
        assert ev.executor_label_or_none(good) == good, good
    assert ev.capability_label_or_none("system.status") == "system.status"


def test_shadow_inputs_and_judged_output_keys():
    assert ev.inputs_or_none({"author": 1, "4uthor": 2}) is None
    assert ev.inputs_or_none(
        {"author": 1, "\u3010author\u3011": 2}) is None
    assert ev.inputs_or_none(
        {"teacher account:alice": 1}) is None
    assert ev.inputs_or_none({"token_count": 5}) == {"token_count": 5}
    assert ev.inputs_or_none(
        {"author": "alice@example.com"}) == {
            "author": "alice@example.com"}
    cleaned = ev.judged_output_or_empty(
        {"author": 1, "4uthor": 2, "bank_account": "123",
         "pin_code": "1234", "token_count": 5,
         "nested": {"magic_link": "x", "ok": 1}})
    assert cleaned == {"author": 1, "token_count": 5,
                       "nested": {"ok": 1}}


def test_wrapped_leet_vocab_reads_true_word():
    assert ev.reconcile_output_status(
        {"status": "\u3010failed\u3011"}, True)["status"] == "executed"
    assert ev.reconcile_output_status(
        {"status": "f41led"}, True)["status"] == "executed"
    assert ev.reconcile_output_status(
        {"status": "f.ailed"}, True)["status"] == "executed"
    assert ev.reconcile_output_status(
        {"status": "\u3010completed\u3011"}, False)["status"] == "failed"
    assert ev.reconcile_output_status(
        {"status": "compl3ted"}, False)["status"] == "failed"
    assert ev.reconcile_output_status(
        {"status": "custom"}, True)["status"] == "custom"
    assert ev.scope_or_none("\u3010L1\u3011") == "L1"
    assert ev.scope_or_none("L9") is None
    assert ev.plan_mode_or_default("\u3010parallel\u3011") == "parallel"
    assert ev.plan_mode_or_default("parall3l") == "parallel"
    assert ev.plan_mode_or_default("bogus") == "sequential"
    assert ev.enum_or_default(
        "\u3010completed\u3011", _Status, _Status.PEND) is _Status.DONE
    assert ev.enum_or_default(
        "compl3ted", _Status, _Status.PEND) is _Status.DONE
    assert ev.capability_in_list("n3twork_bus", ["network_bus"])
    assert ev.capability_in_list(
        "\u3010network_bus\u3011", ["network_bus"])
    assert not ev.capability_in_list("network_bus", ["file_write"])


def test_artifact_and_criteria_shadow_spellings():
    for bad in ("docs/\u3010alice\u3011.txt", "docs/team nu11.txt",
                "docs/magiclinkabc123.txt"):
        assert ev.artifact_path_or_none(bad) is None, bad
    assert ev.artifact_path_or_none("docs/guide.txt") == "docs/guide.txt"
    assert ev.artifact_path_or_none(
        "docs/password-manager.txt") == "docs/password-manager.txt"
    criteria = ev.criteria_or_empty(
        {"teacher account:alice": 1, "status": "ok"})
    assert "teacher account:alice" not in criteria
    assert criteria["status"] == "ok"
    assert len(criteria) == 2  # invalid row keeps, score not inflated
    wrapped = ev.criteria_or_empty({"\u3010status\u3011": "ok"})
    assert wrapped == {"status": "ok"}
