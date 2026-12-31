"""metadata-check-b guard: secret values, unsafe text, evil
subclasses, total budget, merge/append consistency."""
import json

from src.common.metadata_value import (
    metadata_appended_or_none, metadata_keep_or_none,
    metadata_key_or_none, metadata_merged_or_none,
    metadata_or_empty, metadata_updates_or_none,
)

SECRET = "sk-" + "A" * 40


def test_secret_shaped_values_and_keys_do_not_ride():
    out = metadata_or_empty({
        "note": SECRET, "nested": {"x": SECRET},
        "lst": [SECRET, "ok"], SECRET: "v", "plain": "hello"})
    assert SECRET not in json.dumps(out)
    assert out["plain"] == "hello"
    assert metadata_updates_or_none({"note": SECRET})["note"] is None
    assert metadata_key_or_none(SECRET) is None


def test_unsafe_text_dropped_and_utf8_safe():
    out = metadata_or_empty({
        "bidi": "a\u202eb", "surr": "\ud800", "ctl": "a\x00b",
        "ok": "line1\nline2\tend"})
    assert out["bidi"] is None and out["surr"] is None
    assert out["ctl"] is None
    assert out["ok"] == "line1\nline2\tend"
    json.dumps(out, ensure_ascii=False).encode("utf-8")


def test_evil_subclasses_and_exact_keep():
    class EvilStr(str):
        def __eq__(self, other):
            return True
        def __hash__(self):
            return hash("admin")

    class EvilInt(int):
        def __le__(self, other):
            return True
        def __ge__(self, other):
            return True

    class EvilDict(dict):
        def __iter__(self):
            return iter(["note"])

    assert metadata_key_or_none(EvilStr("note")) is None
    assert metadata_keep_or_none(EvilInt(10 ** 9)) is None
    assert metadata_keep_or_none(100) == 100
    assert metadata_updates_or_none({EvilStr("note"): "ok"}) is None
    # stored content of a dict subclass is read, hooks never run
    assert metadata_updates_or_none(
        EvilDict(note="ok", other="v")) == {"note": "ok", "other": "v"}


def test_total_budget_bounded():
    big = {f"k{i}": ["x" * 2000] * 200 for i in range(64)}
    out = metadata_or_empty(big)
    assert len(json.dumps(out)) <= 200_000


def test_merge_refuses_key_growth_and_append_keep_readback():
    stock = {f"k{i}": i for i in range(64)}
    assert metadata_merged_or_none(stock, {"new": 1}) is None
    assert metadata_merged_or_none(stock, {"k0": 9})["k0"] == 9
    rows = [{"i": i} for i in range(999)]
    merged = metadata_appended_or_none(
        {"history": rows}, "history", {"i": 999}, 1000)
    assert len(merged["history"]) == 1000
    assert len(metadata_or_empty(merged)["history"]) == 1000
    assert metadata_appended_or_none({}, SECRET, {"i": 1}, 10) is None
    assert metadata_appended_or_none({}, "h", {"i": 1}, True) is None


def test_shared_dag_does_not_expand():
    shared = ["x" * 2000] * 200
    bomb = {"a": [shared] * 200}
    assert metadata_or_empty(bomb) == {}
    assert metadata_updates_or_none(bomb) is None
