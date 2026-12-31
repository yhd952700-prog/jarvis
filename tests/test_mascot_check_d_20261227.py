"""Mascot-check-d guards: shadow identity / split secret /
prefix masking / consistency shapes (2026-12-27)."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, epoch_or_none, mascot_id_or_none, payload_or_none,
    persist_path_or_none, presentation_verdict_or_none,
    seen_ids_or_empty)

TOK = "A" * 40


def test_shadow_identity_reserved_pure_filler():
    # Fullwidth is the same id, not a shadow beside ASCII.
    assert mascot_id_or_none("Ａｌｉｃｅ") == "Alice"
    assert collaborators_or_empty(["Ａｌｉｃｅ", "Alice"]) == ["Alice"]
    # Homoglyph / filler spellings are shadow identities.
    assert mascot_id_or_none("аdmin") is None
    assert mascot_id_or_none("alice\u2800") is None
    assert mascot_id_or_none("\u3164") is None
    # Pure punctuation has no substance; symbol/accented keep.
    assert mascot_id_or_none("!!!") is None
    assert mascot_id_or_none("café") == "café"
    assert mascot_id_or_none("★") == "★"
    # Reserved principal spellings never ride as mascot ids.
    for bad in ("role:admin", "ｒｏｌｅ：admin", "principal:alice",
                "human:alice", "global_legacy", "__unassigned__"):
        assert mascot_id_or_none(bad) is None, bad


def test_split_secret_and_shadow_secret_keys():
    assert detail_text(f"waiting sk-|{TOK}") == ""
    assert detail_text("docs/guide: intro") == "docs/guide: intro"
    assert payload_or_none({"note": f"sk-/{TOK}"}) is None
    cleaned = payload_or_none({
        "pass word": "hunter2", "ｐａｓｓｗｏｒｄ": "hunter2",
        "api key": "hunter2", "prompt": "ok"})
    assert cleaned == {"prompt": "ok"}
    # Shadow known keys fold onto the judged key, never beside it.
    detail = detail_or_empty({
        "prompt": "ok", "ｐｒｏｍｐｔ": "shadow",
        "employee_id": "alice", "ｅｍｐｌｏｙｅｅ_id": "mallory"})
    assert detail == {"prompt": "ok", "employee_id": "alice"}


def test_prefix_masking():
    assert collaborators_or_empty([None] * 1000 + ["alice"]) == ["alice"]
    assert seen_ids_or_empty([None] * 100000 + ["evt1"]) == ["evt1"]
    detail = detail_or_empty(
        {f"k{i}": i for i in range(1000)} | {"prompt": "hi"})
    assert detail.get("prompt") == "hi"


def test_consistency_shapes():
    assert repr(epoch_or_none(-0.0)) == "0.0"
    assert payload_or_none({"a": -0.0}) == {"a": 0.0}
    assert repr(payload_or_none({"a": -0.0})["a"]) == "0.0"
    assert payload_or_none({"a": 1e308}) is None
    activity = activity_or_none({
        "type": "ｃｏｌｌａｂｏｒａｔｉｎｇ",
        "collaborators": ["Ａｌｉｃｅ"], "task_id": "t1",
        "step": "go"})
    assert activity["collaborators"] == ["Alice"]
    verdict = presentation_verdict_or_none({
        "badge": {"icon": "ｉｄｌｅ", "tone": "calm"},
        "animation_class": "mascot-anim-idle",
        "reduced_motion_class": "mascot-static",
        "static_badge": "Ｉｄｌｅ", "detail_keys": []}, "idle")
    assert verdict is None
    assert persist_path_or_none("/tmp/ｄｂ.sqlite") is None
    assert persist_path_or_none("/tmp/db.sqlite") == "/tmp/db.sqlite"
