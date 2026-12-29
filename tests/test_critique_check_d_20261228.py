"""Critique residual guards (critique-check-d 20261228).

Critique/score judged synonym/attribution namespace identity,
labelled text and sensitive metadata keys; residuals: tenant/
org/workspace namespace identity beside the bare name,
ownership metadata keys as a second Space verdict, and
leet/wrapped/trailing-punctuation shadow duplicates in
critique lists and the known-dimension set.
"""
import time

from src.common.score_value import (
    critique_fields_judged, critique_text_list_or_none,
    entry_fields_judged, feedback_id_or_none)


def test_tenant_org_namespace_identity_refuses():
    for ident in ("tenant:alice", "tenancy:alice",
                  "lessee:alice", "subtenant:alice",
                  "landlord:alice", "org:alice",
                  "organization:alice", "workspace:alice",
                  "department:alice", "division:alice",
                  "crew:alice", "branch:alice",
                  "teacher tenant:alice", "lead org:alice"):
        assert feedback_id_or_none(ident) is None, ident
        assert entry_fields_judged(
            ident, 1, "action", "x", {}, time.time(),
            {"action"}) is None, ident
    assert critique_fields_judged(
        0.5, [("accuracy", 0.5, "ok")], "s", [], [], [],
        {"accuracy", "tenant:accuracy"}) is None
    for ident in ("alice", "read:docs", "llama3:8b",
                  "alice@example.com", "Alice Smith", "café"):
        assert feedback_id_or_none(ident) == ident, ident


def test_ownership_metadata_keys_refuse():
    for key in ("tenant_id", "tenant_identifier",
                "current_tenant", "space_id", "company_id",
                "org_id", "workspace_id", "department_id",
                "owner_id", "account_id", "user_id",
                "租户", "空间", "公司", "组织", "账户",
                "所有者", "当前租户", "所属空间"):
        assert entry_fields_judged(
            "e1", 1, "action", "x", {key: "alice"},
            time.time(), {"action"}) is None, key
    ok = entry_fields_judged(
        "e1", 1, "action", "x",
        {"author": "alice", "token_count": 5, "note": "ok",
         "country_code": "HK"},
        time.time(), {"action"})
    assert ok is not None
    assert ok["metadata"]["author"] == "alice"


def test_shadow_duplicates_refuse():
    for pair in (["good", "g00d"], ["good", "【good】"],
                 ["good", "good。"], ["good", "good."],
                 ["clear", "c1ear"], ["clear", "cl3ar"],
                 ["strong", "5trong"],
                 ["well done", "well-done"]):
        assert critique_text_list_or_none(pair) is None, pair
    # Leet known dimension is a second dimension.
    assert critique_fields_judged(
        0.5, [("accuracy", 0.5, "ok")], "s", [], [], [],
        {"accuracy", "accur4cy"}) is None
    assert critique_fields_judged(
        0.5, [("accuracy", 0.5, "ok")], "s", [], [], [],
        {"accuracy", "4ccuracy"}) is None
    # Distinct verdicts and numeric tails keep.
    assert critique_text_list_or_none(
        ["good", "clear", "level 1", "level 2"]) == [
            "good", "clear", "level 1", "level 2"]
