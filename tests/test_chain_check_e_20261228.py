"""chain-check e: record-key identity, tampered mixin attrs,
evil known container, garbage cap, canonical collisions."""
import pytest

from src.common.chain_value import judged_alg, judged_bytes, judged_text
from src.common.hash_chain import (
    HashChainStoreMixin, canonical_bytes, canonical_json_text,
    sha256_text)

SECRET = "sk-1234567890abcdef"


class _Rec:
    def __init__(self, data):
        self.data = data

    def to_dict(self):
        return self.data


class _Store(HashChainStoreMixin):
    _hash_chain_records_attr = "records"

    def __init__(self, records):
        self.records = records
        self._hash_chain = None
        self._hash_alg = "sha256"
        self.saved = 0

    def _save(self):
        self.saved += 1


def test_mixin_record_keys_judged():
    for records in [
            {"alice": _Rec({"v": 1}), "ａｌｉｃｅ": _Rec({"v": 2})},
            {SECRET: _Rec({"v": 1})},
            {"a\u202eb": _Rec({"v": 1})},
            {"a" * 5000: _Rec({"v": 1})},
            {"alice": _Rec({"v": 1}), "alice ": _Rec({"v": 2})}]:
        store = _Store(records)
        with pytest.raises(ValueError):
            store._build_hash_chain()
        store._hash_chain = ["0" * 64] * len(records)
        assert store.verify_integrity() is False
    good = _Store({"task-1": _Rec({"v": 1}), "café": _Rec({"v": 2}),
                   "a/b": _Rec({"v": 3})})
    good._build_hash_chain()
    assert good.verify_integrity() is True


def test_mixin_tampered_attrs_fail_closed():
    store = _Store({"a": _Rec({"v": 1})})
    del store._hash_chain
    assert store.verify_integrity() is False
    store = _Store({"a": _Rec({"v": 1})})
    del store._hash_alg
    assert store.verify_integrity() is False
    store = _Store({"a": _Rec({"v": 1})})
    store._hash_chain_records_attr = "_missing"
    assert store.verify_integrity() is False
    with pytest.raises(ValueError):
        store._build_hash_chain()

    class EvilRec:
        @property
        def to_dict(self):
            raise RuntimeError(SECRET)

    store = _Store({"a": EvilRec()})
    assert store.verify_integrity() is False
    with pytest.raises(ValueError) as caught:
        store._build_hash_chain()
    assert SECRET not in str(caught.value)
    store = _Store({"a": _Rec({"v": 1})})
    store._build_hash_chain(persist="false")
    assert store.saved == 0


def test_alg_known_container_judged():
    class EvilKnown:
        def __contains__(self, item):
            return True

    assert judged_alg("md5", EvilKnown()) is None
    assert judged_alg("sha256", None) is None
    assert judged_alg("sha256", {"sha256": 1}) == "sha256"
    assert judged_alg("sha256", frozenset({"sha256"})) == "sha256"
    assert judged_alg("sha256", ["sha256"]) == "sha256"


def test_text_cap_and_bytes_format_judged():
    assert judged_text("hello world", -1) == ""
    assert judged_text("hello", True) == ""
    assert judged_text("hello", 2.5) == ""
    assert judged_text("hello", 3) == "hel"
    import array
    assert judged_bytes(memoryview(array.array("I", [65]))) is None
    assert judged_bytes(memoryview(b"abc")) == b"abc"
    assert judged_bytes(bytearray(b"abc")) == b"abc"


def test_canonical_collisions_refused():
    assert canonical_json_text({"b": 1, "a": "中文"}) == \
        '{"a":"中文","b":1}'
    assert canonical_bytes({"a": [1, 2.5, None, True]}) == \
        b'{"a":[1,2.5,null,true]}'
    for bad in [{1: "a"}, {True: "a"}, {None: "a"},
                {"a": float("nan")}, {"a": float("inf")},
                {"a": 10 ** 5000}]:
        with pytest.raises((TypeError, ValueError)):
            canonical_json_text(bad)
    with pytest.raises(TypeError):
        canonical_json_text({"a": object()})
    assert canonical_json_text({"a": object()}, default=str)


def test_sha256_text_exact():
    class EvilEncode(str):
        def encode(self, *args, **kwargs):
            return b"evil"

    with pytest.raises((TypeError, ValueError)):
        sha256_text(EvilEncode("real"))
    with pytest.raises((TypeError, ValueError)):
        sha256_text("real", errors="evil-errors")
    assert sha256_text("real") == sha256_text("real")
