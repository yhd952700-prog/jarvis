"""Dual-engine 236A: life care judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.life_care_judgement import build_request
from src.life import care
from src.life._common import LifeError


def test_contract_shape():
    request = build_request("life_care", "space-a", {"phase": "space"})
    assert request["method"] == "life_care"
    assert request["space_id"] == "space-a"


def test_add_due_mark_list_flow(tmp_path):
    path = tmp_path / "care.json"
    row = care.add_person(
        space_id="s1", name="  Alice  ", relation="friend",
        birthday="1992-02-29", last_contacted="2025-01-01",
        stale_days=30, min_interval_days=14, path=path)
    assert row["name"] == "Alice"
    assert row["last_reminded"] == ""
    care.add_person(space_id="s2", name="Bob", birthday="1990-03-01",
                    path=path)
    # 2025 is not a leap year: Feb 29 annual lands Feb 28.
    due = care.due(space_id="s1", today="2025-02-25", lead_days=7,
                   path=path)
    kinds = {(r["kind"], r["date"]) for r in due["due"]}
    assert ("birthday", "2025-02-28") in kinds
    assert ("stale_contact", "2025-02-25") in kinds
    assert due["sent_externally"] is False
    # Mark reminded today: stale row cools down.
    care.mark_reminded(space_id="s1", person_id=row["id"],
                       today="2025-02-25", path=path)
    due2 = care.due(space_id="s1", today="2025-02-25", lead_days=7,
                    path=path)
    assert all(r["kind"] != "stale_contact" for r in due2["due"])
    care.mark_contacted(space_id="s1", person_id=row["id"],
                        today="2025-02-25", path=path)
    listed = care.list_people(space_id="s1", path=path)
    assert listed["count"] == 1
    assert listed["people"][0]["last_contacted"] == "2025-02-25"
    assert care.list_people(space_id="s2", path=path)["count"] == 1


def test_gates_refuse(tmp_path):
    path = tmp_path / "care.json"
    with pytest.raises(LifeError):
        care.add_person(space_id=" ", name="Alice", path=path)
    with pytest.raises(LifeError):
        care.add_person(space_id="s1", name="Alice",
                        birthday="not-a-date", path=path)
    with pytest.raises(LifeError):
        care.add_person(space_id="s1", name="Alice", stale_days=0,
                        path=path)
    with pytest.raises(LifeError):
        care.add_person(space_id="s1", name="  ", path=path)
    with pytest.raises(LifeError):
        care.mark_reminded(space_id="s1", person_id="nope",
                           today="2025-01-01", path=path)
    with pytest.raises(LifeError):
        care.due(space_id="s1", today="bad", path=path)


def test_lead_window_and_sort(tmp_path):
    path = tmp_path / "care.json"
    care.add_person(space_id="s1", name="Zed", birthday="1990-06-10",
                    path=path)
    care.add_person(space_id="s1", name="Amy", birthday="1990-06-09",
                    path=path)
    due = care.due(space_id="s1", today="2025-06-08", lead_days=1,
                   path=path)
    assert [r["name"] for r in due["due"]] == ["Amy"]
    due = care.due(space_id="s1", today="2025-06-08", lead_days=2,
                   path=path)
    assert [r["name"] for r in due["due"]] == ["Amy", "Zed"]
    assert [r["days_left"] for r in due["due"]] == [1, 2]


def test_truncation_and_defaults(tmp_path):
    path = tmp_path / "care.json"
    row = care.add_person(space_id="s1", name="x" * 150,
                          relation="y" * 80, path=path)
    assert len(row["name"]) == 100
    assert len(row["relation"]) == 50
    assert row["birthday"] == ""
    assert row["stale_days"] == 90
