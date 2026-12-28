"""goal-check-f 20261228 guards: residual new shapes.

Probe-proven: namespace/windows/ADS/encoded/traversal goal ids
rode beside bare ids, split-secret rode id/type/title/metadata/
result/error, case/fullwidth shadow duplicates in deps/
assignees, status/priority shadow spellings read pending/
medium, PUA/leading-mark text rode, far-future epoch read
fresh and -0.0 non-canonical.
"""
from src.common import goal_value as g

TOK = "A" * 24
SPLIT = f"s.k-{TOK}"


def test_identity_second_spellings_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice", "CON",
                "con.txt", "alice:ads", "alice::$DATA", "alice%3aads",
                "%61lice", "../alice", ".alice", "alice.", "a//b",
                "alice::bob", ":alice", "alice:"):
        assert g.goal_id_or_none(bad) is None, bad
    for keep in ("goal-1", "llama3:8b", "café", "目标一", "console",
                 "Alice Smith"):
        assert g.goal_id_or_none(keep) == keep, keep
    assert g.task_type_name("agent:alice") == "general"


def test_split_secret_refused_everywhere():
    assert g.goal_id_or_none(SPLIT) is None
    assert g.goal_id_or_none(f"s@k-{TOK}") is None
    assert g.task_type_name(SPLIT) == "general"
    assert g.goal_title(SPLIT) == ""
    assert g.goal_metadata({"note": SPLIT, "csrf": "x",
                            "author": "alice"}) == {"author": "alice"}
    assert g.goal_result({"note": SPLIT, "ok": 1}) == {"ok": 1}
    assert SPLIT not in g.goal_error_text(ValueError(f"{SPLIT} failed"))
    assert g.goal_metadata({"note": "docs/guide: intro"}) == {
        "note": "docs/guide: intro"}


def test_shadow_duplicates_deduped():
    assert g.depends_on_list(["Alice", "ALICE", "ａｌｉｃｅ"]) == ["Alice"]
    assert g.goal_assignees(
        {"assigned_employees": ["Alice", "ALICE"]}) == ["Alice"]


def test_status_priority_shadow_folded():
    assert g.goal_status_name("Completed") == "completed"
    assert g.goal_status_name("ＣＯＭＰＬＥＴＥＤ") == "completed"
    assert g.task_status_name("ＲＵＮＮＩＮＧ") == "running"
    assert g.goal_priority("High") == "high"
    assert g.goal_priority("ＨＩＧＨ") == "high"
    assert g.goal_status_name("bogus") == "pending"


def test_text_shadow_and_epoch():
    assert g.goal_title("hello\ue000") == ""
    assert g.goal_text_or_none("hello\ue000") is None
    assert g.goal_text_or_none("́hello") is None
    assert g.goal_text_or_none("café 目标 🙂") == "café 目标 🙂"
    assert g.goal_epoch(4102444800, default_now=False) is None
    assert str(g.goal_epoch(-0.0)) == "0.0"
