"""avatar-check-d guards: residual shadow/invisible/alias shapes."""
from src.common.mascot_value import (
    collaborators_or_empty, detail_or_empty, detail_text,
    mascot_id_or_none, payload_or_none, persist_path_or_none,
    presentation_verdict_or_none, seen_ids_or_empty)
from src.common.profile_value import avatar_url_or_empty


def test_nfc_and_space_shadow_ids_fold():
    assert mascot_id_or_none("cafe\u0301") == "caf\u00e9"
    assert mascot_id_or_none("a\u00a0b") == "a b"
    assert mascot_id_or_none("a\u3000b") == "a b"
    assert collaborators_or_empty(["cafe\u0301", "caf\u00e9"]) == ["caf\u00e9"]
    assert seen_ids_or_empty(["cafe\u0301", "caf\u00e9"]) == ["caf\u00e9"]
    assert payload_or_none({"cafe\u0301": 1, "caf\u00e9": 2}) is None


def test_noncharacter_and_pure_invisible_rejected():
    assert mascot_id_or_none("a\ufdd0b") is None
    assert mascot_id_or_none("a\ufffeb") is None
    assert mascot_id_or_none("\u0301") is None
    assert mascot_id_or_none("\u200d") is None
    assert detail_text("hi\ufdd0") == ""
    assert detail_text("\u0301") == ""
    # legitimate joiner emoji / accented names survive
    assert mascot_id_or_none("caf\u00e9") == "caf\u00e9"
    assert detail_text("family \U0001f468\u200d\U0001f469") != ""


def test_detail_scan_bounded_not_materialized():
    big = {f"k{i}": i for i in range(5000)}
    big["prompt"] = "late"
    result = detail_or_empty(big)
    assert len(result) <= 1000
    # mascot-check-d: unknown prefix rows no longer mask the
    # known prompt behind them (total bound unchanged).
    assert result["prompt"] == "late"


def test_persist_path_windows_alias_rejected():
    assert persist_path_or_none("CON.json") is None
    assert persist_path_or_none("a.db:ads") is None
    assert persist_path_or_none("a.db.") is None
    assert persist_path_or_none("dir/CON") is None
    assert persist_path_or_none("dir/state.db") == "dir/state.db"
    assert persist_path_or_none("/tmp/state.db") == "/tmp/state.db"


def test_presentation_and_avatar_reserved_shapes():
    verdict = {
        "badge": {"icon": "egg", "tone": "calm"},
        "animation_class": "mascot-anim-idle",
        "reduced_motion_class": "mascot-static",
        "static_badge": "\ufdd0", "detail_keys": []}
    assert presentation_verdict_or_none(verdict, "idle") is None
    verdict["static_badge"] = "ok"
    secret_state = "sk-" + "a" * 40
    assert presentation_verdict_or_none(
        {**verdict, "state": secret_state}, secret_state) is None
    assert avatar_url_or_empty("/v1/workbench/bots/CON/avatar") == ""
    assert avatar_url_or_empty(
        "/v1/workbench/bots/bot-1/avatar", "bot-1") != ""
