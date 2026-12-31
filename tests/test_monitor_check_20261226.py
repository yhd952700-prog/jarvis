"""Monitor-check 20261226 guards: opinion shapes."""
from __future__ import annotations

import json

import pytest

from src.ai import opinion_monitor as om


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.opinion_monitor_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def test_opinion_container_space_never_repr_identity(tmp_path):
    path = tmp_path / "o.json"
    with pytest.raises(om.OpinionError):
        om.add_rule(space_id={"token": "SECRET"}, name="x",
                    keywords=["a"], path=path)
    assert not path.exists()
    with pytest.raises(om.OpinionError):
        om.list_rules(space_id=["s"], path=path)
    with pytest.raises(om.OpinionError):
        om.list_rules(space_id="s", path={"x": 1})


def test_opinion_stored_bad_rows_skipped_not_crash(tmp_path):
    path = tmp_path / "o.json"
    path.write_text(json.dumps({"rules": [
        {"id": "1", "space_id": "s", "name": {"token": "S"},
         "keywords": "abc"},
        "junk",
        {"id": "2", "space_id": "s", "name": "ok", "keywords": ["k"]},
        {"id": "3", "space_id": "other", "name": "x", "keywords": ["k"]},
    ]}), encoding="utf-8")
    rows = om.list_rules(space_id="s", path=path)
    assert [r["id"] for r in rows] == ["2"]
    assert "SECRET" not in json.dumps(rows)
    assert om.delete_rule("2", space_id="s", path=path) is True
    # Bad stored rows are preserved untouched, not rewritten away.
    kept = json.loads(path.read_text(encoding="utf-8"))["rules"]
    assert "junk" in kept
    assert [r.get("id") for r in kept if isinstance(r, dict)] == ["1", "3"]


def test_opinion_surge_and_analyze_garbage_judged():
    with pytest.raises(om.OpinionError):
        om.surge({"x": 1}, 1)
    with pytest.raises(om.OpinionError):
        om.surge("10", 1)
    with pytest.raises(om.OpinionError):
        om.surge(True, 0)
    with pytest.raises(om.OpinionError):
        om.surge(10, 1, factor=float("nan"))
    out = om.analyze_entries(
        [{"title": "good k", "link": {"token": "S"},
          "fetched_at": ["x"]}], keywords=["k"])
    assert out["hits"][0]["link"] is None
    assert out["hits"][0]["fetched_at"] is None
    with pytest.raises(om.OpinionError):
        om.sentiment("good \ud800")


def test_opinion_keyword_length_bounded(tmp_path):
    rule = om.add_rule(space_id="s", name="x",
                       keywords=["k" * 100000], path=tmp_path / "o.json")
    assert len(rule["keywords"][0]) <= 200
