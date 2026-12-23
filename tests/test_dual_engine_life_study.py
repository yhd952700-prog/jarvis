"""Life study judgement sole authority is the TS
core (dual215 A): src/life/study.py judges through
sidecar/src/life-study-judgement.ts via the
resident test transport injected in conftest; only
typed facts (probe outcomes, the sliced date text,
numeric facts) cross IPC -- space, deck, front and
back text never do -- and a core outage fails
closed."""
from __future__ import annotations

import pytest

import src.dual_engine.life_study_judgement as contract
from src.life import study
from src.life._common import LifeError


def test_add_due_grade_roundtrip(tmp_path):
    path = tmp_path / "study.json"
    card = study.add_card(
        space_id=" sp1 ", deck=" geo ", front=" capital? ",
        back=" Paris ", today="2026-12-23", path=path)
    assert card["space_id"] == "sp1"
    assert card["deck"] == "geo"
    assert card["front"] == "capital?"
    assert card["back"] == "Paris"
    assert card["ease"] == 2.5
    assert card["interval_days"] == 0
    assert card["reps"] == 0
    assert card["due"] == "2026-12-23"
    assert [c["id"] for c in study.due_queue(
        space_id="sp1", today="2026-12-23", path=path)] == [card["id"]]
    assert study.due_queue(
        space_id="sp2", today="2026-12-23", path=path) == []
    graded = study.grade(
        space_id="sp1", card_id=card["id"], quality=5,
        today="2026-12-23", path=path)
    assert graded["reps"] == 1
    assert graded["interval_days"] == 1
    assert graded["ease"] == 2.6
    assert graded["due"] == "2026-12-24"
    assert study.due_queue(
        space_id="sp1", today="2026-12-23", path=path) == []


def test_shape_errors_keep_legacy_messages(tmp_path):
    path = tmp_path / "study.json"
    with pytest.raises(LifeError, match="必须带 space_id"):
        study.add_card(space_id=" ", deck="d", front="f", back="b",
                       today="2026-12-23", path=path)
    with pytest.raises(LifeError, match="牌组 不能为空"):
        study.add_card(space_id="sp1", deck=" ", front="f", back="b",
                       today="2026-12-23", path=path)
    with pytest.raises(LifeError, match="正面 不能为空"):
        study.add_card(space_id="sp1", deck="d", front="", back="b",
                       today="2026-12-23", path=path)
    with pytest.raises(LifeError, match=r"今天 非法（须 ISO 日期）"):
        study.add_card(space_id="sp1", deck="d", front="f", back="b",
                       today="2026-02-29", path=path)
    card = study.add_card(space_id="sp1", deck="x" * 150, front="f",
                          back="b", today="20261223", path=path)
    assert card["deck"] == "x" * 100
    assert card["due"] == "2026-12-23"
    with pytest.raises(LifeError, match="评分须 0-5 整数"):
        study.grade(space_id="sp1", card_id=card["id"], quality=6,
                    today="2026-12-23", path=path)
    with pytest.raises(LifeError, match="评分须 0-5 整数"):
        study.grade(space_id="sp1", card_id=card["id"], quality=2.5,
                    today="2026-12-23", path=path)
    with pytest.raises(LifeError, match="卡片不存在于本 Space"):
        study.grade(space_id="sp2", card_id=card["id"], quality=5,
                    today="2026-12-23", path=path)


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        study.add_card(space_id="sp1", deck="d", front="f", back="b",
                       today="2026-12-23", path=tmp_path / "s.json")
