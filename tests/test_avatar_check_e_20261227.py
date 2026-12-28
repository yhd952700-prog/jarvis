"""avatar-check-e guards: residual shadow/invisible/consistency shapes."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, epoch_or_none, mascot_id_or_none, payload_or_none,
    persist_path_or_none, presentation_verdict_or_none,
    seen_ids_or_empty)
from src.common.profile_value import avatar_url_or_empty


def test_shadow_identity_folds_or_refused():
    # Fullwidth is the same identity, canonicalized (session parity).
    assert mascot_id_or_none("ｊａｒｖｉｓ") == "jarvis"
    assert mascot_id_or_none("alice  smith") == "alice smith"
    # Homoglyph / filler / pure-punctuation spellings are shadow
    # or substanceless identities, never a second avatar/agent.
    assert mascot_id_or_none("jаrvis") is None  # Cyrillic а
    for bad in ("!!!", "⠀", "ㅤ", "￼", "bot⠀", "bot￼"):
        assert mascot_id_or_none(bad) is None, repr(bad)
    # Reserved namespace spellings never pose as an agent/avatar.
    for bad in ("role:admin", "principal:alice", "human:alice",
                "global_legacy", "__unassigned__", "ｒｏｌｅ：admin",
                "role :admin"):
        assert mascot_id_or_none(bad) is None, bad
    # Legitimate faces stay: accented, CJK, star, wildcard-ish key.
    assert mascot_id_or_none("café") == "café"
    assert mascot_id_or_none("贾维斯") == "贾维斯"
    assert mascot_id_or_none("★") == "★"
    # Payload keys share the identity judgement: fullwidth and
    # canonical spellings are one key, never two entries.
    assert payload_or_none({"ａ": 1, "a": 2}) is None
    assert payload_or_none({"ａ": 1}) == {"a": 1}


def test_detail_text_substance_and_filler():
    assert detail_text("!!!") == ""
    assert detail_text("⠀") == ""
    assert detail_text("waiting ⠀") == ""
    assert detail_text("★ waiting") == "★ waiting"
    assert detail_text("café") == "café"


def test_epoch_and_payload_number_consistency():
    assert repr(epoch_or_none(-0.0)) == "0.0"
    judged = payload_or_none({"a": -0.0})
    assert repr(judged["a"]) == "0.0"
    assert payload_or_none({"a": 1e308}) is None
    assert payload_or_none({"a": 1e12}) == {"a": 1e12}


def test_prefix_rows_do_not_mask_real_entries():
    assert collaborators_or_empty([None] * 1000 + ["alice"]) == ["alice"]
    assert seen_ids_or_empty([None] * 100000 + ["evt-1"]) == ["evt-1"]
    stored = {f"\ufdd0{i}": None for i in range(1000)}
    stored["prompt"] = "hello"
    assert detail_or_empty(stored) == {"prompt": "hello"}


def test_activity_and_verdict_evil_and_shadow():
    class EvilStr(str):
        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")

        def __hash__(self):
            return hash("type")

    # Shadow type spelling reads the true activity; evil keys
    # never run hooks or forge the type.
    judged = activity_or_none(
        {"type": "collaborating​", "collaborators": ["alice"]})
    assert judged is not None and judged["collaborators"] == ["alice"]
    assert activity_or_none(
        {EvilStr("type"): "collaborating"}) is None
    verdict = {
        "badge": {"icon": "dot", "tone": "calm"},
        "animation_class": "mascot-anim-idle",
        "reduced_motion_class": "mascot-static",
        "static_badge": "空闲", "detail_keys": [],
        "activity_badge": None}
    assert presentation_verdict_or_none(verdict, "idle") is not None
    punct = {**verdict, "badge": {"icon": "!!!", "tone": "!!!"}}
    assert presentation_verdict_or_none(punct, "idle") is None
    assert presentation_verdict_or_none(
        {**verdict, "static_badge": "!!!"}, "idle") is None
    assert presentation_verdict_or_none(
        {**verdict, EvilStr("state"): "idle"}, "idle") is None


def test_persist_path_and_avatar_url_shadow():
    assert persist_path_or_none("/tmp/jarvis.db") == "/tmp/jarvis.db"
    assert persist_path_or_none("/tmp/ｄｂ.sqlite") is None
    assert persist_path_or_none("/tmp/jаrvis.db") is None
    assert persist_path_or_none("/tmp/⠀.db") is None
    assert persist_path_or_none("/tmp/!!!") is None
    # Fullwidth segment is the same Bot (stored spelling kept,
    # profile-check-d contract); homoglyph/punct/filler/reserved
    # segments are never this Bot's stable path.
    url = "/v1/workbench/bots/ｂｏｔ１/avatar"
    assert avatar_url_or_empty(url, "bot1") == url
    assert avatar_url_or_empty(
        "/v1/workbench/bots/jаrvis/avatar", "jarvis") == ""
    for segment in ("!!!", "⠀", "role:admin", "global_legacy"):
        assert avatar_url_or_empty(
            f"/v1/workbench/bots/{segment}/avatar") == "", segment
    assert avatar_url_or_empty(
        "/v1/workbench/bots/bot-1/avatar", "bot-1") != ""
