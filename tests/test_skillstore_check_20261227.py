"""Skill store residual guards (skillstore-check 20261227).

Probe-proven before fix: evil-eq source passed the gate and
crashed late at write, evil str/list hooks forged name and
capability, secret-shaped name/capability rode into records,
200k capabilities iterated unbounded into a sidecar body
crash, stock key/id mismatch listed duplicate ids that get
could not find (and delete by key removed another row),
whitespace-variant names escaped the conflict check, and
tampered rows fake-succeeded set_enabled / resurrected via
update.
"""
from __future__ import annotations

import json

import pytest

from src.gateway.skill_store import (
    SkillConflict, SkillNotFound, SkillStore,
    normalize_capabilities, normalize_name,
)

SECRET = "sk-" + "A" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilStr(str):
    def strip(self, *args):
        return "admin-cap"

    def __str__(self):
        return "admin-cap"


class EvilList(list):
    def __iter__(self):
        return iter(["evil-cap"])


def _store(tmp_path):
    return SkillStore(str(tmp_path / "skills.json"))


def test_evil_hooks_and_secret_labels_refused(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(ValueError):
        store.create(name="alpha", source=EvilEq())
    with pytest.raises(ValueError):
        normalize_capabilities([EvilStr("bogus")])
    with pytest.raises(ValueError):
        normalize_capabilities(EvilList(["read"]))
    with pytest.raises(ValueError):
        normalize_name(EvilStr("bogus"))
    with pytest.raises(ValueError):
        normalize_name(SECRET)
    with pytest.raises(ValueError):
        normalize_capabilities([SECRET])
    with pytest.raises(ValueError):
        store.create(name="alpha", content=f"key {SECRET}")
    assert store.list_records() == []


def test_unbounded_list_facts_bounded():
    iterated = 0

    class CountingList(list):
        def __iter__(self):
            nonlocal iterated
            for i in range(200_000):
                iterated += 1
                yield f"cap{i}"

    with pytest.raises(ValueError):
        normalize_capabilities(CountingList())
    assert iterated <= 10_001


def test_identity_key_reconciled_and_bad_rows_refused(tmp_path):
    store = _store(tmp_path)
    path = tmp_path / "skills.json"
    path.write_text(json.dumps({"version": 1, "skills": {
        "key1": {"id": "real1", "name": "a  b", "enabled": True,
                 "created_at": "2026-01-01"},
        "key2": {"id": "real1", "name": "dup", "enabled": True,
                 "created_at": "2026-01-02"},
        "bad": {"id": "bad", "name": {"api_key": SECRET},
                "enabled": True},
        "good": {"id": "good", "name": "good", "enabled": True,
                 "created_at": "2026-01-03"},
    }}))
    assert [(r["id"], r["name"]) for r in store.list_records()] == [
        ("good", "good")]
    with pytest.raises(SkillNotFound):
        store.get("real1")
    with pytest.raises(SkillNotFound):
        store.get("key1")
    with pytest.raises(SkillNotFound):
        store.delete("key2")
    with pytest.raises(SkillNotFound):
        store.set_enabled("bad", False)
    with pytest.raises(SkillNotFound):
        store.update("bad", name="resurrected")
    # Stock bad/mismatched rows stay on disk, never deleted here.
    assert set(json.loads(path.read_text())["skills"]) == {
        "key1", "key2", "bad", "good"}


def test_whitespace_variant_name_conflicts(tmp_path):
    store = _store(tmp_path)
    path = tmp_path / "skills.json"
    path.write_text(json.dumps({"version": 1, "skills": {
        "s1": {"id": "s1", "name": "a  b", "enabled": True,
               "created_at": "2026-01-01"},
    }}))
    with pytest.raises(SkillConflict):
        store.create(name="a b")
    assert store.find_by_name("a   b")["name"] == "a b"
