"""check a43: remaining loose bool flags exact-bool only.

a41/a42 enumerated allow_*/permission/restriction flags by name;
the rest of the bool-flag family still judged by truthiness:
descriptive/keep_unknown/keep_sentinel/secret_context/slash/
channel/display/bare_email/stored/allow_bare/allow_list garbage
truthy granted the permissive face, and content_scan/capped/
strict_condition/clean/labelled/copies/reserved/namespace/edge/
shape/joiner/single_line/variation/identity garbage falsy lifted
the restriction. Only exact True grants a permission; only exact
False lifts a restriction.
"""
import pathlib

import pytest

from src.common.archive_value import _namespace_leet_labelled
from src.common.auth_value import _canonical_label, api_key_scopes_or_none
from src.common.backup_value import judged_json_object
from src.common.cost_value import cost_label_or_none
from src.common.enterprise_value import ent_mail_host
from src.common.evaluator_value import _identity_refused
from src.common.event_value import event_label
from src.common.export_value import judged_rows
from src.common.failover_value import _unsafe_text
from src.common.identity_value import _identity_shape_bad
from src.common.key_value import _exact_text, _invisible_shadow
from src.common.license_value import judged_licence_payload
from src.common.metrics_value import _invisible as _metrics_invisible
from src.common.permission_value import _alias_identity
from src.common.planner_value import _judged_label_text
from src.common.profile_value import _identity_shape_refused
from src.common.rbac_value import attr_value_or_none
from src.common.registry_value import _identity_text
from src.common.restore_value import _invisible as _restore_invisible
from src.common.routine_value import judged_e6_dict
from src.common.session_value import _judged_json_copy
from src.common.shell_value import string_list_or_none
from src.common.slack_value import _identity_or_raise
from src.common.space_value import _label_shadow
from src.common.supervisor_value import clean_multiplier
from src.common.token_value import _pii_shaped, _single_line
from src.common.workflow_value import _clean_enum, _judged_label

TRUTHY = ["false", "true", 1, [1], {"x": 1}, 1.5, b"x"]
FALSY = [0, "", [], {}, None, 0.0]


def test_garbage_permission_flag_grants_nothing():
    payload = {"licensee": "acme", "edition": "pro", "nonce": "n1",
               "signature": "QUJD", "issued_at": "2026-01-02",
               "expires_at": "2026-01-01", "features": []}
    for g in TRUTHY:
        assert judged_licence_payload(
            payload, allow_expired_before_issue=g) is None
        assert _judged_label_text("global_legacy",
                                  keep_sentinel=g) is None
        assert _restore_invisible("a\ufe0f", allow_vs=g) is True
        assert _judged_label("alice;bob", descriptive=g) is None
        item = {"status": "bogus"}
        _clean_enum(item, "status", ("ok",), keep_unknown=g)
        assert item == {"status": ""}
        assert event_label("alice;bob", descriptive=g) is None
        assert _judged_json_copy("password: hunter2example", 0,
                                 [100, 100000], g) != \
            "password: hunter2example"
        assert _alias_identity("a/b", slash=g) is True
        with pytest.raises(ValueError):
            _identity_or_raise("#general", "channel", channel=g)
        assert _label_shadow("acme\u2013corp", display=g) is True
        assert _pii_shaped("alice@example.com", bare_email=g) is True
        assert _single_line("alice;bob", 128, display=g) is None
        assert api_key_scopes_or_none(None, {"read"}, stored=g) is None
        assert string_list_or_none("x", allow_bare=g) is None
        assert attr_value_or_none([1, 2], allow_list=g) is None


def test_garbage_falsy_does_not_lift_restriction():
    for g in FALSY:
        assert judged_json_object({"api_key": "x"},
                                  _content_scan=g) is None
        assert clean_multiplier(9999.0, capped=g) is None
        assert judged_e6_dict({"condition": "whenever"},
                              strict_condition=g) is None
        rows = judged_rows([{"api_key": "secretvalue123"}], "x",
                           clean=g)
        assert rows != [{"api_key": "secretvalue123"}]
        with pytest.raises(ValueError):
            ent_mail_host("", required=g)
        assert _namespace_leet_labelled(
            "bank_account-12345678", labelled=g) is True
        assert _identity_refused("null", reserved=g) is True
        assert _identity_shape_bad("system:alice",
                                   namespace=g) is True
        assert _identity_shape_refused("[alice]", edge=g)
        assert _identity_text("[alice]", 128, shape=g) is None
        assert _invisible_shadow("a\u200cb", joiner=g)
        assert _exact_text("a\nb", 128, single_line=g) is None
        assert _metrics_invisible("\ufe0f", variation=g) is True
        assert _canonical_label("agent:alice", 128, identity=g) is None
        assert cost_label_or_none("agent:alice", 128,
                                  identity=g) is None
        assert _unsafe_text("a\ufe0f", identity=g) is True
        assert string_list_or_none("x", allow_bare=g) is None
        assert attr_value_or_none([1, 2], allow_list=g) is None


def test_exact_bool_still_works_and_census_floor():
    assert _judged_label_text("global_legacy",
                              keep_sentinel=True) == "global_legacy"
    assert _judged_label("alice;bob", descriptive=True) == "alice;bob"
    assert event_label("alice;bob", descriptive=True) == "alice;bob"
    assert _identity_or_raise("#general", "channel",
                              channel=True) == "#general"
    assert api_key_scopes_or_none(None, {"read"}, stored=True) == []
    assert string_list_or_none("x") == ["x"]
    assert string_list_or_none("x", allow_bare=False) is None
    assert attr_value_or_none([1, 2]) == [1, 2]
    assert attr_value_or_none([1, 2], allow_list=False) is None
    assert judged_json_object({"api_key": "x"},
                              _content_scan=False) == {"api_key": "x"}
    assert clean_multiplier(9999.0, capped=False) == 9999.0
    assert judged_e6_dict({"condition": "whenever"},
                          strict_condition=False) == {
                              "condition": "whenever"}
    assert ent_mail_host("", required=False) == ""
    assert _canonical_label("agent:alice", 128,
                            identity=False) == "agent:alice"
    root = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
    sites = 0
    for name in ("archive_value.py", "auth_value.py",
                 "backup_value.py", "cost_value.py",
                 "credential_value.py", "enterprise_value.py",
                 "evaluator_value.py", "event_value.py",
                 "export_value.py", "failover_value.py",
                 "identity_value.py", "key_value.py",
                 "license_value.py", "metrics_value.py",
                 "permission_value.py", "planner_value.py",
                 "profile_value.py", "rbac_value.py",
                 "registry_value.py", "restore_value.py",
                 "routine_value.py", "session_value.py",
                 "shell_value.py", "slack_value.py", "space_value.py",
                 "supervisor_value.py", "token_value.py",
                 "vault_value.py", "workflow_value.py"):
        text = (root / name).read_text()
        sites += sum(text.count(p) for p in (
            "allow_expired_before_issue is not True",
            "keep_sentinel is True", "allow_vs is not True",
            "descriptive is not True", "keep_unknown is True",
            "secret_context is not True", "gated is True",
            "variation is not False", "slash is not True",
            "channel is True", "display is not True",
            "bare_email is True", "stored is True",
            "stored is not True", "identity is True",
            "identity is not False", "allow_bare is not True",
            "allow_list is True", "_content_scan is not False",
            "_content_scan is False", "content_scan is not False",
            "capped is not False", "strict_condition is not False",
            "clean is not False", "required=required is not False",
            "labelled is not False", "copies is not False",
            "reserved is not False", "namespace is not False",
            "edge is not False", "shape is not False",
            "joiner is not False", "single_line is not False"))
    assert sites >= 41
