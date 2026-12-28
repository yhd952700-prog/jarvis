"""Usage residual identity/case-shadow guards (usage-check-f).

Namespace/reserved/Windows/ADS/percent-encoded spellings posed
as model/Space/id/gate/metric identities beside the bare one
while principal/catalog faces already refused them; split
secrets with @/# separators and PUA/unassigned/leading-mark
glyphs rode labels and summary text; case-shadow duplicates
carried two price/aggregate/summary/gate/eval rows each.
Generic labels keep merchant/category spellings (CON/null).
"""
from src.common.usage_value import (
    price_table_or_none, usage_aggregates_or_none,
    usage_id_set_or_none, usage_label_or_none,
    usage_llm_eval_view_or_none, usage_model_or_none,
    usage_space_or_none, usage_spend_gate_view_or_none,
    usage_summary_view_or_none)

TOK = "A" * 24
BAD_ID = ["agent:alice", "bot:alice", "space:acme", "owner:alice",
          "system:alice", "company:acme", "user:alice",
          "admin:alice", "session:abc", "device:abc",
          "team:alpha", "agent/alice", "human/alice",
          "agent.alice", "agent;alice", "agent@alice",
          "null", "none", "undefined", "n/a", "CON",
          "con.txt", "nul", "COM1", "lpt9.log", "aux",
          "progra~1", "alice.", "alice:ads", "alice::$DATA",
          "alice%3aads", "%61lice", "alice%20bob",
          "pay%5finvoice", "../alice", "a/../b"]


def test_identity_faces_refuse_second_spellings():
    for bad in BAD_ID:
        assert usage_model_or_none(bad) is None, bad
        assert usage_space_or_none(bad) is None, bad
        assert usage_id_set_or_none([bad]) == [], bad
    for good in ("openai/gpt-4", "llama3:8b", "read:docs",
                 "console", "auxiliary", "mary-ann", "café",
                 "中文", "100% coverage", "agent@alice.example",
                 "docs/guide: intro", "gpt-4.1"):
        assert usage_model_or_none(good) == good, good
    assert usage_space_or_none("global") == ""
    assert usage_space_or_none("") == ""
    # Generic label face keeps merchant/category spellings.
    assert usage_label_or_none("CON", 200) == "CON"
    assert usage_label_or_none("null", 200) == "null"


def test_split_secret_and_shadow_glyphs_refused():
    for bad in ("s@k-" + TOK, "sk#-" + TOK, "ghp/." + "A" * 36,
                "\u0301alice", "\ue000alice", "\u0378alice",
                "alice\u20d0"):
        assert usage_label_or_none(bad, 512) is None, repr(bad)
    assert usage_label_or_none("café", 512) == "café"
    view = {"calls": 0, "tokens_in": 0, "tokens_out": 0,
            "cost": 0, "cost_complete": True,
            "unknown_models": [], "by_model": [],
            "cost_message": "s@k-" + TOK}
    assert usage_summary_view_or_none(view) is None
    view["cost_message"] = "\ue000note"
    assert usage_summary_view_or_none(view) is None
    view["cost_message"] = "docs/guide: intro"
    assert usage_summary_view_or_none(view) is not None


def _row(model):
    return {"model": model, "tokens_in": 1, "tokens_out": 1,
            "tokens_cache_read": 0, "tokens_cache_write": 0,
            "total_tokens": 2, "cost": 1,
            "pricing_status": "priced", "message": ""}


def test_case_shadow_duplicates_one_identity():
    assert usage_id_set_or_none(
        ["alice", "ALICE", "ａｌｉｃｅ"]) == ["alice"]
    assert price_table_or_none({"GPT-4": 1, "gpt-4": 2}) is None
    assert usage_aggregates_or_none(
        {"GPT-4": {}, "gpt-4": {}}) is None
    view = {"calls": 2, "tokens_in": 2, "tokens_out": 2,
            "cost": 2, "cost_complete": True,
            "unknown_models": [],
            "by_model": [_row("GPT-4"), _row("gpt-4")]}
    assert usage_summary_view_or_none(view) is None
    gate = {"employees": [
        {"employee": "Alice", "state": "ok", "warnings": [],
         "violations": []},
        {"employee": "ALICE", "state": "ok", "warnings": [],
         "violations": []}], "tasks": []}
    assert usage_spend_gate_view_or_none(gate) is None
    gate = {"employees": [], "tasks": [],
            "suggested_limits": {"Daily": 1, "daily": 2}}
    assert usage_spend_gate_view_or_none(gate) is None
    ev = {"engine": "opik-local", "total": 2, "space_id": None,
          "by_metric": [
              {"metric": "Score", "count": 1, "avg": 1,
               "min": 1, "max": 1},
              {"metric": "score", "count": 1, "avg": 1,
               "min": 1, "max": 1}]}
    assert usage_llm_eval_view_or_none(ev) is None


def test_gate_and_eval_identity_faces():
    gate = {"employees": [
        {"employee": "agent:alice", "state": "ok",
         "warnings": [], "violations": []}], "tasks": []}
    assert usage_spend_gate_view_or_none(gate) is None
    gate = {"employees": [], "tasks": [
        {"task_id": "CON", "state": "ok", "warnings": [],
         "violations": []}]}
    assert usage_spend_gate_view_or_none(gate) is None
    ev = {"engine": "opik-local", "total": 1, "space_id": None,
          "by_metric": [{"metric": "agent:score", "count": 1,
                         "avg": 1, "min": 1, "max": 1}]}
    assert usage_llm_eval_view_or_none(ev) is None
