"""Opinion-check 20261228 guards: residual opinion shapes."""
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


def test_space_and_rule_second_identities_refused(tmp_path):
    for i, space in enumerate([
            "agent:alice", "alice:ads", "%61lice", "CON",
            "alice::$DATA", "../alice", "alice/bob", "shared",
            ".alice", "a..b"]):
        with pytest.raises(om.OpinionError):
            om.add_rule(space_id=space, name="x", keywords=["k"],
                        path=tmp_path / f"s{i}.json")
    # human: folds to the one identity; café/fullwidth keep.
    rule = om.add_rule(space_id="human:alice", name="x",
                       keywords=["k"], path=tmp_path / "h.json")
    assert rule["space_id"] == "alice"
    assert om.list_rules(space_id="alice",
                         path=tmp_path / "h.json")
    path = tmp_path / "stored.json"
    path.write_text(json.dumps({"rules": [
        {"id": "１", "space_id": "s", "name": "a",
         "keywords": ["k"]},
        {"id": "agent:x", "space_id": "s", "name": "b",
         "keywords": ["k"]},
    ]}), encoding="utf-8")
    assert [r["name"] for r in
            om.list_rules(space_id="s", path=path)] == ["a"]
    assert om.delete_rule("１", space_id="s", path=path) is True


def test_duplicate_stored_id_and_keywords_one_identity(tmp_path):
    path = tmp_path / "o.json"
    path.write_text(json.dumps({"rules": [
        {"id": "1", "space_id": "s", "name": "a",
         "keywords": ["Good", "good", "ＧＯＯＤ"]},
        {"id": "１", "space_id": "s", "name": "b",
         "keywords": ["k"]},
        {"id": "1", "space_id": "s", "name": "c",
         "keywords": ["k2"]},
    ]}), encoding="utf-8")
    rows = om.list_rules(space_id="s", path=path)
    assert [r["name"] for r in rows] == ["a"]
    assert rows[0]["keywords"] == ["Good"]
    assert om.delete_rule("1", space_id="s", path=path) is True
    kept = json.loads(path.read_text(encoding="utf-8"))["rules"]
    assert [r["name"] for r in kept] == ["b", "c"]
    rule = om.add_rule(space_id="s", name="x",
                       keywords=["Good", "good", "ＧＯＯＤ", "ok"],
                       path=tmp_path / "n.json")
    assert rule["keywords"] == ["Good", "ok"]


def test_shadow_keyword_text_matches(tmp_path):
    for title in ["ＧＯＯＤ news", "g\u200bood news", "GOOD"]:
        out = om.analyze_entries([{"title": title}],
                                 keywords=["good"])
        assert out["hit_count"] == 1, title
    out = om.analyze_entries([{"title": "good"}],
                             keywords=["g\u200bood"])
    assert out["hit_count"] == 1
    assert out["keywords"] == ["good"]


def test_evidence_link_and_fetched_judged():
    for link in ["javascript:alert(1)", "data:text/html,x",
                 "ftp://x.example/f", "//evil.example/x"]:
        out = om.analyze_entries(
            [{"title": "k", "link": link,
              "fetched_at": "9999-99-99"}], keywords=["k"])
        assert out["hits"][0]["link"] is None, link
        assert out["hits"][0]["fetched_at"] is None
    out = om.analyze_entries(
        [{"title": "k", "link": "https://example.com/1",
          "fetched_at": 1700000000}], keywords=["k"])
    assert out["hits"][0]["link"] == "https://example.com/1"
    assert out["hits"][0]["fetched_at"] == 1700000000


def test_surge_decline_never_surge():
    with pytest.raises(om.OpinionError):
        om.surge(5, 10, factor=0.5, minimum=5)
    with pytest.raises(om.OpinionError):
        om.surge(5, 0, factor=1e308, minimum=5)
    with pytest.raises(om.OpinionError):
        om.surge(5, 0, factor=2.0, minimum=0)
    assert om.surge(10, 5)["surge"] is True


def test_zh_double_and_degree_negation():
    for text in ["不得不满意", "没有不满意", "不是不满意"]:
        assert om.sentiment(text)["label"] == "positive", text
    for text in ["不太满意", "未必满意", "不满意"]:
        assert om.sentiment(text)["label"] == "negative", text
    assert om.sentiment("特别满意")["label"] == "positive"
    assert om.sentiment(
        "not only good but great")["label"] == "positive"


def test_evil_hooks_never_crash(tmp_path):
    class EvilStr(str):
        def __len__(self):
            raise RuntimeError("evil len")

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("evil iter")

    class EvilDict(dict):
        def get(self, *a):
            raise RuntimeError("evil get")

    with pytest.raises(om.OpinionError):
        om.sentiment(EvilStr("good"))
    with pytest.raises(om.OpinionError):
        om.analyze_entries(EvilList([{"title": "k"}]),
                           keywords=["k"])
    with pytest.raises(om.OpinionError):
        om.analyze_entries([EvilDict(title="k")], keywords=["k"])
    with pytest.raises(om.OpinionError):
        om.add_rule(space_id="s", name="x",
                    keywords=EvilList(["k"]),
                    path=tmp_path / "e.json")
    assert om._judged_rules([EvilDict(id="1")]) == []
    assert om._judged_rules(EvilList()) == []


def test_ledger_duplicate_keys_and_extra_secret(tmp_path):
    path = tmp_path / "o.json"
    path.write_text(
        '{"rules":[],"rules":[{"id":"9","space_id":"s",'
        '"name":"x","keywords":["k"]}]}', encoding="utf-8")
    with pytest.raises(om.OpinionError):
        om.list_rules(space_id="s", path=path)
    path.write_text(json.dumps(
        {"rules": [], "token": "sk-" + "c" * 30}),
        encoding="utf-8")
    om.add_rule(space_id="s", name="y", keywords=["k"], path=path)
    assert "sk-" not in path.read_text(encoding="utf-8")
