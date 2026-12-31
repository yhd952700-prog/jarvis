"""Evil container/bytes subclasses never crash judgement faces.

guard-value cluster10: a6-a11 fixed evil str/dict/int/float
subclasses; the list/tuple/bytes faces still iterated/decoded
through subclass hooks and crashed (15 probe hits, 8 faces).
Exact-type first, benign values preserved.
"""
from src.common.csv_value import csv_fieldnames_or_none, csv_header_names
from src.common.delivery_value import channel_secret_parts
from src.common.eval_value import summary_row
from src.common.migration_value import sqlite_ro_uri
from src.common.protocol_value import decoded_identity_text
from src.common.telemetry_value import telemetry_module_enabled
from src.common.threat_value import decode_threat_bytes
from src.common.worldmodel_value import finite_state_or_none


class _EvilList(list):
    def __iter__(self):
        raise RuntimeError("evil iter")


class _EvilTuple(tuple):
    def __iter__(self):
        raise RuntimeError("evil iter")


class _EvilBytes(bytes):
    def decode(self, *a, **k):
        raise RuntimeError("evil decode")


class _EvilStr(str):
    def __contains__(self, x):
        raise RuntimeError("evil contains")


def test_evil_containers_fail_closed_not_crash():
    assert csv_fieldnames_or_none(_EvilList([{"a": 1}])) is None
    assert csv_fieldnames_or_none(_EvilTuple(({"a": 1},))) is None
    assert csv_header_names(_EvilList(["a"])) == []
    assert channel_secret_parts(_EvilList(["https://x"])) == []
    assert summary_row(_EvilList(["metric"])) is None
    assert telemetry_module_enabled(_EvilList(["os"])) is False
    assert finite_state_or_none(_EvilList(["0"])) is None
    assert decoded_identity_text(_EvilList(["a"])) == ""
    assert decoded_identity_text(_EvilStr("alice")) == "alice"
    assert sqlite_ro_uri(_EvilBytes(b"a.db")) == "file:a.db?mode=ro"
    assert decode_threat_bytes(_EvilBytes(b"hello")) == "hello"
    assert decode_threat_bytes("hello") == ""


def test_benign_preserved():
    assert csv_fieldnames_or_none([{"a": 1, "b": 2}, {"c": 3}]) == [
        "a", "b", "c"]
    assert csv_header_names(["a", "", "a"]) == ["a", "col_2", "a_2"]
    assert channel_secret_parts(
        ["https://user:secretpw@host.example/x"])[0].startswith(
            "https://")
    row = {"metric": "acc", "n": 2, "avg_value": 0.5,
           "min_value": 0.1, "max_value": 0.9}
    assert summary_row(row)["count"] == 2
    assert sqlite_ro_uri("a b.db") == "file:a%20b.db?mode=ro"
    assert decoded_identity_text("a%40b") == "a@b"
    assert telemetry_module_enabled(["os"]) is False
    assert decode_threat_bytes("héllo".encode()) == "héllo"
    assert finite_state_or_none(["4607182418800017408"]) == [1.0]
