"""memory-check-d guards: memory_value exact/secret/unbounded shapes."""
import pytest
from src.common import memory_value as m

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"


class EvilList(list):
    def __getitem__(self, i):
        return ["admin"]


class EvilDict(dict):
    def items(self):
        return [("role", "admin")]


class EvilInt(int):
    def __le__(self, o):
        return True

    __ge__ = __le__


class EvilFloat(float):
    def __float__(self):
        return 999.0


def test_text_identity_id_exact_secret_unsafe_cap():
    with pytest.raises(ValueError):
        m.judged_text(EvilStr("garbage"), "goal")
    with pytest.raises(ValueError):
        m.judged_text(SECRET, "goal")
    with pytest.raises(ValueError):
        m.judged_text("a\u202eb", "goal")
    with pytest.raises(ValueError):
        m.judged_text("x" * 50, "goal", cap=EvilInt(10))
    assert m.judged_text_or_none(SECRET) is None
    assert m.judged_text_or_none("a\u202eb") is None
    assert m.judged_identity(SECRET) is None
    assert m.judged_identity("a\u202eb") is None
    assert m.judged_id("x" * 200000) is None
    assert m.judged_id(SECRET) is None
    assert m.judged_id(EvilStr("garbage")) is None


def test_numeric_giant_evil_garbage_bounds():
    assert m.judged_bytes(10**400, 5) == 1 << 62
    assert m.judged_interval(10**400, 5.0) == 5.0
    assert m.judged_timestamp(10**400) == 0.0
    assert m.judged_score(10**400) == 0.5
    assert m.judged_duration_ms(10**400) == 86400000.0
    assert m.judged_score(EvilFloat(0.1)) == 0.5
    assert m.judged_bytes(EvilFloat(1), 5) == 5
    assert m.judged_char_limit(EvilInt(999999999), 5) == 5
    assert isinstance(m.judged_char_limit("x", "evil"), int)
    assert m.judged_limit(999999, 10, cap=EvilInt(5)) == 10
    assert m.judged_count(5, 1, lo="x", hi=None) == 5
    assert m.judged_access_count(EvilInt(5)) == 0


def test_str_list_exact_secret_cap():
    assert m.judged_str_list(EvilList()) == []
    assert m.judged_str_list([SECRET, "ok"]) == ["ok"]
    assert m.judged_str_list([f"a{i}" for i in range(5000)], cap=EvilInt(5)) == [f"a{i}" for i in range(200)]  # e: dedupe, cap still 200


def test_context_exact_secret_camel_breadth_dag():
    with pytest.raises(ValueError):
        m.clean_context(EvilDict())
    assert m.clean_context({"note": SECRET, "ok": 1}) == {"ok": 1}
    cleaned = m.clean_context(
        {"apiKey": "v1", "accessToken": "v2", "passwd": "v3", "ok": 1})
    assert cleaned == {"ok": 1}
    assert m.clean_context({"a\u202eb": 1, "k": "c\u202ed"}) == {}
    assert m.clean_context({"a": EvilStr("x"), "b": EvilInt(3)}) == {}
    assert len(m.clean_context({f"k{i}": i for i in range(200000)})) <= 1000
    dag = {"x": "y"}
    for _ in range(20):
        dag = {"a": dag, "b": dag}
    assert m.clean_context(dag) is not None


def test_embedding_enum_exact_giant():
    assert m.judged_embedding([10**400]) is None
    assert m.judged_embedding([EvilFloat(0.1)]) is None
    assert m.judged_embedding(EvilList([0.1])) is None
    from enum import Enum

    class E(Enum):
        A = "a"

    class EvilA(str):
        def strip(self, *a):
            return "a"

    with pytest.raises(ValueError):
        m.judged_enum(EvilA("garbage"), E, "x")
    assert m.judged_enum(" a ", E, "x") is E.A


def test_legit_preserved():
    assert m.judged_text("line1\nline2", "content") == "line1\nline2"
    assert m.judged_text_or_none("hello world") == "hello world"
    assert m.judged_identity("space-1") == "space-1"
    assert m.judged_id(" ep-1 ") == "ep-1"
    assert m.judged_str_list("abc") == ["abc"]
    assert m.judged_str_list({"b", "a"}) == ["a", "b"]
    assert m.judged_score("0.9") == 0.9
    assert m.judged_bytes(1024.0, 5) == 1024
    assert m.judged_timestamp(1700000000) == 1700000000.0
    assert m.clean_context({"k": [1, "v", {"n": True}]}) == {
        "k": [1, "v", {"n": True}]}
    assert m.judged_embedding([0.1, 2]) == [0.1, 2.0]
