"""dependency-check-b guards: skill dependency verdict
backfill (normalize/check/dependents) fail closed."""
import pytest

from src.dual_engine import skill_dependency as contract
from src.gateway import skill_packages
from src.gateway.skill_import import normalize_dependencies
from src.gateway.skill_packages import dependency_problems, find_dependents


class _Store:
    def list_records(self):
        return [
            {"id": "s1", "name": "alpha", "version": "1.0",
             "dependencies": []},
            {"id": "s2", "name": "beta", "version": "2.0",
             "dependencies": [{"name": "alpha"}]},
        ]


def _fake_normalize(monkeypatch, verdict):
    monkeypatch.setattr(contract, "judge", lambda m, s, p=None: verdict)


def _fake_packages(monkeypatch, verdict):
    monkeypatch.setattr(
        skill_packages, "_dependency_judge", lambda m, p: verdict)


@pytest.mark.parametrize("verdict", [
    {"outcome": "whatever"},
    {"outcome": "ok"},
    {"outcome": "ok", "keep": [-1]},
    {"outcome": "ok", "keep": [0, 0]},
    {"outcome": "ok", "keep": [True]},
    {"outcome": "ok", "keep": [0], "api_key": "SECRET"},
    {"outcome": "ok", "keep": [1]},
    {"outcome": "invalid", "code": {"api_key": "SECRET"}, "index": 0},
    {"outcome": "invalid", "code": "missing_name", "index": -1},
    {"outcome": "replay", "ref": -1},
    ["x"],
    None,
])
def test_normalize_verdict_judged(monkeypatch, verdict):
    _fake_normalize(monkeypatch, verdict)
    with pytest.raises(contract.SkillDependencyContractError) as e:
        normalize_dependencies(["alpha", "beta"])
    assert "SECRET" not in str(e.value)


def test_normalize_legit_verdicts(monkeypatch):
    _fake_normalize(monkeypatch, {"outcome": "ok", "keep": [0, 1]})
    assert normalize_dependencies(["alpha", "beta"]) == [
        {"name": "alpha", "version": ""},
        {"name": "beta", "version": ""},
    ]
    _fake_normalize(monkeypatch, {"outcome": "ok", "keep": [0]})
    assert normalize_dependencies(["alpha", "ALPHA"]) == [
        {"name": "alpha", "version": ""}]


@pytest.mark.parametrize("verdict", [
    {"outcome": "ok", "rows": []},
    {"outcome": "ok", "rows": [
        {"status": "missing", "note_kind": "missing",
         "problem": 0, "found_index": -1}]},
    {"outcome": "ok", "rows": [
        {"status": "satisfied", "note_kind": "satisfied",
         "problem": False, "found_index": 0}]},
    {"outcome": "ok", "rows": [
        {"status": "missing", "note_kind": "missing",
         "problem": True, "found_index": -1, "api_key": "SECRET"}]},
    {"outcome": "whatever", "rows": []},
    {"outcome": "replay", "ref": 99},
    "x",
])
def test_check_verdict_judged(monkeypatch, verdict):
    _fake_packages(monkeypatch, verdict)
    with pytest.raises(contract.SkillDependencyContractError) as e:
        dependency_problems([{"name": "ghost", "version": ""}], _Store())
    assert "SECRET" not in str(e.value)


def test_check_legit_verdict(monkeypatch):
    _fake_packages(monkeypatch, {"outcome": "ok", "rows": [
        {"status": "missing", "note_kind": "missing",
         "problem": True, "found_index": -1}]})
    assert dependency_problems(
        [{"name": "ghost", "version": ""}], _Store()) == [
        "依赖的技能「ghost」还没有安装。"]


@pytest.mark.parametrize("verdict", [
    {"outcome": "ok"},
    {"outcome": "ok", "indices": []},
    {"outcome": "ok", "indices": [-1]},
    {"outcome": "ok", "indices": [1, 1]},
    {"outcome": "whatever", "indices": []},
    {"outcome": "replay", "ref": -1},
    None,
])
def test_dependents_verdict_judged(monkeypatch, verdict):
    _fake_packages(monkeypatch, verdict)
    with pytest.raises(contract.SkillDependencyContractError):
        find_dependents("alpha", _Store())


def test_dependents_legit_verdict(monkeypatch):
    _fake_packages(monkeypatch, {"outcome": "ok", "indices": [1]})
    assert find_dependents("alpha", _Store()) == [
        {"skill_id": "s2", "name": "beta"}]


def test_params_id_token_fact_survives():
    req = contract.build_request("check", "global_legacy", {
        "exclude_present": True, "exclude_token": 0,
        "records": [{"id_token": 0, "name_token": 2,
                     "api_key": "SECRET"},
                    {"id_token": "SECRET", "name_token": 2}],
        "deps": [{"name_token": 2}]})
    assert req["params"]["records"][0]["id_token"] == 0
    assert "api_key" not in req["params"]["records"][0]
    assert "id_token" not in req["params"]["records"][1]
    assert "SECRET" not in str(req["params"])
