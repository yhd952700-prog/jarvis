"""worldmodel-check guards: docs/WORLDMODEL-CHECK-20261226.md"""
from datetime import datetime, timedelta, timezone

import pytest

from src.ai.perception import PerceptionObservation, WorldModel
from src.intelligence import IntelError
from src.intelligence.causal_world import causal_check, state_sandbox

S = "space-a"


def _obs(oid="o1", entity="alice", attrs=None, rels=None, ts=None):
    return PerceptionObservation(
        id=oid, source="text",
        timestamp=ts or datetime.now(timezone.utc),
        entity=entity, attributes=attrs or {},
        relations=rels or [], state="UNDERSTOOD", confidence=1.0)


def test_causal_false_flags_and_same_treatment_outcome():
    out = causal_check(
        S, edges=[["a", "b"]], treatment="a", outcome="b",
        confounders_declared="false", sample_count=100,
        refutation_done="false")
    assert out["identifiable"] is False
    assert "confounders_not_declared" in out["reasons"]
    assert "refutation_not_done" in out["reasons"]
    with pytest.raises(IntelError):
        causal_check(
            S, edges=[["a", "b"]], treatment="a", outcome=" a ",
            confounders_declared=True, sample_count=100,
            refutation_done=True)


def test_causal_node_names_normalised_and_bounded():
    out = causal_check(
        S, edges=[[" a ", "b"]], treatment="a", outcome="b",
        confounders_declared=True, sample_count=100,
        refutation_done=True)
    assert out["identifiable"] is True
    for edges in ([["a" * 201, "b"]], [["a\nb", "c"]],
                  [[f"n{i}", f"n{i + 1}"] for i in range(2001)]):
        with pytest.raises(IntelError):
            causal_check(
                S, edges=edges, treatment="a", outcome="b",
                confounders_declared=True, sample_count=100,
                refutation_done=True)


def test_sandbox_bare_guard_key_and_unknown_guard():
    with pytest.raises(IntelError):
        state_sandbox(
            S, initial={"cash": 5},
            transitions=[{"deltas": {"cash": -10}}],
            nonnegative_keys="cash")
    with pytest.raises(IntelError):
        state_sandbox(
            S, initial={"cash": 5}, transitions=[],
            nonnegative_keys=["cahs"])
    with pytest.raises(IntelError):
        state_sandbox(
            S, initial={"cash": 5}, transitions=[],
            nonnegative_keys=[["cash"]])


def test_sandbox_keys_bounded_no_collision_finite_result():
    for initial in ({1: 10, "1": 20}, {"": 1}, {"k" * 201: 1},
                    {"a\nb": 1}, {f"k{i}": 1 for i in range(201)}):
        with pytest.raises(IntelError):
            state_sandbox(S, initial=initial, transitions=[])
    with pytest.raises(IntelError):
        state_sandbox(
            S, initial={"x": 1e308},
            transitions=[{"deltas": {"x": 1e308}}])
    with pytest.raises(IntelError) as exc:
        state_sandbox(
            S, initial={"x": 1},
            transitions=[{"deltas": {"y\nFORGED" * 5000: 1}}])
    assert len(str(exc.value)) < 300
    assert "\n" not in str(exc.value)
    with pytest.raises(IntelError):
        state_sandbox(
            S, initial={"x": 1},
            transitions=[{"deltas": {"x": 1}}] * 2001)


def test_world_model_snapshot_alias_and_duplicate_apply():
    wm = WorldModel()
    obs = _obs(attrs={"n": 1}, rels=[{
        "subject": "alice", "predicate": "knows", "object": "bob",
        "source_observation": "forged"}])
    wm.apply(obs)
    wm.apply(obs)
    obs.entity = "mallory"
    obs.attributes["n"] = 999
    obs.id = "forged"
    assert wm.state()["event_count"] == 1
    assert wm.state()["relationship_count"] == 1
    assert wm.events()[0].id == "o1"
    assert wm.events()[0].entity == "alice"
    assert wm.events()[0].attributes == {"n": 1}
    assert wm.relationships()[0]["source_observation"] == "o1"


def test_world_model_relations_judged_and_entity_no_truncation_merge():
    wm = WorldModel()
    wm.apply(_obs(rels=[
        {}, {"subject": ["a"], "predicate": 123, "object": "b"},
        {"subject": "a", "predicate": "p", "object": "b"}]))
    assert wm.relationships() == [{
        "subject": "a", "predicate": "p", "object": "b",
        "source_observation": "o1"}]
    wm2 = WorldModel()
    for suffix in ("A", "B"):
        wm2.apply(_obs(oid=suffix, entity="e" * 200 + suffix,
                       attrs={suffix: 1}))
    # Overlong entity identities read unknown, never merge by
    # truncation into one entity carrying both attribute sets.
    assert wm2.entities() == []
    assert wm2.state()["event_count"] == 2


def test_world_model_last_seen_utc_normalised_mutated_fields():
    wm = WorldModel()
    noon_utc = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    wm.apply(_obs(oid="1", entity="e", ts=noon_utc))
    obs = _obs(oid="2", entity="e", ts=noon_utc)
    # Same instant written +08:00; lexical compare previously
    # moved last_seen to the +08 string.
    obs.timestamp = datetime(
        2026, 1, 1, 20, tzinfo=timezone(timedelta(hours=8)))
    wm.apply(obs)
    assert wm.entities()[0]["last_seen"] == noon_utc.isoformat()
    obs2 = _obs(oid="3", entity="e", ts=noon_utc)
    obs2.timestamp = "garbage"
    obs2.state = "BOGUS"
    obs2.confidence = "0.9"
    wm.apply(obs2)
    assert wm.events()[-1].state == "NEW"
    assert wm.events()[-1].confidence == 0.0
    assert wm.entities()[0]["last_seen"] >= noon_utc.isoformat()
