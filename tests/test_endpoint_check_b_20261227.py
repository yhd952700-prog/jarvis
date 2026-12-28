"""Endpoint-check b 2026-12-27 guards.

Residual shadow/invisible/consistency shapes: empty-path and
empty-query-segment spellings were second subscription
identities, noncharacter/filler/Zl path bytes rode outward,
separator-split and percent-encoded secrets canonicalised
into plain secret endpoints, a WNS ?token= capability that
was not the last query parameter was falsely refused, the
push account had fullwidth/human:/NBSP shadow identities
beside the principal, and judged rows ran evil key hooks /
accepted shadow field keys. Judgement stays in notify_value.
"""
from __future__ import annotations

from src.common.notify_value import (
    canonical_push_endpoint_or_none,
    judged_push_row,
    judged_push_rows,
    push_account_or_none,
    push_endpoint_text_or_none,
    push_subscription_keys_or_none,
)

KEYS = {"p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU", "auth": "AQIDBAUGBwgJCgsMDQ4PEA"}  # nonzero 16-byte auth; all-zero refused (endpoint-check c)
SECRET = "sk-" + "A" * 40


def test_canonical_empty_path_and_query_segments_collapse():
    assert canonical_push_endpoint_or_none(
        "https://push.example.com") == "https://push.example.com/"
    assert canonical_push_endpoint_or_none(
        "https://push.example.com/") == "https://push.example.com/"
    for variant in (
            "https://push.example.com/x?y=1&",
            "https://push.example.com/x?&y=1",
            "https://push.example.com/x?y=1&&z=2"):
        expected = ("https://push.example.com/x?y=1&z=2"
                    if "z=2" in variant
                    else "https://push.example.com/x?y=1")
        assert canonical_push_endpoint_or_none(variant) == expected


def test_invisible_noncharacter_filler_endpoints_refused():
    for bad in (
            "https://push.example.com/\ufdd0",
            "https://push.example.com/\ufffe",
            "https://push.example.com/\u2800",
            "https://push.example.com/\u3164",
            "https://push.example.com/\u2028",
            "https://push.example.com/\ufe0f",
            "https://push.example.com/x\ufffc"):
        assert push_endpoint_text_or_none(bad) is None, repr(bad)
        assert canonical_push_endpoint_or_none(bad) is None, repr(bad)
    # Legitimate non-Latin path text keeps.
    assert canonical_push_endpoint_or_none(
        "https://push.example.com/café") is not None


def test_split_and_encoded_secret_refused_wns_token_kept():
    for bad in (
            "https://push.example.com/sk-|" + "A" * 40,
            "https://push.example.com/s.k.-" + "A" * 40,
            "https://push.example.com/%73%6b-" + "A" * 40,
            f"https://push.example.com/x?token=abc&next={SECRET}",
            f"https://push.example.com/x?next={SECRET}&token=abc"):
        assert canonical_push_endpoint_or_none(bad) is None, bad
    # WNS capability token is the endpoint itself, any position.
    assert canonical_push_endpoint_or_none(
        "https://push.example.com/x?token=abc123&b=1") is not None
    assert canonical_push_endpoint_or_none(
        "https://push.example.com/x?b=1&token=abc123") is not None


def test_push_account_one_principal_identity():
    assert push_account_or_none("alice") == "alice"
    assert push_account_or_none("ａｌｉｃｅ") == "alice"
    assert push_account_or_none("human:alice") == "alice"
    assert push_account_or_none("alice\u00a0smith") == "alice smith"
    assert push_account_or_none("alice  smith") == "alice smith"
    for bad in ("аlice", "!!!", "role:admin", "global_legacy",
                "__unassigned__", "principal:x"):
        assert push_account_or_none(bad) is None, bad
    assert push_account_or_none("café") == "café"
    assert push_account_or_none("Москва") == "Москва"


def test_judged_row_evil_and_shadow_keys_refused():
    ep = "https://push.example.com/x"
    good = {"account": "alice", "endpoint": ep, "keys": dict(KEYS)}
    assert judged_push_row(good)["account"] == "alice"

    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")

        def __hash__(self):
            return hash("account")

    assert judged_push_row(
        {EvilStr("account"): "alice", "endpoint": ep,
         "keys": dict(KEYS)}) is None
    shadow = dict(good)
    shadow["ａｃｃｏｕｎｔ"] = "mallory"
    assert judged_push_row(shadow) is None
    shadow_keys = dict(KEYS)
    shadow_keys["ｐ256dh"] = KEYS["p256dh"]
    assert push_subscription_keys_or_none(shadow_keys) is None
    assert judged_push_row(
        {"account": "alice", "endpoint": ep,
         "keys": shadow_keys}) is None
    # Fullwidth account row is the same subscription, one row.
    rows = [good, {"account": "ａｌｉｃｅ", "endpoint": ep,
                   "keys": dict(KEYS)}]
    assert len(judged_push_rows(rows)) == 1
