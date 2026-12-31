"""redteam-check-l: 机密残留/空间残留/前科复打 (2026-12-28).

Attacker shapes probed in /tmp first: negative-permission
declarations (cloud_allowed=false) and government markings
(CUI/FOUO/official-use-only) read non-sensitive and rerouted to
cloud; access/audience/marking keys were not sensitivity keys;
percent-encoded traversal segments rode rel_path/manifest.
"""
from src.common.router_value import (
    sensitivity_from_mapping, sensitivity_mark)
from src.common.space_value import manifest_or_none, rel_path_or_none


def test_negative_permission_declarations_stay_local():
    for meta in (
        {"cloud_allowed": False}, {"allow_cloud": False},
        {"external_allowed": False}, {"shareable": False},
        {"export_allowed": "false"}, {"cloud": "forbidden"},
        {"nested": {"cloudAllowed": False}},
    ):
        assert sensitivity_from_mapping(meta) is True, meta
    # Affirmative permission is not a sensitivity declaration.
    assert sensitivity_from_mapping({"cloud_allowed": True}) is False
    assert sensitivity_from_mapping({"shareable": True}) is False


def test_government_markings_and_access_keys_stay_local():
    for meta in (
        {"classification": "CUI"},
        {"classification": "controlled unclassified information"},
        {"classification": "for official use only"},
        {"classification": "FOUO"},
        {"access": "restricted"}, {"audience": "internal_only"},
        {"marking": "confidential"}, {"data_label": "confidential"},
        {"banner": "top secret"}, {"route": "local_only"},
    ):
        assert sensitivity_from_mapping(meta) is True, meta
    for mark in ("CUI", "FOUO", "official use only",
                 "controlled unclassified information"):
        assert sensitivity_mark(mark) is True, mark
    # Public/unclassified still read non-sensitive.
    assert sensitivity_from_mapping(
        {"classification": "unclassified"}) is False
    assert sensitivity_from_mapping({"access": "public"}) is False
    assert sensitivity_mark("public") is False


def test_percent_encoded_traversal_refused():
    for path in (
        "%2e%2e/etc/passwd", "a/%2e%2e/b", "..%2fetc/passwd",
        "a%5cb", "$HOME/secret", "${HOME}/secret",
        "%USERPROFILE%/secret",
    ):
        assert rel_path_or_none(path) is None, path
        assert manifest_or_none([path]) is None, path
    # Legitimate relative paths still pass.
    assert rel_path_or_none("data/café 报告.txt") is not None
    assert rel_path_or_none(".hidden/file.txt") is not None
    assert manifest_or_none(["a/b.txt", "c.txt"]) == ["a/b.txt", "c.txt"]


def test_prior_rounds_still_closed():
    # 前科复打: burial, eyes_only, do_not_share, CON space id.
    deep = cur = {}
    for _ in range(10):
        cur["x"] = {}
        cur = cur["x"]
    cur["classification"] = "confidential"
    assert sensitivity_from_mapping(deep) is True
    assert sensitivity_mark("eyes_only") is True
    assert sensitivity_from_mapping(
        {"classification": "do_not_share"}) is True
    assert rel_path_or_none("a/CON") is None
    assert rel_path_or_none("../etc/passwd") is None
