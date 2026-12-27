"""Draft-check 20261227 guards: skill draft residual shapes fail-closed."""
import pytest

from src.ai.skill_learn import (
    approve_draft, build_skill_draft, classify_draft, list_drafts,
    scrub_lines, submit_draft, teach_skill_to_bot,
)


class Store:
    def __init__(self, recs=None):
        self.recs = recs or []
        self.created = None
        self.enabled = None
        self.meta = None

    def list_records(self):
        return self.recs

    def create(self, **kw):
        self.created = kw
        return {"id": "1", **kw}

    def get(self, _id):
        return self.recs[0]

    def set_enabled(self, _id, value):
        self.enabled = value

    def set_metadata(self, _id, meta):
        self.meta = meta


def test_garbage_inputs_fail_closed_no_crash():
    assert classify_draft(["x"]) == "D"
    assert classify_draft(None) == "D"
    assert scrub_lines(["a"]) == []
    assert scrub_lines("a\nb", max_lines="x") == ["a", "b"]
    draft = build_skill_draft(task_title=["SECRET"], result_text=["x"],
                              role={"a": 1}, plan_id=["p"], task_id=None)
    assert "SECRET" not in draft["content"]
    assert draft["grade"] in ("A", "B", "D")


def test_build_bounded_and_surrogate_safe():
    draft = build_skill_draft(task_title="t\ud800" + "x" * 100000,
                              result_text="y" * 100000)
    assert len(draft["content"]) < 20000
    draft["content"].encode("utf-8")


def test_extra_metadata_cannot_override_state_or_carry_secret():
    store = Store()
    draft = build_skill_draft(task_title="t", result_text="step one\nstep two")
    submit_draft(store, draft, extra_metadata={
        "status": "approved", "grade": "A", "origin": "x",
        "api_key": "SECRET", "note": "ok", "big": "z" * 100000,
        "nested": {"token": "SECRET"}})
    meta = store.created["metadata"]
    assert meta["status"] == "draft" and meta["origin"] == "skill_learn"
    assert meta["grade"] == draft["grade"]
    assert "api_key" not in meta and "SECRET" not in str(meta)
    assert meta["note"] == "ok" and len(str(meta)) < 5000


def test_submit_garbage_draft_refused_zero_create():
    store = Store([{"name": ["x"], "metadata": "junk"}, "junk"])
    with pytest.raises(ValueError):
        submit_draft(store, {"name": ["SECRET"], "description": "d",
                             "content": "c", "grade": "A"})
    assert store.created is None


@pytest.mark.parametrize("grade", ["d", ["D"], None, "", "X"])
def test_approve_only_known_safe_grade(grade):
    store = Store([{"metadata": {"origin": "skill_learn",
                                  "status": "draft", "grade": grade}}])
    with pytest.raises(ValueError):
        approve_draft(store, "1", "Hughes")
    assert store.enabled is None


def test_status_repr_not_echoed_and_list_tolerates_bad_rows():
    store = Store([{"metadata": {"origin": "skill_learn",
                                  "status": ["SECRET"]}}])
    with pytest.raises(ValueError) as exc:
        approve_draft(store, "1", "Hughes")
    assert "SECRET" not in str(exc.value)
    rows = [{"metadata": "junk"}, "junk",
            {"metadata": {"origin": "skill_learn"}, "created_at": ["x"]}]
    assert len(list_drafts(Store(rows))) == 1


def test_teach_requires_true_enabled():
    skill = Store([{"name": "n", "enabled": "false", "metadata": {
        "origin": "skill_learn", "status": "approved", "taught_to": "x"}}])
    binding = Store()
    with pytest.raises(ValueError):
        teach_skill_to_bot(skill, binding, "1", "bot", "Hughes")
