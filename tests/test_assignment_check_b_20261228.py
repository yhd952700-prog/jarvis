"""assignment-check-b guard: residual identity/secret/shadow/garbage."""
from src.ai.orchestration import _member_facts, _reputation_fact, _task_facts
from src.ai.goal_task_graph import TaskNode
from src.common.assignment_value import judged_assignment_text, judged_member_id, judged_skills


def test_edge_encoded_injection_ids_never_pool():
    bad = [".alice", "(alice)", "[alice]", "alice,", "alice;bob",
           "alice|bob", "alice<bob", "alice?x=1", "alice#frag",
           "a..b", "conin$", "conout$", "%61lice", "&#97;lice",
           "alice:ads.txt", "-alice", "_alice", "(null)",
           "s,k-" + "A" * 24, "..alice"]
    facts, ids, _ = _member_facts(
        [{"id": b, "job": "dev"} for b in bad]
        + [{"id": "alice", "job": "dev"},
           {"id": "café", "job": "dev"},
           {"id": "llama3:8b", "job": "dev"},
           {"id": "alice@example.com", "job": "dev"}])
    assert ids == ["alice", "café", "llama3:8b", "alice@example.com"]
    assert all(judged_member_id(b) == "" for b in bad)


def test_split_encoded_secret_text_never_rides():
    for text in ["s,k-" + "A" * 24, "s(k-" + "A" * 24,
                 "&#115;k-" + "A" * 24, "%73k-" + "A" * 24]:
        assert judged_assignment_text(text) == ""
    assert judged_assignment_text("100% coverage") == "100% coverage"
    assert judged_assignment_text("fish & chips") == "fish & chips"
    facts, _, _ = _member_facts([{
        "id": "a", "job": "s,k-" + "A" * 24,
        "skills": ["python", "&#115;k-" + "A" * 24]}])
    assert facts[0]["job"] == "" and facts[0]["skills"] == ["python"]


def test_garbage_prefix_never_hides_member_or_skill():
    facts, ids, _ = _member_facts(
        [{"id": ""}] * 10000 + [{"id": "alice", "job": "dev"}])
    assert ids == ["alice"]
    assert judged_skills([""] * 300 + ["python"]) == ("list", ["python"])


def test_shadow_keys_one_identity():
    facts, ids, _ = _member_facts([
        {"id": "alice", "job": "dev", "ｈｉｄｄｅｎ": True},
        {"ｉｄ": "mallory", "job": "dev"},
        {"id": "carol", "ｊｏｂ": "dev"},
        {"id": "dave", "job": "dev", "ｊｏｂ": "ops"},
    ])
    # shadow hidden hides; shadow id/job are the same field;
    # exact+shadow conflict is ambiguous and hides.
    assert ids == ["mallory", "carol"]
    assert facts[2]["job"] == "dev"
    task = TaskNode(id="t1", description="x")
    task.metadata = {"ｂｏｔ＿ｉｄ": "mallory",
                     "ｒｅｑｕｉｒｅｄ＿ｓｋｉｌｌ": "python",
                     "ｋｉｎｄ": "synthesis"}
    facts = _task_facts([task], {"mallory": 0})
    assert facts[0]["preassigned_code"] == 0
    assert facts[0]["required_skill"] == "python"
    assert facts[0]["synthesis"] is True
    task2 = TaskNode(id="t2", description="x")
    task2.metadata = {"bot_id": "mallory", "ｂｏｔ＿ｉｄ": "carol"}
    facts = _task_facts([task2], {"mallory": 0, "carol": 1})
    assert facts[0]["preassigned_code"] == -1
    assert facts[0]["preassigned_truthy"] is False


def test_negative_zero_reputation_canonical():
    assert _reputation_fact(-0.0) == {"kind": "float", "text": "0.0"}
