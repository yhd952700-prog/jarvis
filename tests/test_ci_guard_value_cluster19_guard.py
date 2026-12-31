"""ci-guard-value-cluster19: evil set/frozen/bytearray/complex/
date/time/delta/UUID subclasses and evil elements nested in
allowed/known containers must never crash judgement faces
(membership eq/hash/iter hooks); benign exact values keep."""
import datetime

import pytest


def _boom(*a, **k):
    raise RuntimeError("evil hook")


class EvilSet(set):
    __bool__ = __len__ = __iter__ = __contains__ = _boom
    __eq__ = __repr__ = __hash__ = _boom


class EvilFrozen(frozenset):
    __bool__ = __len__ = __iter__ = __contains__ = _boom
    __eq__ = __repr__ = __hash__ = _boom


class EvilDate(datetime.date):
    __bool__ = __eq__ = __repr__ = __hash__ = __lt__ = _boom


EVIL = EvilSet({1})
NESTED = [EvilSet({1})]


def test_evil_membership_faces_fail_closed():
    from src.common.audio_value import audio_action_or_raise
    from src.common.benchmark_value import method
    from src.common.catalog_value import shadow_known_key
    from src.common.compat_value import judged_action
    from src.common.diagnostics_value import safe_mapping
    from src.common.distill_value import category_or_none
    from src.common.eval_value import judged_metric_verdict
    from src.common.github_value import opt_text
    from src.common.gitlab_value import gitlab_state_value
    from src.common.invite_value import invite_row_field_or_none
    from src.common.json_codec import strict_object_pairs
    from src.common.lease_value import etcd_reply_or_none
    from src.common.lifecycle_value import kernels_verdict_or_none
    from src.common.manifest_value import wrapper_method
    from src.common.migration_value import backend_or_none, method_or_none
    from src.common.office_value import exact_text
    from src.common.quality_value import method_or_none as q_method
    from src.common.redaction import memoised_judgement
    from src.common.roster_value import clean_registry_row
    from src.common.runner_value import judged_runner_method
    from src.common.scan_value import benign_value
    from src.common.threshold_value import threshold_status_or_none
    from src.common.vision_value import allowed_formats_judged

    with pytest.raises(ValueError):
        audio_action_or_raise("play", (EvilFrozen({1}),))
    assert method("get", EVIL) is None
    assert wrapper_method("get", EVIL) is None
    assert q_method("get", EVIL) is None
    assert shadow_known_key("api_key", NESTED) is False
    assert judged_action("downgrade", EVIL) is None
    assert safe_mapping({"ok": True}, ["ok"], bool_fields=NESTED) == {"ok": True}
    assert category_or_none("summary", NESTED) is None
    assert category_or_none("x", {"a": EVIL}) is None
    assert judged_metric_verdict(0.5, 0.5, EVIL, "ok") is None
    with pytest.raises(ValueError):
        opt_text("x", "field", EvilDate(2026, 1, 1))
    assert gitlab_state_value("opened", EVIL) == ""
    assert invite_row_field_or_none("principal", NESTED) is None
    with pytest.raises(ValueError):
        strict_object_pairs(NESTED)
    assert etcd_reply_or_none({"kvs": []}, NESTED) == {"kvs": []}
    assert kernels_verdict_or_none(EVIL, "pause", {}, {}) is None
    assert kernels_verdict_or_none("entry", EVIL, {}, {}) is None
    assert backend_or_none("local", EVIL) is None
    assert method_or_none("get", EVIL) is None
    assert exact_text("hello", 10, multiline=EVIL) == "hello"
    assert memoised_judgement(EVIL, "x", lambda t: True) is True
    assert clean_registry_row({"name": "a"}, NESTED) == {}
    assert judged_runner_method("get", NESTED) is None
    assert benign_value("ok", NESTED) is False
    assert threshold_status_or_none("ok", EVIL) is None
    assert allowed_formats_judged(["PNG"], EVIL) == (frozenset(), ["PNG"])


def test_benign_exact_values_keep():
    from src.common.audio_value import audio_action_or_raise
    from src.common.catalog_value import shadow_known_key
    from src.common.compat_value import judged_action
    from src.common.diagnostics_value import safe_mapping
    from src.common.distill_value import category_or_none
    from src.common.eval_value import judged_metric_verdict
    from src.common.github_value import opt_text
    from src.common.gitlab_value import gitlab_state_value
    from src.common.invite_value import invite_row_field_or_none
    from src.common.json_codec import strict_object_pairs
    from src.common.lifecycle_value import kernels_verdict_or_none
    from src.common.migration_value import backend_or_none, method_or_none
    from src.common.office_value import exact_text
    from src.common.policy_value import exact_str_items, exact_str_member
    from src.common.quality_value import method_or_none as q_method
    from src.common.roster_value import clean_registry_row
    from src.common.runner_value import judged_runner_method
    from src.common.scan_value import benign_value
    from src.common.threshold_value import threshold_status_or_none
    from src.common.vision_value import allowed_formats_judged

    assert exact_str_member("a", ["a", 1]) is True
    assert exact_str_member("a", EVIL) is False
    assert exact_str_items(["a", 1, "b"]) == ("a", "b")
    assert audio_action_or_raise("play", ("play",)) == "play"
    assert q_method("get", {"get"}) == "get"
    assert shadow_known_key("api_key", ["api_key"]) is False
    assert judged_action("downgrade", {"downgrade"}) == "downgrade"
    assert safe_mapping({"ok": True}, ["ok"], bool_fields=["ok"]) == {"ok": True}
    assert category_or_none("summary", ["summary"]) == "summary"
    assert judged_metric_verdict(0.9, 0.5, "higher_is_better", "ok") == "pass"
    assert opt_text("x", "field", 10) == "x"
    assert gitlab_state_value("opened", {"opened"}) == "opened"
    assert invite_row_field_or_none("principal", ["principal"]) == "principal"
    assert strict_object_pairs([("a", 1)]) == {"a": 1}
    assert kernels_verdict_or_none(
        "entry", "pause", {"entry_present": True},
        {"outcome": "probe_reason"}) == {"outcome": "probe_reason"}
    assert backend_or_none("local", {"local"}) == "local"
    assert method_or_none("get", {"get"}) == "get"
    assert exact_text("hello", 10) == "hello"
    assert clean_registry_row({"name": "a"}, ["name"]) == {"name": "a"}
    assert judged_runner_method("get", ["get"]) == "get"
    assert benign_value("ok", {"ok"}) is True
    assert threshold_status_or_none("ok", {"ok"}) == "ok"
    assert allowed_formats_judged(["PNG"], {"PNG"}) == (frozenset({"PNG"}), [])
