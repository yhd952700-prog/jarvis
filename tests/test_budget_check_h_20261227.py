import math
from src.common import budget_value as b
TOK = "a" * 32

def test_shadow_identity_and_vocab():
    assert b.period_or_none("ｄａｙ") == "day"
    assert b.period_or_none("dаy") == "day"
    assert b.period_or_none("day\u200b") == "day"
    assert b.task_id_or_none("Ａｌｉｃｅ") == "Alice"
    assert b.task_id_or_none("alice\u00a0smith") == "alice smith"
    assert b.task_id_or_none("alice  smith") == "alice smith"
    assert b.id_or_none("Ａｌｉｃｅ") == "Alice"
    for bad in ["аdmin", "alice\u2800", "alice\ufdd0", "!!!", "\u0301",
                "role:admin", "ｒｏｌｅ：admin", "principal:x",
                "human:alice", "global_legacy", "__unassigned__",
                f"sk-|{TOK}", f"s.k.-{TOK}"]:
        assert b.task_id_or_none(bad) is None, bad
        assert b.id_or_none(bad) is None, bad
    assert b.task_id_or_none("café") == "café"
    assert b.task_id_or_none("★") == "★"
    assert b.task_id_or_none("Москва") == "Москва"
    assert b.seq_tag_or_empty("Ａ１") == "[#A1] "
    assert b.seq_tag_or_empty("!!!") == ""

def test_shadow_text_and_split_secret():
    assert b.text_or_empty("Ａｌｉｃｅ") == "Alice"
    assert b.text_or_empty("hello\u00a0world") == "hello world"
    for bad in ["alice\u2800", "!!!", f"sk-|{TOK}", f"s.k.-{TOK}"]:
        assert b.text_or_empty(bad) == "", bad
    assert b.text_or_empty("café ★") == "café ★"

def test_shadow_fields_and_verdict():
    assert b.verdict_accepted({"ａｃｃｅｐｔｅｄ": True}) is True
    assert b.verdict_accepted(
        {"accepted": True, "ａｃｃｅｐｔｅｄ": False}) is False
    assert b.budget_verdict_or_none({"ａ": 1}) == {"a": 1}
    assert b.budget_verdict_or_none({"a": 1, "ａ": 2}) is None
    assert b.budget_verdict_or_none({"k\u2800": 1}) is None
    assert b.budget_verdict_or_none({"!!!": 1}) is None
    assert b.budget_verdict_or_none({"t": f"sk-|{TOK}"}) is None
    assert b.budget_verdict_or_none({"y": 1e308}) is None
    assert b.budget_verdict_or_none({"y": float("inf")}) is None
    out = b.budget_verdict_or_none({"x": -0.0})
    assert out == {"x": 0.0} and math.copysign(1, out["x"]) == 1

def test_negative_zero_normalised():
    assert math.copysign(1, b.amount_or_none(-0.0)) == 1
    assert math.copysign(1, b.decoded_number_or_none({"value": "-0"})) == 1
    assert math.copysign(1, b.cost_limit_or_none(-0.0)) == 1

def test_release_row_shadow_and_timestamps():
    row = b.judged_release_row({
        "ｅｘｐｉｒｅｓ_at": "2999-01-01T00:00:00",
        "ｇｒａｎｔｅｄ_at": "2026-01-01T00:00:00",
        "extra_cost": -0.0, "reason": "Ａｌｉｃｅ", "id": "Ａ１"})
    assert row["expires_at"] == "2999-01-01T00:00:00"
    assert row["reason"] == "Alice" and row["id"] == "A1"
    assert math.copysign(1, row["extra_cost"]) == 1
    assert b.judged_release_row({"expires_at": "banana"}) is None
    assert b.judged_release_row(
        {"expires_at": "2026-01-01T00:00:00",
         "granted_at": "9999-99-99"})["granted_at"] == ""
    assert b.judged_release_row(
        {"expires_at": "2026-01-01T00:00:00",
         "granted_at": "2027-01-01T00:00:00"})["granted_at"] == ""
    assert b.judged_release_row(
        {"expires_at": "2999-01-01T00:00:00",
         "ｅｘｐｉｒｅｓ_at": "2999-01-01T00:00:00"}) is None

def test_stored_extra_prefix_and_shadow_fields():
    rows = [{"junk": 1}] * 1000 + [
        {"extra_calls": 5, "extra_tokens": 7, "extra_cost": 2.0}]
    assert b.stored_release_extra(rows) == {
        "extra_calls": 5.0, "extra_tokens": 7.0, "extra_cost": 2.0}
    assert b.stored_release_extra(
        [{"ｅｘｔｒａ_calls": 5}])["extra_calls"] == 5.0
    assert b.stored_release_extra(
        [{"extra_calls": 5, "ｅｘｔｒａ_calls": 9}]) == {
        "extra_calls": 0.0, "extra_tokens": 0.0, "extra_cost": 0.0}

def test_backup_shadow_path(tmp_path):
    store = tmp_path / "budget.json"; store.write_text("{}")
    good = tmp_path / "budget.json.bak-1"; good.write_text("{}")
    assert b.backup_path_or_none(str(store), str(good)) == str(good)
    for name in ["budget.json.bak-ＣＯＮ", "budget.json.bak-a\u2800",
                 "budget.json.bak-!!!"]:
        bad = tmp_path / name; bad.write_text("{}")
        assert b.backup_path_or_none(str(store), str(bad)) is None, name
