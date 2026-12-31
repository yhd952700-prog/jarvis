"""spend-check-c guards: shadow spend identity / secret display
text / shadow-digit & negative/inf money / evil hooks."""
from src.common.spend_value import (
    judged_spend_key, key_limit_verdict_or_none,
    spend_bucket_or_none, spend_cost_fact, spend_error_fact_message,
    spend_id_or_none, spend_model_rows_or_none, spend_money_or_none,
    spend_text_or_none, spend_tokens_or_none, spend_view_or_empty)

SECRET = "sk-" + "a" * 24
SPLIT = "s.k-" + "a" * 24


def test_spend_id_shadow_identity_refused():
    for bad in ("agent:alice", "human:alice", "principal:alice",
                "alice:ads", "alice::$DATA", "%61lice",
                "alice%3aads", "CON", "con.txt", "\ue000alice",
                "\u0301alice", SECRET, SPLIT, "../alice",
                "a/../b", "alice.", ".alice"):
        assert spend_id_or_none(bad) is None, bad
    assert spend_id_or_none("llama3:8b") == "llama3:8b"
    assert spend_id_or_none("openai/gpt-4") == "openai/gpt-4"
    assert spend_id_or_none("café") == "café"
    assert spend_id_or_none("中文模型") == "中文模型"
    assert spend_id_or_none("console") == "console"
    assert spend_id_or_none("ＡＬＩＣＥ") == "ALICE"


def test_display_text_secret_shadow_refused():
    class EvilStr(str):
        def __eq__(self, other):
            return True
        def __hash__(self):
            return hash("x")
    for bad in (SECRET, SPLIT, "\ue000x", "\u202ex", "\u0301x"):
        assert judged_spend_key(bad) == "", bad
        assert spend_text_or_none(bad) is None, bad
    assert judged_spend_key(EvilStr("x")) == ""
    assert judged_spend_key("café") == "café"
    assert spend_text_or_none("docs/guide: intro") == \
        "docs/guide: intro"


def test_money_tokens_shadow_digits_and_bucket_signs():
    for bad in ("５", "٥", "-５"):
        assert spend_money_or_none(bad) is None, bad
        assert spend_tokens_or_none(bad) is None, bad
    assert spend_tokens_or_none("007") is None
    assert spend_tokens_or_none("-5") == -5  # delta keeps
    assert spend_money_or_none("-0.0") == 0.0
    assert str(spend_money_or_none("-0.0")) == "0.0"
    base = {"calls": 1, "tokens_in": "5", "tokens_out": "5",
            "cost_known_part": "5", "unpriced_rows": 0,
            "cost_complete": True, "cost": "5"}
    assert spend_bucket_or_none(base)["cost"] == 5.0
    for patch in ({"tokens_in": "-5"}, {"cost": "-5",
                   "cost_known_part": "-5"},
                  {"cost": "1e999", "cost_known_part": "1e999"},
                  {"cost": "inf", "cost_known_part": "inf"}):
        assert spend_bucket_or_none({**base, **patch}) is None, patch
    row = {**base, "index": 0, "pricing_status": "priced"}
    for share in ("-50", "inf", "150"):
        assert spend_model_rows_or_none(
            [{**row, "share_pct": share}], ["m"]) is None, share
    assert spend_model_rows_or_none(
        [{**row, "share_pct": "50"}], ["m"])[0][2] == 50.0


def test_evil_hooks_never_crash_or_forge():
    class EvilInt(int):
        def __le__(self, other):
            raise RuntimeError("hook")
    class EvilStr(str):
        def __eq__(self, other):
            return True
        def __hash__(self):
            return hash("allow")
    class EvilExc(Exception):
        def __str__(self):
            raise RuntimeError("hook")
    assert spend_view_or_empty(
        {"cost": 1, "calls": EvilInt(5)})["calls"] == 0
    facts = {"status": "active", "allowed_models": [],
             "model": "", "spend_cap": None}
    assert key_limit_verdict_or_none(
        {"status": EvilStr("zzz")}, facts, 1) is None
    assert spend_error_fact_message(EvilExc()) == \
        "conversion failed"


def test_cost_fact_negative_zero_normalized():
    ok, cost = spend_cost_fact(-0.0)
    assert ok and str(cost) == "0.0"
