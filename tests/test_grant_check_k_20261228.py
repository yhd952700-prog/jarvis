"""Grant-check-k 2026-12-28: separator-namespace/ADS grant
identity, device-segment tool, garbage stricter decision,
bytearray declared operation, unbounded stored scans."""
import time

from src.common.grant_value import grant_id_or_none, grant_ids_or_none
from src.common.permission_value import (
    declared_operation_texts, evaluation_or_none, grants_or_empty,
    rules_or_empty, stricter_decision, tool_name_or_none)


def test_separator_namespace_and_ads_grant_identity_refused():
    for bad in ("agent.alice", "agent;alice", "agent@alice",
                "human.alice", "owner;alice", "system@alice",
                "alice:ads", "alice:$DATA", "pay%5finvoice",
                "alice%2ealice"):
        assert grant_id_or_none(bad) is None, bad
    assert grant_ids_or_none(["alice", "agent.alice"]) is None
    for good in ("alice", "agent-alice", "agent_alice",
                 "mary-ann", "llama3:8b", "café", "Alice Smith"):
        assert grant_id_or_none(good) == good, good


def test_device_segment_tool_refused():
    for bad in ("CON/search", "alice/CON", "a/COM1", "x/nul.txt"):
        assert tool_name_or_none(bad) is None, bad
    for good in ("search", "vault/entry", "mcp:search"):
        assert tool_name_or_none(good) == good, good


def test_garbage_stricter_decision_fails_closed():
    assert stricter_decision("garbage", "auto") == "deny"
    assert stricter_decision("auto", "garbage") == "deny"
    assert stricter_decision("garbage", "garbage") == "deny"
    assert stricter_decision("ask", "auto") == "ask"
    assert stricter_decision("auto", "deny") == "deny"


def test_bytearray_declared_operation_not_masked():
    assert declared_operation_texts(bytearray(b"payment")) == ["payment"]
    assert declared_operation_texts(memoryview(b"payment")) == ["payment"]
    assert declared_operation_texts([bytearray(b"payment")]) == ["payment"]
    assert declared_operation_texts(b"payment") == ["payment"]


def test_stored_scans_bounded_but_deny_survives():
    rules = {f"op{i}": "auto" for i in range(50000)}
    rules["payment"] = "deny"
    start = time.time()
    out = rules_or_empty(rules)
    assert out.get("payment") == "deny"
    assert time.time() - start < 5
    cats = {"file": ["read"]}
    grants = {f"cat{i}": {"read": "granted"} for i in range(50000)}
    grants["file"] = {"read": "granted"}
    start = time.time()
    out = grants_or_empty(grants, cats)
    assert out["file"]["read"] == "granted"
    assert time.time() - start < 5
    ev = {f"k{i}": 1 for i in range(50000)}
    ev["allowed"] = True
    assert evaluation_or_none(ev) is None
    assert evaluation_or_none({"allowed": True})["allowed"] is True
