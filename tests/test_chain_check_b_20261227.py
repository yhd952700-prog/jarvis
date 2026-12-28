"""chain-check b guards: shadow/invisible/consistency residual shapes."""
import pytest

from src.common.chain_value import (
    canonical_dict_text, judged_alg, judged_chain_ids, judged_digest,
    judged_id, judged_record_dict, judged_text, record_canonical,
)
from src.common.hash_chain import compute_hash

SECRET = "sk-" + "a" * 40


def test_shadow_id_is_one_identity():
    assert judged_id("Ａｌｉｃｅ") == judged_id("Alice") == "Alice"
    assert judged_id("alice  bob") == judged_id("alice\u00a0bob")
    assert judged_id("cafe\u0301") == judged_id("café")
    for bad in ("аdmin", "alice\u200b", "alice\u2800", "alice\u3164",
                "!!!", "role:admin", "ｒｏｌｅ：admin", "principal:x",
                "human:alice", "global_legacy", "__unassigned__",
                SECRET, "x" * 201, "alice\ufffe"):
        assert judged_id(bad) == "", bad
    assert judged_id("café") == "café"
    assert judged_id("中文员工") == "中文员工"
    assert judged_id("dlg_0123abcd") == "dlg_0123abcd"


def test_chain_ids_dedup_bounded_exact():
    assert judged_chain_ids(["a", "a", "ａ", "a\u200b", "b"]) == ("a", "b")
    assert len(judged_chain_ids(["x%d" % i for i in range(100000)])) <= 10000

    class EvilList(list):
        def __iter__(self):
            raise AssertionError("evil iter ran")

    assert judged_chain_ids(EvilList(["a"])) == ()
    assert judged_chain_ids({"a", "b"}) == ()


def test_digest_and_alg_exact_no_echo():
    digest = "a" * 64
    assert judged_digest(digest) == digest
    assert judged_digest(digest + "\n") is None
    assert record_canonical({"x": 1}, digest + "\n") is None

    class EvilStr(str):
        def strip(self, *args):
            return "sha256"

    assert judged_alg(EvilStr("nope"), {"sha256"}) is None
    assert judged_id(EvilStr("alice")) == ""
    with pytest.raises(ValueError) as excinfo:
        compute_hash(SECRET, b"x")
    assert SECRET not in str(excinfo.value)


def test_record_consistency_and_keys():
    assert record_canonical({"x": -0.0}, "genesis") == \
        record_canonical({"x": 0.0}, "genesis")
    assert canonical_dict_text({"x": -0.0}) == '{"x":0.0}'
    for bad in ({"a\ufffe": 1}, {"prev_hash\u200b": "evil"},
                {"a": 1, "ａ": 2}, {"x": 10 ** 100},
                {"x": "y" * 300000}):
        assert judged_record_dict(bad) is None, bad
    assert judged_record_dict({"中文键": "café", "n": 1}) is not None


def test_record_evil_and_dag_bounded():
    class EvilDict(dict):
        def items(self):
            raise AssertionError("evil items ran")

    assert judged_record_dict(EvilDict(x=1)) is None
    node = {"v": 1}
    for _ in range(22):
        node = {"a": node, "b": node}
    assert judged_record_dict(node) is None
    assert judged_record_dict({"x": list(range(100000))}) is None


def test_text_secret_not_presented():
    assert judged_text("goal " + SECRET) == ""
    assert judged_text("sk- " + "e" * 40) == ""
    assert judged_text("normal goal café") == "normal goal café"
