"""registry-check-j guards: shadow/reserved/filler identity,
separator-split secret, verdict consistency, egress bracket port."""
from src.common.registry_value import (
    egress_disclosed_in_or_none, egress_host_or_none,
    egress_is_loopback, error_code_or_none,
    judged_model_registry_params, merge_verdict_or_none,
    registry_name_or_none, registry_text_or_none)

TOK = "a" * 24


def test_shadow_identity_canonical():
    assert registry_name_or_none("ａｄｍｉｎ") == "admin"
    assert error_code_or_none("ＥＲＲＯＲ") == "ERROR"
    assert registry_name_or_none("аdmin") is None  # cyrillic a
    assert registry_name_or_none("привет") == "привет"
    assert registry_name_or_none("café") == "café"
    assert registry_name_or_none(" " * 5000 + "alice") == "alice"


def test_reserved_and_no_substance():
    for bad in ("role:admin", "principal:alice", "human:alice",
                "ｒｏｌｅ：admin", "global_legacy",
                "__unassigned__", "!!!", "admin\u2800",
                "admin\u3164", "admin\ufffc"):
        assert registry_name_or_none(bad) is None, bad
    assert registry_name_or_none("★") == "★"
    assert registry_text_or_none("!!!") is None


def test_separator_split_secret():
    for bad in ("sk-|" + TOK, "sk-:" + TOK, "sk-/" + TOK):
        assert registry_name_or_none(bad) is None, bad
        assert registry_text_or_none("note " + bad) is None, bad
    assert registry_text_or_none("see docs/guide: intro") is not None


def test_verdict_consistency():
    dup_item = {"merged": [{"id_token": 1, "item_index": 0},
                           {"id_token": 2, "item_index": 0}],
                "by_provider": [], "by_status": [],
                "group_error_item": -1}
    assert merge_verdict_or_none(
        dup_item, id_tokens={1, 2}, label_tokens=set(),
        item_count=2) is None
    assert judged_model_registry_params(
        "merge", {"disk_mode": "list", "disk": [],
                  "deleted": [1, 1], "memory": [],
                  "items": []}) is None
    params = judged_model_registry_params(
        "find_capability",
        {"matches": [True] * 5, "entries": [],
         "min": {"kind": "finite", "value": -0.0}, "max": None})
    assert params["min"]["value"] == 0.0
    assert str(params["min"]["value"]) == "0.0"


def test_egress_bracket_port_and_disclosed_case():
    assert egress_host_or_none("[::1]:8080") == "::1"
    assert egress_is_loopback("[::1]:8080") is True
    assert egress_host_or_none("[::1]:99999") is None
    assert egress_disclosed_in_or_none(
        ["docs/A.md", "docs/a.md"]) == ("docs/A.md",)
