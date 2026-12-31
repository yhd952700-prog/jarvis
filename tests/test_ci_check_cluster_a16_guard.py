"""check a16: two-param Any second-arg faces fail closed on evil
dict/list/str/int subclasses (hooks must never crash judgement)."""
import pytest

from src.common.aggregate_value import judged_aggregate_method
from src.common.alert_value import alert_tag
from src.common.audit_value import (
    event_kwargs_or_none, judged_envelope_fields,
    trail_details_or_none)
from src.common.billing_value import (
    metering_shadow_fields, reconcile_metering_cap)
from src.common.chunk_value import sanitized_chunk_index
from src.common.chunking_value import chunking_error_parts
from src.common.dashboard_value import fields_or_none
from src.common.desktop_value import (
    judged_renderer_hardening, renderer_may_load)
from src.common.github_value import choice, names, nested_text
from src.common.gitlab_value import gitlab_choice_or_raise
from src.common.history_value import (
    components_clean, components_or_none)
from src.common.lease_value import etcd_reply_or_none
from src.common.microsoft_value import ms_link_text
from src.common.note_value import judged_vault_file_write
from src.common.oauth_value import known_fields_or_none
from src.common.outcome_value import judged_outcome_close
from src.common.pitch_value import transposed_pitch_or_none
from src.common.planner_value import (
    emit_facts_or_none, plan_payload_tasks_or_none)
from src.common.poll_value import clean_poll_result
from src.common.publish_value import pub_extra
from src.common.quality_value import employee_ids
from src.common.rbac_value import abac_compare, condition_holds
from src.common.roster_value import clean_registry_row
from src.common.salesforce_value import (
    sf_picklist_values, sf_sobject_fields, sf_user_fields)
from src.common.sandbox_value import sandbox_may_resume
from src.common.timbre_value import cloud_voice_or_default
from src.common.trello_value import trello_choice_or_raise
from src.common.vector_value import (
    judged_payload_filter, payload_filter_may_search)
from src.common.budget_value import shadow_fields_or_none
from src.common.pagerduty_value import pagerduty_choice_or_raise
from src.common.upload_value import upload_error_parts


def _boom(name):
    def hook(self, *args, **kwargs):
        raise RuntimeError(name)
    return hook


class EvilDict(dict):
    __bool__ = _boom("evil-bool")
    __eq__ = _boom("evil-eq")
    __iter__ = _boom("evil-iter")
    __len__ = _boom("evil-len")
    items = _boom("evil-items")
    get = _boom("evil-get")
    keys = _boom("evil-keys")
    __contains__ = _boom("evil-contains")
    __getitem__ = _boom("evil-getitem")


class EvilList(list):
    __bool__ = _boom("evil-bool")
    __eq__ = _boom("evil-eq")
    __iter__ = _boom("evil-iter")
    __len__ = _boom("evil-len")
    __contains__ = _boom("evil-contains")


class EvilStr(str):
    def __new__(cls, value="x"):
        return str.__new__(cls, value)

    __bool__ = _boom("evil-bool")
    __eq__ = _boom("evil-eq")
    __hash__ = _boom("evil-hash")
    __iter__ = _boom("evil-iter")
    __len__ = _boom("evil-len")
    lower = _boom("evil-lower")
    strip = _boom("evil-strip")
    __contains__ = _boom("evil-contains")


class EvilInt(int):
    __bool__ = _boom("evil-bool")
    __eq__ = _boom("evil-eq")
    __hash__ = _boom("evil-hash")
    __str__ = _boom("evil-str")
    __repr__ = _boom("evil-repr")


EVILS = [EvilDict(), EvilList(), EvilStr(), EvilInt(1)]


def test_second_arg_evil_fails_closed():
    for evil in EVILS:
        assert judged_aggregate_method("sum", evil) is None
        assert event_kwargs_or_none({"a": 1}, evil) is None
        assert judged_envelope_fields({"ok": True}, evil) is None
        assert trail_details_or_none({"a": 1}, evil) is None
        assert metering_shadow_fields({"capped": True}, evil) is None
        assert shadow_fields_or_none({"a": 1}, evil) is None
        assert fields_or_none({"a": 1}, evil) is None
        assert components_clean({"db": "ok"}, evil) == {}
        assert components_or_none({"db": "ok"}, evil) is None
        assert etcd_reply_or_none({"kvs": []}, evil) in (None, {"kvs": []})
        assert known_fields_or_none({"a": 1}, evil) is None
        assert plan_payload_tasks_or_none(
            {"tasks": [1]}, evil, "s1") is None
        assert pub_extra({"title": "T"}, evil) == {}
        assert clean_registry_row({"name": "n"}, evil) is None
        view = reconcile_metering_cap(False, evil, 10.0, 5.0,
                                      True, [])
        assert view["warning"] is False
        assert judged_renderer_hardening({}, evil) is None
        assert renderer_may_load({}, evil) is False
        assert judged_vault_file_write(
            True, evil, "ok", True, True, "write", True, True,
            "local", True) is None
        assert sandbox_may_resume({}, evil) is False
        assert payload_filter_may_search({}, evil) is False
        assert judged_payload_filter({}, evil) is None
        assert abac_compare(5, evil, 3) is False
        assert condition_holds(5, evil, 3) is False
        with pytest.raises(ValueError):
            choice("a", evil, "thing")
        with pytest.raises(ValueError):
            gitlab_choice_or_raise("a", evil, "thing")
        with pytest.raises(ValueError):
            pagerduty_choice_or_raise("a", evil, "thing")
        with pytest.raises(ValueError):
            trello_choice_or_raise("a", evil, "thing")
    assert names({"k": []}, EvilStr(), "n") == []
    assert nested_text({"k": {}}, EvilStr(), "f") == ""
    assert sanitized_chunk_index("c#2", EvilDict()) == 2
    assert emit_facts_or_none({}, EvilDict()) is None
    assert alert_tag("pre-", EvilStr()) == "pre"
    assert ms_link_text("loc", EvilStr()) == "loc"
    assert judged_outcome_close(
        "w1", EvilStr(), "def", "ev", "done") is None
    assert transposed_pitch_or_none(60, EvilInt(2)) is None
    assert clean_poll_result({"status": "x"}, EvilStr())[
        "job_id"] is None
    assert employee_ids("a", EvilStr()) == ["a"]
    with pytest.raises(ValueError):
        sf_picklist_values([], EvilStr())
    assert sf_sobject_fields({"Id": "1"}, EvilStr())[
        "object_type"] == ""
    assert sf_user_fields("1", EvilDict())["username"] == ""
    assert cloud_voice_or_default("alloy", EvilStr()) == "alloy"
    parts = chunking_error_parts(None, EvilInt(1))
    assert parts["message"] in (
        "model failure core refused", "EvilInt core refused")
    parts = upload_error_parts(None, EvilStr())
    assert parts["message"] in (
        "model failure core refused", "EvilStr core refused")


def test_second_arg_benign_preserved():
    assert judged_aggregate_method("sum", ("sum", "avg")) == "sum"
    assert event_kwargs_or_none({"a": 1}, ("a",)) == {"a": 1}
    assert judged_envelope_fields(
        {"ok": True}, ("ok", "result")) == {"ok": True}
    assert trail_details_or_none({"a": 1}, ("b",)) == {"a": 1}
    assert metering_shadow_fields(
        {"capped": True}, ("capped",)) == {"capped": True}
    view = reconcile_metering_cap(False, False, 10.0, 9.0,
                                  True, ["m"])
    assert view["warning"] is True
    assert view["cost_complete"] is False
    assert chunking_error_parts(None, "chunking")["message"] \
        == "chunking core refused"
    assert choice("a", ("a", "b"), "thing") == "a"
    assert names({"k": [{"n": "x"}]}, "k", "n") == ["x"]
    assert nested_text({"k": {"f": "v"}}, "k", "f") == "v"
    assert components_clean({"db": "ok"}, ("ok",)) == {"db": "ok"}
    assert components_or_none({"db": "ok"}, ("ok",)) == {"db": "ok"}
    assert etcd_reply_or_none({"kvs": []}, ("id",)) == {"kvs": []}
    assert known_fields_or_none(
        {"access_token": "t"}, ("access_token",)) \
        == {"access_token": "t"}
    assert judged_outcome_close(
        "w1", "v1", "def", "ev", "done") == "close"
    assert plan_payload_tasks_or_none(
        {"tasks": [1]}, ("space_id",), "s1") == [1]
    assert pub_extra({"title": "T"}, ("title",)) == {"title": "T"}
    assert employee_ids("a", ["b", "a"]) == ["a", "b"]
    assert abac_compare(5, "gt", 3) is True
    assert condition_holds(5, "gt", 3) is True
    assert clean_registry_row(
        {"name": "n", "test_count": 3},
        ("name", "test_count")) == {"name": "n", "test_count": 3}
    assert alert_tag("pre-", "ident") == "pre-ident"
    assert judged_payload_filter(
        {"must": [{"key": "space_id", "match": "s1"}]}, "s1") \
        == {"must": [{"key": "space_id", "match": "s1"}]}
