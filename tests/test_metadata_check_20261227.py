"""metadata-check: skill metadata/frontmatter shapes fail-closed."""
import json

import pytest

from src.gateway.skill_store import SkillStore


def _store(tmp_path):
    return SkillStore(str(tmp_path / "skills.json"))


def test_create_metadata_secret_unbounded_alias(tmp_path):
    store = _store(tmp_path)
    meta = {"api_key": "SECRET123", "nested": {"token": "T"},
            "big": "x" * 200000, "ok": "v"}
    rec = store.create(name="a", metadata=meta)
    meta["ok"] = "mutated"
    text = (tmp_path / "skills.json").read_text()
    assert "SECRET123" not in text and '"T"' not in text
    assert len(text) < 20000
    assert rec["metadata"]["ok"] == "v"
    assert store.get(rec["id"])["metadata"]["ok"] == "v"


def test_create_nonjson_metadata_no_crash_no_partial(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="b", metadata={"bad": object(), "n": float("nan")})
    assert rec["metadata"]["bad"] is None
    json.loads((tmp_path / "skills.json").read_text())


def test_create_raw_frontmatter_judged(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="c", raw_frontmatter={
        "password": "P", "name": "x", "bad": object()})
    assert "P" not in (tmp_path / "skills.json").read_text()
    assert rec["raw_frontmatter"]["name"] == "x"


def test_set_metadata_judged(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="d")
    out = store.set_metadata(rec["id"], {
        "api_key": "S2", "approval_status": "ok", "bad": object()})
    assert "S2" not in (tmp_path / "skills.json").read_text()
    assert out["metadata"]["approval_status"] == "ok"
    with pytest.raises(ValueError):
        store.set_metadata(rec["id"], {"k\nx": 1})
    with pytest.raises(ValueError):
        store.set_metadata(rec["id"], "nope")


def test_append_metadata_list_judged(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="e")
    out = store.append_metadata_list(
        rec["id"], "rows", {"api_key": "S3", "v": 1}, keep=2)
    assert "S3" not in (tmp_path / "skills.json").read_text()
    assert out["metadata"]["rows"] == [{"v": 1}]
    for bad_item, bad_keep in (("x", 2), ({"v": 1}, "x"),
                               ({"v": 1}, True), ({"v": 1}, -1),
                               ({"v": 1}, 0)):
        with pytest.raises(ValueError):
            store.append_metadata_list(rec["id"], "rows", bad_item,
                                       keep=bad_keep)
    with pytest.raises(ValueError):
        store.append_metadata_list(rec["id"], "k\nx", {"v": 1})


def test_stored_tampered_metadata_cleaned_on_write(tmp_path):
    store = _store(tmp_path)
    rec = store.create(name="f")
    doc = json.loads((tmp_path / "skills.json").read_text())
    doc["skills"][rec["id"]]["metadata"] = {
        "api_key": "OLDSECRET", "rows": "abc", "keep": 1}
    (tmp_path / "skills.json").write_text(json.dumps(doc))
    out = store.set_metadata(rec["id"], {"new": 2})
    assert "OLDSECRET" not in (tmp_path / "skills.json").read_text()
    assert out["metadata"]["keep"] == 1
    out = store.append_metadata_list(rec["id"], "rows", {"v": 9})
    assert out["metadata"]["rows"] == [{"v": 9}]
