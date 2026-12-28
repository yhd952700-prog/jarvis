"""Source-check-c guards: shadow/invisible/consistency residuals.

Probe-proven (temp dirs only): fullwidth/homoglyph/filler/pure-
punctuation source identities beside the canonical one, giant-int
float() crashes, shadow config/mapping/header keys hiding or
duplicating real fields, alias paths, unbounded node refs and
shared-DAG deep-copy expansion, RSS shadow space/text/ledger
shapes.  Judgement stays in pipeline_value / rss_value.
"""
import json
import math
import time

from src.common import pipeline_value as pv
from src.common import rss_value as rv


class EvilStr(str):
    def __eq__(self, other):  # pragma: no cover - must not run
        raise AssertionError("evil eq hook ran")

    __hash__ = str.__hash__


class EvilInt(int):
    def __float__(self):  # pragma: no cover - must not run
        raise AssertionError("evil float hook ran")


def test_pipeline_identity_shadow_shapes():
    assert pv.pipeline_name_or_default("Ａｌｉｃｅ", "d") == "Alice"
    assert pv.pipeline_name_or_default("аdmin", "d") == "d"
    assert pv.pipeline_name_or_default("alice\u2800", "d") == "d"
    assert pv.pipeline_name_or_default("!!!", "d") == "d"
    assert pv.pipeline_name_or_default("a\u00a0\u00a0b", "d") == "a b"
    assert pv.pipeline_name_or_default("café", "d") == "café"
    assert pv.pipeline_name_or_default("Москва", "d") == "Москва"
    assert pv.pipeline_name_or_default("★ stage", "d") == "★ stage"
    assert pv.pipeline_node_id_or_none("role:admin") is None
    assert pv.pipeline_node_id_or_none("ｒｏｌｅ：admin") is None
    assert pv.pipeline_node_refs_or_none(["a", "ａ", "a"]) == ["a"]
    assert pv.pipeline_node_refs_or_none(
        [f"n{i}" for i in range(20000)]) is None


def test_pipeline_numeric_exact_and_bounded():
    assert pv.pipeline_duration_or_zero(10 ** 400) == 0.0
    assert pv.pipeline_started_at_or_none(10 ** 400) is None
    assert pv.pipeline_timeout_or_none(10 ** 400) is None
    assert math.copysign(1, pv.pipeline_duration_or_zero(-0.0)) > 0
    assert pv.pipeline_started_at_or_none(time.time() + 99999) is None
    assert pv.pipeline_duration_or_zero(EvilInt(5)) == 0.0
    assert pv.pipeline_count_or_none(EvilInt(5)) is None
    assert pv.pipeline_batch_size_or_none(EvilInt(5)) is None
    assert pv.pipeline_status_ok(EvilInt(200)) is None
    assert pv.pipeline_duration_or_zero(1.5) == 1.5


def test_pipeline_config_mapping_header_shadow_keys():
    name, stages = pv.pipeline_config_or_none(
        {"ｎａｍｅ": "x", "ｓｔａｇｅｓ": [{"ｔｙｐｅ": "csv"}]})
    assert name == "x" and stages == [("csv", {})]
    assert pv.pipeline_config_or_none(
        {"stages": [{"type": "csv", "ａ": 1, "a": 2}]}) is None
    assert pv.pipeline_config_or_none(
        {"stages": [{EvilStr("type"): "csv"}]}) is None
    assert pv.pipeline_mapping_or_none({"ａ": 1, "a": 2}) is None
    assert pv.pipeline_mapping_or_none({"ｐａｇｅ": 1}) == {"page": 1}
    assert pv.source_headers_or_none(
        {"Ａuthorization": "x", "Authorization": "y"}) is None
    assert pv.source_headers_or_none(
        {"Authorization": "x", "authorization": "y"}) is None
    assert pv.source_headers_or_none({"X-A": "v\u2800"}) is None
    assert pv.source_headers_or_none(
        {"Authorization": "Bearer abc"}) == {
            "Authorization": "Bearer abc"}


def test_pipeline_url_path_text_enum_shadow_shapes():
    assert pv.source_url_or_none(
        "https://ｅｘａｍｐｌｅ.com/x") == "https://example.com/x"
    assert pv.source_url_or_none("https://example.com/a\u2800b") is None
    assert pv.source_url_or_none("https://example.com/\ufdd0") is None
    assert pv.source_url_or_none("https://example.com/a b") is None
    assert pv.source_url_or_none("https://еxample.com/x") is None
    assert pv.pipeline_path_or_none("data.txt:stream") is None
    assert pv.pipeline_path_or_none("CON.txt") is None
    assert pv.pipeline_path_or_none("data.txt.") is None
    assert pv.pipeline_path_or_none("a／b.txt") is None
    assert pv.pipeline_path_or_none("/tmp/data-1.csv") == "/tmp/data-1.csv"
    assert pv.pipeline_path_or_none("../data.csv") == "../data.csv"
    assert pv.pipeline_text_or_none(EvilStr("q")) is None
    assert pv.pipeline_text_or_none("q\ufdd0") is None
    assert pv.pipeline_text_or_none("select *\nfrom t") is not None
    assert pv.pipeline_enum_or_none("ＣＳＶ", {"csv"}) == "csv"
    assert pv.pipeline_enum_or_none("сsv", {"csv"}) is None


def test_source_record_copy_bounded_and_canonical():
    dag = {"v": 1}
    for _ in range(24):
        dag = {"a": dag, "b": dag}
    try:
        pv.source_record_copy(dag)
        raise AssertionError("shared DAG must refuse, not expand")
    except ValueError:
        pass
    try:
        pv.source_record_copy({"ａ": 1, "a": 2})
        raise AssertionError("shadow duplicate keys must refuse")
    except ValueError:
        pass
    try:
        pv.source_record_copy({EvilStr("a"): 1})
        raise AssertionError("evil key must refuse")
    except ValueError:
        pass
    copied = pv.source_record_copy({"x": -0.0, "ｎａｍｅ": "café"})
    assert copied == {"x": 0.0, "name": "café"}
    assert math.copysign(1, copied["x"]) > 0


def test_rss_shadow_space_text_display_validator_link():
    assert rv.rss_envelope_space("ａｌｉｃｅ") == "alice"
    assert rv.rss_envelope_space("аdmin") == "global_legacy"
    assert rv.rss_envelope_space("!!!") == "global_legacy"
    assert rv.rss_envelope_space("role:admin") == "global_legacy"
    assert rv.rss_text_or_none("a\ufdd0b") is None
    assert rv.rss_text_or_none("alice\u2800") is None
    assert rv.rss_text_or_none("!!!") is None
    assert rv.rss_text_or_none("café") == "café"
    assert "\u2800" not in rv.rss_display_text("a\u2800b\ufdd0c")
    assert "sk-" not in rv.rss_display_text(
        "key sk-|abcdefghijklmnop123456 end")
    assert rv.rss_validator_or_none("Ｗ/\"abc\"") == 'W/"abc"'
    assert rv.rss_link_or_empty(
        "https://ｅｘａｍｐｌｅ.com/x") == "https://example.com/x"
    assert rv.rss_interval_or_none(1e308) is None
    assert rv.rss_interval_or_none(3600.9) == 3600


def test_rss_ledger_and_fetch_shadow_shapes():
    shadow_section = json.dumps(
        {"ｓｕｂｓｃｒｉｐｔｉｏｎｓ": [{"id": "1"}],
         "entries": [], "seen_keys": []})
    assert rv.rss_ledger_or_none(shadow_section) is None
    dup = json.dumps(
        {"subscriptions": [
            {"id": "ａ", "space_id": "s", "created_at": -0.0},
            {"id": "a", "space_id": "s"}],
         "entries": [], "seen_keys": []})
    state = rv.rss_ledger_or_none(dup)
    assert state is not None
    assert len(state["subscriptions"]) == 1
    assert state["subscriptions"][0]["id"] == "a"
    assert math.copysign(
        1, state["subscriptions"][0]["created_at"]) > 0
    shadow_key = ('{"subscriptions":[{"id":"1","ｉｄ":"2"}],'
                  '"entries":[],"seen_keys":[]}')
    assert rv.rss_ledger_or_none(shadow_key) is None

    class Fetched:
        status = 200
        body = b"x"
        truncated = False
        headers = {"Ｅtag": "a", "ETag": "b"}

    shape = rv.rss_fetch_shape_or_none(Fetched())
    assert shape is not None
    assert shape["headers"] == {"etag": "b"} or \
        shape["headers"] == {"etag": "a"}
    assert len(shape["headers"]) == 1
    assert rv.rss_subscription_verdict_or_none(
        {EvilStr("action"): "ok"},
        {"phase": "space", "space_empty": False}) is None
