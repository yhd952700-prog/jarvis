"""Skill store residual judgement guards (skill-check 20261227).

Probe-proven before fix: container name/capability items were
str()-ified into records (secret repr stored), enabled="false"
created/set enabled=True, content/origin/version/manifest/
import_report rode unbounded with secret keys, unhashable id
crashed get, and tampered rows rode list/get verbatim.
"""
from __future__ import annotations

import json

import pytest

from src.gateway.skill_store import (
    SkillNotFound, SkillStore, normalize_capabilities, normalize_name,
)

SECRET = "SECRET123"


def _store(tmp_path):
    return SkillStore(str(tmp_path / "skills.json"))


def test_container_text_never_str_ified():
    with pytest.raises(ValueError):
        normalize_name({"api_key": SECRET})
    with pytest.raises(ValueError):
        normalize_capabilities([{"api_key": SECRET}, "read"])
    with pytest.raises(ValueError):
        normalize_name("bad\x00name")


def test_create_flags_and_fields_judged(tmp_path):
    store = _store(tmp_path)
    rec = store.create(
        name="alpha", enabled="false", has_scripts="false",
        version="1.0", content="# Alpha\nDo things.",
        origin="manual")
    assert rec["enabled"] is False
    assert rec["has_scripts"] is False
    assert rec["content"] == "# Alpha\nDo things."
    with pytest.raises(ValueError):
        store.create(name="beta", enabled={"x": 1})
    with pytest.raises(ValueError):
        store.create(name="beta", content={"api_key": SECRET})
    with pytest.raises(ValueError):
        store.create(name="beta", content="x" * 1_000_001)
    with pytest.raises(ValueError):
        store.create(name="beta", origin=["x"])
    with pytest.raises(ValueError):
        store.create(name="beta", version="v" * 100_000)
    assert [r["name"] for r in store.list_records()] == ["alpha"]


def test_create_manifest_and_report_secret_stripped(tmp_path):
    store = _store(tmp_path)
    rec = store.create(
        name="alpha",
        permission_manifest={"actions": ["read"],
                             "api_key": SECRET,
                             "nested": {"token": SECRET}},
        import_report=[{"step": "ok", "api_key": SECRET}])
    blob = json.dumps(rec)
    assert SECRET not in blob
    assert rec["permission_manifest"].get("actions") == ["read"]
    assert rec["import_report"][0].get("step") == "ok"
    # Caller alias must not rewrite the stored record.
    manifest = {"actions": ["read"]}
    rec2 = store.create(name="beta", permission_manifest=manifest)
    manifest["actions"].append("write")
    assert store.get(rec2["id"])["permission_manifest"]["actions"] == ["read"]


def test_set_enabled_and_id_judged(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="alpha", enabled=True)
    assert store.set_enabled(rec["id"], "false")["enabled"] is False
    with pytest.raises(ValueError):
        store.set_enabled(rec["id"], {"x": 1})
    assert store.get(rec["id"])["enabled"] is False
    with pytest.raises(SkillNotFound):
        store.get(["x"])
    with pytest.raises(SkillNotFound):
        store.delete(None)


def test_tampered_rows_cleaned_on_read_not_deleted(tmp_path):
    store = _store(tmp_path)
    good = store.create(name="alpha")
    path = tmp_path / "skills.json"
    doc = json.loads(path.read_text())
    doc["skills"]["bad"] = {
        "id": "bad", "name": {"api_key": SECRET},
        "enabled": "false", "api_key": SECRET,
        "created_at": {"x": 1}, "metadata": {"api_key": SECRET}}
    doc["skills"]["odd"] = {
        "id": "odd", "name": "odd", "enabled": "false",
        "api_key": SECRET, "created_at": "2026-01-01",
        "capabilities": [{"api_key": SECRET}, "read"],
        "metadata": {"api_key": SECRET, "note": "hi"}}
    path.write_text(json.dumps(doc))
    names = [r["name"] for r in store.list_records()]
    assert sorted(names) == ["alpha", "odd"]
    odd = store.get("odd")
    assert odd["enabled"] is False
    assert SECRET not in json.dumps(odd)
    assert odd["capabilities"] == ["read"]
    with pytest.raises(SkillNotFound):
        store.get("bad")
    # Stock bad rows stay on disk (not deleted by a read).
    assert "bad" in json.loads(path.read_text())["skills"]
    assert store.get(good["id"])["name"] == "alpha"
