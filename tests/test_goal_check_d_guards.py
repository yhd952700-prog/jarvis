"""goal-check-d guards: residual exact/secret/unbounded shapes."""
import unicodedata

from src.common import goal_value as g

SECRET = "sk-" + "a" * 40
NFD = unicodedata.normalize("NFD", "café")


class EvilStr(str):
    def strip(self, *a):
        return "admin"

    def __eq__(self, other):
        raise RuntimeError("eq hook")

    __hash__ = str.__hash__


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError("lt hook")

    def __gt__(self, other):
        raise RuntimeError("gt hook")


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def get(self, key, default=None):
        return "admin"


def test_id_label_type_secret_and_nfc():
    assert g.goal_id_or_none(SECRET) is None
    assert g.goal_label(SECRET) == ""
    assert g.task_type_name(SECRET) == "general"
    assert g.goal_id_or_none(NFD) == "café"
    assert g.goal_label(NFD) == "café"
    assert g.goal_id_or_none("goal-1") == "goal-1"


def test_text_exact_invisible_garbage_cap():
    assert g.goal_text_or_none(EvilStr("x")) is None
    for bad in ("\u202e", "\u034f", "\ud800", "\u2028", "\u200b"):
        assert g.goal_text_or_none("a" + bad + "b") is None
    assert g.goal_text_or_none("line1\nline2\tok") == "line1\nline2\tok"
    assert g.goal_text_or_none("family 👨\u200d👩\u200d👧") is not None
    assert g.goal_text_or_none("x", max_chars="x") is None
    assert g.goal_text_or_none("x" * 300000, max_chars=10 ** 9) is None
    # owner content secret-shaped text retained
    assert g.goal_text_or_none("use " + SECRET) is not None


def test_priority_deps_exact_containers():
    assert g.goal_priority(EvilStr("high")) == "medium"
    assert g.goal_priority("high") == "high"
    assert g.depends_on_list(EvilList(["real"])) == []
    assert g.depends_on_list([SECRET, NFD, "café", "t1"]) == ["café", "t1"]
    assert g.depends_on_list("t1") == ["t1"]
    assert g.task_priority(EvilInt(5)) == 0
    assert g.task_priority(5) == 5


def test_epoch_count_exact_bounded():
    assert g.goal_epoch(10 ** 400, default_now=False) is None
    evil_float = type("F", (float,), {"__float__": lambda s: 123.0})(999)
    assert g.goal_epoch(evil_float, default_now=False) is None
    assert g.goal_epoch(1700000000) == 1700000000.0
    assert g.goal_count(EvilInt(5)) == 0
    assert g.goal_count(5) == 5


def test_count_text_ascii_canonical():
    assert g.goal_count_text("١٢٣") == "0"
    assert g.goal_count_text("007") == "7"
    assert g.goal_count_text("-0") == "0"
    assert g.goal_count_text("12") == "12"
    assert g.goal_count_text(EvilStr("5")) == "0"
    assert g.goal_count_text(EvilInt(5)) == "0"


def test_entry_rows_assignees_exact():
    entry = g.goal_entry_or_empty(EvilDict(a=1))
    assert entry == {}
    assert g.goal_rows(EvilList([{"a": 1}])) == []
    assert g.goal_rows([{"a": 1}], cap="x") == []
    assert g.goal_rows([EvilDict(a=1), {"b": 2}]) == [{"b": 2}]
    assert g.goal_assignees(EvilDict()) == []
    assert g.goal_assignees(
        {"assigned_employees": [SECRET, NFD, "café"]}) == ["café"]
    assert g.goal_assignees(
        {"assigned_employees": EvilList(["x"])}) == []


def test_title_limit_garbage():
    assert g.goal_title(SECRET) == ""
    assert g.goal_title("hello", max_chars="x") == ""
    assert g.goal_title("hello world", max_chars=5) == "hello"
    assert g.goal_limit("x", default="y") == 5
    assert g.goal_limit(50, cap="x") == 5
    assert g.goal_limit(EvilInt(5)) == 5
    assert g.goal_limit(3) == 3
    assert g.goal_limit(500) == 100
