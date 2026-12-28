"""credential-check-e 20261228: shadow/reserved identity, shadow
duplicate keys (incl. shadow password leak), -0.0, Windows alias dir."""
import math

from src.common.credential_value import (
    auto_login_payload_or_none, clean_credential_record, data_dir_or_none,
    json_object_no_dup_or_none, permissions_or_empty, plain_body_or_empty,
    principal_or_empty, vault_name_or_empty)


def test_fullwidth_one_identity():
    assert principal_or_empty("\uff41lice") == "alice"
    assert vault_name_or_empty("\uff41pi-key") == "api-key"
    assert permissions_or_empty(["read", "\uff52ead"]) == ["read"]


def test_reserved_homoglyph_punct_refused():
    for bad in ("null", "none", "undefined", "n/a", "global_legacy",
                "role:admin", "principal:alice", "__unassigned__",
                "\uff4eull", "\u0430lice", "!!!", "---"):
        assert principal_or_empty(bad) == "", bad
    assert principal_or_empty("café") == "café"
    assert principal_or_empty("中文名") == "中文名"
    assert vault_name_or_empty("my key!") == "my key!"


def test_shadow_password_stripped_and_dup_rejected():
    rec = clean_credential_record(
        {"name": "x", "\uff50assword": "fake-secret-1"})
    assert rec == {"name": "x"}
    assert clean_credential_record({"a": 1, "\uff41": 2}) is None
    assert auto_login_payload_or_none(
        {"version": 1, "principal": "alice", "secret": "fake-secret-1",
         "\uff50rincipal": "mallory"}, 1) is None


def test_plain_and_json_shadow_dup_and_neg_zero():
    assert plain_body_or_empty({"a": 1, "\uff41": 2}) == {}
    body = plain_body_or_empty({"z": -0.0})
    assert body["z"] == 0.0 and math.copysign(1.0, body["z"]) > 0
    assert json_object_no_dup_or_none('{"a":1,"\uff41":2}') is None
    parsed = json_object_no_dup_or_none('{"z":-0.0}')
    assert math.copysign(1.0, parsed["z"]) > 0


def test_data_dir_windows_alias_refused():
    assert data_dir_or_none("CON") is None
    assert data_dir_or_none("con.txt") is None
    assert data_dir_or_none("/tmp/ok") == "/tmp/ok"
