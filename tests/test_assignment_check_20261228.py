"""assignment-check 20261228 guard: adapter fact encoding judgement."""
from src.ai.orchestration import _int_fact, _member_facts, _reputation_fact, _task_facts
from src.ai.goal_task_graph import TaskNode


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("hook")


class EvilInt(int):
    def __int__(self):
        raise RuntimeError("hook")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("hook")


def test_container_missing_shadow_secret_ids_never_pool():
    facts, ids, _ = _member_facts([
        {"id": {"x": 1}, "job": "dev"},
        {"job": "dev"},
        {"id": "alice", "job": "dev"},
        {"id": "ALICE", "job": "dev"},
        {"id": "ａｌｉｃｅ", "job": "dev"},
        {"id": "agent:alice", "job": "dev"},
        {"id": "null", "job": "dev"},
        {"id": "sk-" + "A" * 24, "job": "dev"},
        {"id": "CON", "job": "dev"},
        {"id": "café", "job": "dev"},
        EvilDict(id="evil"),
        "not-a-dict",
    ])
    assert ids == ["alice", "café"]
    # assignment-check-b: invalid rows drop in the bounded scan
    # (garbage prefix must not hide real members); shadow
    # duplicates of a pool id still read hidden, never a second
    # load budget.
    assert [f["hidden"] for f in facts] == [False, True, True, False]


def test_job_skills_text_judged_bounded():
    facts, _, _ = _member_facts([{
        "id": "a", "job": {"k": 1},
        "skills": [{"s": 1}, "sk-" + "A" * 24, "python", "ＰＹＴＨＯＮ",
                   "s.k-" + "A" * 24] + ["x"] * 100000}])
    assert facts[0]["job"] == ""
    assert facts[0]["skills"] == ["python", "x"]
    facts, _, _ = _member_facts([{"id": "a", "skills": EvilList(["x"])}])
    assert facts[0]["skills"] == []
    facts, _, _ = _member_facts([{"id": "a", "job": "开发", "skills": ["中文"]}])
    assert facts[0]["job"] == "开发" and facts[0]["skills"] == ["中文"]


def test_numeric_facts_exact_bounded():
    assert _int_fact(EvilInt(3)) == {"kind": "other", "text": ""}
    assert _int_fact(10 ** 100000) == {"kind": "other", "text": ""}
    assert _int_fact(True) == {"kind": "other", "text": ""}
    assert _int_fact(3) == {"kind": "int", "text": "3"}
    assert _int_fact("3") == {"kind": "str", "text": "3"}
    assert _int_fact("x" * 10000) == {"kind": "other", "text": ""}
    assert _reputation_fact(EvilInt(1)) == {"kind": "other", "text": ""}
    assert _reputation_fact(0.5) == {"kind": "float", "text": "0.5"}


def test_task_facts_judged():
    task = TaskNode(id="t1", description="x")
    task.metadata = EvilDict(bot_id="alice")
    facts = _task_facts([task], {"alice": 0})
    assert facts[0]["preassigned_code"] == -1
    assert facts[0]["preassigned_truthy"] is False
    task2 = TaskNode(id="t2", description="x")
    task2.metadata = {"bot_id": {"x": 1}, "required_skill": {"y": 2},
                      "kind": "synthesis"}
    facts = _task_facts([task2], {})
    assert facts[0]["preassigned_truthy"] is False
    assert facts[0]["required_skill"] == ""
    assert facts[0]["synthesis"] is True
