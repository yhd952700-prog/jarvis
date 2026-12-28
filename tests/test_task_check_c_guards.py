"""task-check-c guards: residual exact/secret/unbounded shapes."""
from collections.abc import Mapping

from src.common import task_value as tv
from src.dual_engine import task_dimensions as td

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"


class EvilInt(int):
    pass


class EvilFloat(float):
    def __float__(self):
        raise RuntimeError(SECRET)


class EvilMap(Mapping):
    def __getitem__(self, k):
        return "admin"

    def __iter__(self):
        return iter(["status"])

    def __len__(self):
        return 1

    def get(self, k, d=None):
        return "admin"


def test_text_exact_secret_invisible_and_cap():
    assert tv.task_text(EvilStr("garbage")) == ""
    assert tv.task_text(SECRET) == ""
    assert tv.task_text("a\u202eb") == ""
    assert tv.task_text("hello", "x") == ""
    assert tv.task_text("x" * 300000, 10 ** 9) == ""
    assert tv.task_text("  hello world  ") == "hello world"
    assert tv.task_id_text("alice\u034f") == ""
    assert tv.task_id_text(SECRET) == ""
    assert tv.task_id_text("cafe\u0301") == "caf\u00e9"
    assert tv.task_id_text("task-1") == "task-1"


def test_mapping_exact_bounded_no_alias():
    assert tv.task_mapping(EvilMap()).get("status") is None
    row = {"status": "ok"}
    judged = tv.task_mapping(row)
    judged["status"] = "hacked"
    assert row["status"] == "ok"
    assert tv.task_mapping({str(i): i for i in range(20000)}) == {}
    assert tv.task_mapping({"status": "ok"}).get("status") == "ok"


def test_count_number_exact_bounded_ascii():
    assert tv.task_count(EvilInt(5)) == 0
    # task-check-d: astronomical count refuses, never clamps
    # into a fabricated billion.
    assert tv.task_count(10 ** 400) == 0
    assert tv.task_count(7) == 7
    assert tv.task_number_or_none(10 ** 400) is None
    assert tv.task_number_or_none(EvilFloat(1.5)) is None
    assert tv.task_number_or_none("\u0661\u0662") is None
    assert tv.task_number_or_none("1_000") is None
    assert tv.task_number_or_none("inf") is None
    assert tv.task_number_or_none("1e999") is None
    assert tv.task_number_or_none("-0.5") == -0.5
    assert tv.task_number_or_none(2) == 2.0


def test_fallbacks_and_owners_judged():
    assert tv.task_key_text(None, SECRET) == ""
    assert tv.task_key_text(None, {"api_key": SECRET}) == ""
    assert tv.task_key_text(None, "unknown") == "unknown"
    parts = tv.task_contract_error_parts(
        {"message": "model failure core refused"}, SECRET)
    assert SECRET not in repr(parts)
    parts = tv.task_contract_error_parts(
        {"message": "model failure core refused"}, {"x": SECRET})
    assert SECRET not in repr(parts)
    assert tv.owners_list("alice", [], EvilStr("garbage")) == ["alice"]
    assert tv.owners_list("alice", [], "bob") == ["alice", "bob"]


def test_goal_http_parts_no_hooks_no_secret():
    class Bad(Exception):
        @property
        def status_code(self):
            raise RuntimeError(SECRET)

    assert tv.goal_http_parts(Bad()) == (500, "goal_action_failed", "")

    class SecretExc(Exception):
        status_code = 409
        code = SECRET
        detail = SECRET

    status, code, message = tv.goal_http_parts(SecretExc())
    assert status == 409
    assert SECRET not in code and SECRET not in message

    class Good(Exception):
        status_code = 409
        code = "conflict_x"
        detail = "already running"

    assert tv.goal_http_parts(Good()) == (
        409, "conflict_x", "already running")


def test_distribution_garbage_index_no_fabrication():
    verdict = {"status_distribution": [["garbage", 5], [1, 2], [1, 9]]}
    assert td._distribution(verdict, ["a", "b"]) == [(1, 2)]
    assert td._distribution(
        {"status_distribution": [[0, "garbage"]]}, ["a"]) == []
