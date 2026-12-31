"""check a15: two-param Any first-arg faces fail closed on evil
dict/list/str subclasses (hooks must never crash judgement)."""
from collections import deque

import pytest

from src.common.anchor_value import read_jsonl_records
from src.common.computer_value import forbidden_keys
from src.common.crm_value import crm_dict_rows, crm_error_message
from src.common.desktop_value import (
    build_may_ship, judged_build_mode, judged_listener_rows)
from src.common.golden_value import golden_unwrap_error
from src.common.hotkey_value import env_flag
from src.common.knowledge_value import (
    judged_rag_connection, rag_connection_may_wire)
from src.common.mail_value import (
    judged_check_member_verdict, judged_validate_domains_verdict,
    mail_json_or_raise, mail_rows)
from src.common.notion_value import ntn_json_or_raise
from src.common.perception_value import verdict_or_raise
from src.common.planner_value import approval_view_or_none
from src.common.poll_value import clean_poll_report, clean_poll_result
from src.common.queue_value import fifo_is_head, fifo_issue, fifo_remove
from src.common.rbac_value import scope_within_ceiling
from src.common.roster_value import clean_registry_row
from src.common.salesforce_value import sf_dict_list, sf_error_message
from src.common.selfmod_value import approver_present
from src.common.snapshot_value import (
    bundle_size_matches, clean_export_meta)
from src.common.span_value import attribute_pair
from src.common.spend_value import spend_rows_or_raise
from src.common.telemetry_value import is_forbidden_module
from src.common.trash_value import judged_purge_due
from src.common.upgrade_value import (
    clean_backup_migration, clean_check_state, clean_commit_marker,
    clean_journal_data, clean_request)
from src.common.watch_value import watch_error_parts
from src.common.wordpress_value import wp_total_value
from src.common.zendesk_value import zendesk_rows


class EvilStr(str):
    def __new__(cls):
        return str.__new__(cls, "x")

    def __eq__(self, other):
        raise RuntimeError("evil-eq")

    def __hash__(self):
        raise RuntimeError("evil-hash")

    def __bool__(self):
        raise RuntimeError("evil-bool")

    __str__ = lambda s: (_ for _ in ()).throw(RuntimeError("evil-str"))


class EvilDict(dict):
    def __iter__(self):
        raise RuntimeError("evil-iter")

    def get(self, *a):
        raise RuntimeError("evil-get")

    def __getitem__(self, k):
        raise RuntimeError("evil-getitem")

    def __contains__(self, k):
        raise RuntimeError("evil-contains")

    def items(self):
        raise RuntimeError("evil-items")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("evil-iter")

    def __len__(self):
        raise RuntimeError("evil-len")


def test_evil_first_arg_fails_closed():
    ed, el, es = EvilDict(), EvilList(), EvilStr()
    with pytest.raises(ValueError):
        read_jsonl_records(es, "t")
    assert forbidden_keys(ed, frozenset({"api_key"})) == set()
    assert crm_dict_rows(ed, "k") == []
    assert crm_error_message(ed, "fb") == "fb"
    assert judged_build_mode(es, {}) is None
    assert build_may_ship(es, {}) is False
    assert judged_listener_rows(es, 8080) == ([], True)
    assert judged_listener_rows(el, 8080) == ([], True)
    assert golden_unwrap_error(ed, "d") == ("Error", "d", None)
    assert env_flag(ed, "A") is False
    assert judged_rag_connection(es, "splitter") is None
    assert rag_connection_may_wire(es, "splitter") is False
    assert judged_check_member_verdict(ed, "a@b.c") is None
    assert judged_validate_domains_verdict(ed, 3) is None
    with pytest.raises(ValueError):
        mail_json_or_raise(ed, "x")
    with pytest.raises(ValueError):
        mail_json_or_raise(el, "x")
    assert mail_rows(ed, "k") == []
    with pytest.raises(ValueError):
        ntn_json_or_raise(el, "x")
    with pytest.raises(ValueError):
        verdict_or_raise(ed, ("a",))
    assert approval_view_or_none(ed, 0.0) is None
    assert clean_poll_report(ed, ["a"]) is None
    assert clean_poll_result(ed, "j") is None
    assert fifo_is_head(el, object()) is False
    assert fifo_remove(ed, object()) is False
    assert fifo_remove(el, object()) is False
    assert scope_within_ceiling(es, "L2") is False
    assert clean_registry_row(ed, ["a"]) is None
    assert sf_dict_list(ed, "k") == []
    assert sf_error_message(ed, "fb") == "fb"
    assert approver_present(ed, "s") is False
    assert bundle_size_matches(ed, 1) is False
    assert clean_export_meta(ed, "bid")["backup_id"] in ("", "bid")
    assert attribute_pair(es, 1) == {}
    with pytest.raises(ValueError):
        spend_rows_or_raise(el, "rows")
    assert is_forbidden_module(es, ["x"]) is False
    assert judged_purge_due(ed, None) is False
    assert clean_backup_migration(ed, "s") is None
    assert clean_check_state(ed, "s") is None
    assert clean_commit_marker(ed, "s") is None
    assert clean_journal_data(ed, "s")["phase"] == "idle"
    assert clean_request(ed, "s") is None
    assert watch_error_parts(ed, "fb")["message"] == "fb"
    assert wp_total_value(ed, "k") == 0
    assert zendesk_rows(ed, "k") == []


def test_benign_faces_preserved():
    assert crm_dict_rows({"k": [{"a": 1}, 2]}, "k") == [{"a": 1}]
    assert crm_error_message({"message": " hi "}, "fb") == "hi"
    assert mail_rows({"k": [{"a": 1}]}, "k") == [{"a": 1}]
    assert mail_json_or_raise({"a": [1]}, "x") == {"a": [1]}
    assert ntn_json_or_raise([1, 2], "x") == [1, 2]
    queue = deque()
    ticket = fifo_issue(queue)
    assert fifo_is_head(queue, ticket) is True
    assert fifo_remove(queue, ticket) is True
    assert judged_listener_rows("", 8080) == ([], False)
    assert judged_listener_rows("x", 8080) == ([], True)
    assert judged_rag_connection("converter", "splitter") == "connect"
    assert env_flag({"A": "true"}, "A") is True
    assert forbidden_keys(
        {"api_key": 1}, frozenset({"api_key"})) == {"api_key"}
    assert scope_within_ceiling("L1", "L2") is True
    assert sf_error_message([{"message": "m"}], "fb") == "m"
    assert zendesk_rows({"k": [{"a": 1}]}, "k") == [{"a": 1}]
    assert wp_total_value({"k": "5"}, "k") == 5
