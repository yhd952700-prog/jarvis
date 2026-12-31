"""chain-check d: edge/encoded identity, split secret, garbage
prefix, shadow alg padding, record secret/prev_hash, mixin tamper."""
from src.common.chain_value import (
    canonical_dict_text, judged_alg, judged_chain_ids, judged_id,
    judged_record_dict, judged_text, record_canonical)
from src.common.hash_chain import HashChainStoreMixin

SPLIT = "s,k-1234567890abcdef"


def test_edge_encoded_reserved_id_refused():
    for bad in [".alice", "(alice)", "../alice", "a//b",
                "&#97;lice", "%61lice", "alice:ads.txt", "conin$",
                "CON", "(null)", "alice,", "alice!", "global-legacy",
                "global legacy", "unassigned", "null", "none",
                "undefined", "n.u.l.l", SPLIT]:
        assert judged_id(bad) == "", bad
    for good in ["alice", "alice smith", "café", "llama3:8b",
                 "jarvis.memory.search", "task-1", "dlg_0123abcd"]:
        assert judged_id(good) == good, good


def test_split_entity_secret_text_refused():
    assert judged_text("err " + SPLIT + " x") == ""
    assert judged_text("&#115;k-1234567890abcdef") == ""
    assert judged_text("normal goal café") == "normal goal café"
    assert judged_text("docs/guide: intro") == "docs/guide: intro"


def test_alg_shadow_padding_refused():
    known = {"sha256"}
    assert judged_alg("sha256", known) == "sha256"
    assert judged_alg(" sha256 ", known) == "sha256"
    for bad in ["\u00a0sha256\u00a0", "\u3000sha256", "sha256\n",
                "sha256\r", "\x0bsha256"]:
        assert judged_alg(bad, known) is None, repr(bad)


def test_chain_garbage_prefix_not_hide():
    assert judged_chain_ids([None] * 10000 + ["alice"]) == ("alice",)
    assert judged_chain_ids([".alice", "alice", "alice"]) == ("alice",)


def test_record_secret_and_prev_hash_refused():
    assert judged_record_dict({"note": SPLIT}) is None
    assert judged_record_dict({SPLIT: 1}) is None
    assert judged_record_dict({"a": 1, "&#97;": 2}) is None
    assert canonical_dict_text({"k": SPLIT}) is None
    assert record_canonical({"prev_hash": "evil", "a": 1},
                            "genesis") is None
    assert record_canonical(
        {"ｐｒｅｖ＿ｈａｓｈ": "x", "a": 1}, "genesis") is None
    assert judged_record_dict({"中文键": "café", "n": 1}) is not None


class _Rec:
    def __init__(self, data):
        self.data = data

    def to_dict(self):
        return self.data


class _Store(HashChainStoreMixin):
    _hash_chain_records_attr = "records"

    def __init__(self, records, chain, alg):
        self.records = records
        self._hash_chain = chain
        self._hash_alg = alg

    def _save(self):
        pass


def test_mixin_empty_tamper_and_key_shapes():
    assert _Store({}, [], "sha256").verify_integrity() is True
    assert _Store({}, ["a" * 64], "sha256").verify_integrity() is False
    assert _Store({1: _Rec({"v": 1}), "1": _Rec({"v": 2})},
                  ["a" * 64, "b" * 64],
                  "sha256").verify_integrity() is False

    class Boom:
        def to_dict(self):
            raise RuntimeError(SPLIT)

    assert _Store({"a": Boom()}, ["0" * 64],
                  "sha256").verify_integrity() is False
    store = _Store({"a": _Rec({"v": 1})}, None, "sha256")
    store._build_hash_chain()
    assert store.verify_integrity() is True
