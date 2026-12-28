"""dashboard-check-c guard: shadow/invisible/consistency residual."""
import pytest

from src.common import dashboard_value as dv

SECRET = "sk-" + "a" * 40


def test_token_shadow_identities():
    assert dv.token_or_none("Ａｌｉｃｅ") == "Alice"
    assert dv.token_or_none("cafe\u0301") == "café"
    assert dv.token_or_none("Москва") == "Москва"
    assert dv.token_or_none("★") == "★"
    assert dv.token_or_none("global_legacy") == "global_legacy"
    for bad in ("аdmin", "alice\u2800", "\u2800", "!!!",
                "role:admin", "principal:alice", "human:alice",
                "ｒｏｌｅ：admin", "__unassigned__",
                "sk-|" + "a" * 40, "s.k.-" + "a" * 40,
                "alice\ufdd0", "alice\ufffe", " " * 5000 + "alice"):
        assert dv.token_or_none(bad) is None, bad
    assert dv.token_or_none(" " * 2000 + "alice") == "alice"


def test_text_and_name_shadow():
    assert dv.text_or_none("Ａｌｉｃｅ\u00a0  Smith") == "Alice Smith"
    assert dv.text_or_none("模型  服务") == "模型 服务"
    for bad in ("!!!", "sk- " + "a" * 40, "alice\ufdd0",
                "alice\u2800", "аdmin"):
        assert dv.text_or_none(bad) is None, bad
    assert dv.name_or_none("ＶａｌｕｅＥｒｒｏｒ") == "ValueError"
    assert dv.name_or_none("VаlueError") is None


def test_provider_scope_shadow_vocab_and_fields():
    info = dv.provider_presentation(
        {"ｍｏｄｅ": "ｒｅａｌ", "ｔｙｐｅ": "openai",
         "ｓｉｍｕｌａｔｅｄ": True}, "ｇｐｔ-５", None)
    assert info["mode"] == "real" and info["real"] is True
    assert info["type"] == "openai" and info["simulated"] is True
    assert info["model"] == "gpt-5"
    conflict = dv.provider_presentation(
        {"mode": "real", "ｍｏｄｅ": "mock"}, None, None)
    assert conflict["mode"] == "unknown" and conflict["real"] is False
    scope = dv.scope_presentation(True, ["alice"], "ｓｕｂｔｒｅｅ")
    assert scope == {"mode": "subtree", "principals": ["alice"],
                     "root_view": True}


def test_activity_shadow_noise_fields_and_prefix():
    rows = dv.activity_rows([
        {"event_type": "ｓｔａｔｅ＿ｃｈａｎｇｅ", "outcome": "ok"},
        {"event_type": "state_change\u200b", "outcome": "ok"},
        {"ｅｖｅｎｔ＿ｔｙｐｅ": "login", "ｏｕｔｃｏｍｅ": "ok",
         "ｐｒｉｎｃｉｐａｌ＿ｉｄ": "Ａｌｉｃｅ"},
    ], 8)
    assert rows == [{"type": "login", "outcome": "ok",
                     "principal": "Alice", "timestamp": None,
                     "correlation_id": None}]
    masked = dv.activity_rows(
        [{"event_type": "state_change"}] * 20000
        + [{"event_type": "login", "outcome": "ok"}], 8)
    assert [row["type"] for row in masked] == ["login"]


def test_sessions_owners_shadow_and_prefix():
    assert dv.session_ids(
        ["Ａｌｉｃｅ", "Alice", "alice\u2800", "!!!", "s1"]) == \
        ["Alice", "s1"]
    assert dv.session_ids([None] * 10000 + ["real"]) == ["real"]
    assert dv.owners_or_empty(
        {"Ａｌｉｃｅ": "bob", "Alice": "carol"}) == {"Alice": "bob"}


def test_params_consistency():
    assert dv.params_or_none({"ａ": 1, "a": 2}) is None
    assert dv.params_or_none({"x": -0.0}) == {"x": 0.0}
    assert str(dv.params_or_none({"x": -0.0})["x"]) == "0.0"
    for bad in ({"x": 1e308}, {"x": "sk- " + "a" * 40},
                {"!!!": 1}, {"x": "alice\ufdd0"},
                {"x": "Ａｌｉｃｅ\u00a0Smith"}):
        if "Ａ" in str(bad):
            assert dv.params_or_none(bad) == {"x": "Alice Smith"}
        else:
            assert dv.params_or_none(bad) is None, bad


def test_verdict_shadow_fields_and_duplicates():
    assert dv.clamp_days_verdict({"ｄａｙｓ": 7}) == 7
    with pytest.raises(ValueError):
        dv.clamp_days_verdict({"days": 7, "ｄａｙｓ": 8})
    ok = dv.breakdown_verdict(
        {"ｉｔｅｍｓ": [{"ｔｙｐｅ": "login", "outcome": "ok",
                         "count": 2}],
         "excluded_noise_events": 0, "ｔｏｔａｌ＿ｅｖｅｎｔｓ": 2}, 1)
    assert ok["items"] == [{"type": "login", "outcome": "ok",
                             "count": 2}]
    with pytest.raises(ValueError):
        dv.breakdown_verdict(
            {"items": [{"type": "login", "outcome": "ok",
                         "count": 2},
                        {"type": "ｌｏｇｉｎ", "outcome": "ok",
                         "count": 1}],
             "excluded_noise_events": 0, "total_events": 3}, 2)
    ts = dv.timeseries_verdict(
        {"ｂｕｃｋｅｔｓ": [{"ｔｏｔａｌ": 1, "allowed": 1,
                            "denied": 0, "noise": 0}],
         "sampled_events": 1, "actual_events": 1,
         "sampled_lt_actual": False}, 1, 1, 1)
    assert ts["buckets"][0]["total"] == 1


def test_count_and_adapter_shadow():
    assert dv.count_or_none("１２３") == 123
    from src.dual_engine import dashboard_analytics as da
    assert da.build_request(
        "ｃｌａｍｐ＿ｄａｙｓ", "global_legacy", {})["method"] == \
        "clamp_days"
    assert da.unwrap_response(
        {"ｏｋ": True, "ｒｅｓｕｌｔ": {"days": 7}}) == {"days": 7}
    with pytest.raises(Exception):
        da.unwrap_response({"ok": True, "ｏｋ": False,
                            "result": {}})


def test_fact_shadow_fields():
    assert dv.fact_events_or_none(
        [{"ｂｕｃｋｅｔ": 0, "ｅｖｅｎｔ＿ｔｙｐｅ": "ｌｏｇｉｎ",
          "outcome": "ok"}], 1) == [
        {"bucket": 0, "event_type": "login", "outcome": "ok"}]
    facts = dv.event_facts(
        [{"ｔｉｍｅｓｔａｍｐ": 1700000000,
          "event_type": "state_change"}],
        {"2023-11-14": 0}, lambda epoch: "2023-11-14")
    assert facts[0]["bucket"] == 0
