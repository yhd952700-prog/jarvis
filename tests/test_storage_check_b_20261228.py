"""storage-check-b guards (2026-12-28): residual shapes.

Probes before fix: evil str/int/dict hooks crashed or rode, key
namespace/ADS/percent/PUA/secret/empty/unbounded spellings coexisted
with the bare key, tags carried case-shadow duplicates and split
secrets unbounded, a giant int timestamp crashed float(), far-future
timestamps read fresh, NaN/Infinity/deep/secret values rode to disk,
provider/model identity second spellings rode, and duplicate JSON
keys in the store envelope silently last-won.
"""
import json
import math
import time

import pytest

from src.common.storage_value import (
    storage_count, storage_identity_or_none, storage_json_value,
    storage_key_or_none, storage_tags, storage_timestamp)
from src.storage.backends import JSONFileBackend, StorageEntry

SECRET = "sk-" + "a" * 24


class EvilStr(str):
    def __hash__(self):
        raise RuntimeError("hash hook")

    def __eq__(self, other):
        return True


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError("lt hook")


class EvilDict(dict):
    def items(self):
        raise RuntimeError("items hook")


def test_key_second_identities_refused():
    for bad in (EvilStr("alice"), "", "   ", "agent:alice",
                "human/alice", "alice:ads", "alice::$DATA",
                "alice%3aads", "%61lice", "alice\ue000", SECRET,
                "s.k-" + "a" * 24, "́alice", "x" * 5000,
                ":alice", "alice:", "alice::bob", "alice\x00bob"):
        assert storage_key_or_none(bad) is None, bad
    for good in ("alice", "user:alice:api", "llama3:8b",
                 "/api/v1", "café", "中文键", "a b"):
        assert storage_key_or_none(good) == good, good


def test_tags_shadow_secret_evil_bounded():
    assert storage_tags({"Vision": "a", "VISION": "b"}) == {
        "Vision": "a"}
    assert storage_tags({"k": SECRET}) == {}
    assert storage_tags({"k": "s.k-" + "a" * 24}) == {}
    assert storage_tags({"k\ue000": "v"}) == {}
    assert storage_tags(EvilDict(a="b")) == {}
    assert len(storage_tags(
        {str(i): "v" for i in range(100000)})) <= 256
    assert storage_tags({"env": "prod", "区域": "华东"}) == {
        "env": "prod", "区域": "华东"}


def test_timestamp_count_evil_giant_future():
    now = time.time()
    assert abs(storage_timestamp(10 ** 400) - now) < 60
    assert abs(storage_timestamp(now + 10 * 365 * 86400) - now) < 60
    assert storage_timestamp(-0.0) == 0.0
    assert math.copysign(1.0, storage_timestamp(-0.0)) > 0
    assert storage_timestamp(now - 10) == pytest.approx(now - 10)
    assert storage_count(EvilInt(5)) == 0
    assert storage_count(5) == 5
    assert storage_count(True) == 0


def test_json_value_nan_deep_evil_secret_bounded():
    for bad in (float("nan"), float("inf"), float("-inf"),
                EvilDict(a=1), {"k": EvilStr("v")}, SECRET,
                {"k": "s.k-" + "a" * 24}, "x" * 5000000,
                {1: "int key"}, (1, 2), b"bytes"):
        with pytest.raises(ValueError):
            storage_json_value(bad)
    deep = cur = []
    for _ in range(500):
        nxt = []
        cur.append(nxt)
        cur = nxt
    with pytest.raises(ValueError):
        storage_json_value(deep)
    assert storage_json_value({"a": [1, "café", None, True]}) == {
        "a": [1, "café", None, True]}


def test_identity_second_spellings_refused():
    for bad in (EvilStr("alice"), "agent:alice", "human/alice",
                "CON", "con.txt", "%61lice", "alice:ads", SECRET,
                "alice\ue000", "́alice", "x" * 5000, ""):
        assert storage_identity_or_none(bad) is None, bad
    assert storage_identity_or_none("  alice  ") == "alice"
    for good in ("openai", "gpt-4", "openai/gpt-4", "llama3:8b",
                 "Azure OpenAI", "café", "console"):
        assert storage_identity_or_none(good) == good, good


def test_load_duplicate_keys_and_bad_row_isolated(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(
        '{"entries":{"a":{"key":"a","value":1},'
        '"a":{"key":"a","value":2}},"hash_alg":null}',
        encoding="utf-8")
    backend = JSONFileBackend(str(path))
    assert backend.get("a") is None  # duplicate keys: envelope refused

    path.write_text(json.dumps({"entries": {
        "good": {"key": "good", "value": 1,
                 "created_at": time.time(),
                 "updated_at": time.time()},
        "nan": {"key": "nan", "value": float("nan")},
        "secret": {"key": "secret", "value": SECRET},
    }, "hash_alg": None}), encoding="utf-8")
    backend = JSONFileBackend(str(path))
    assert backend.get("good").value == 1
    assert backend.get("nan") is None
    assert backend.get("secret") is None
    with pytest.raises(ValueError):
        backend.put(SECRET, StorageEntry(
            key="x", value=1, created_at=0, updated_at=0))
    with pytest.raises(ValueError):
        backend.put("nan", StorageEntry(
            key="x", value=float("nan"), created_at=0, updated_at=0))
