"""Participant-check-d guards: slash/dot namespace second
identity, reserved variants, garbage hiding/inflate, shadow
row keys, fullwidth human: display prefix."""


def test_namespace_separator_second_identity_refused():
    from src.common.chat_value import (
        shared_bot_name_or_none, shared_owner_or_none)
    from src.common.human_value import judged_participant_id
    for name in ("tenant/alice", "tenant.alice", "tenant|alice",
                 "org/alice", "workspace.alice", "租户/alice",
                 "空间.alice", "department/alice", "dept:alice",
                 "channel:alice", "speaker:alice",
                 "participant:alice", "participant/alice",
                 "用户:alice", "参与者/alice", "t3nant/alice",
                 "account.alice", "actor/alice"):
        assert judged_participant_id(name) is None, name
        assert shared_bot_name_or_none(name) is None, name
        assert shared_owner_or_none(name) is None, name
    # Legit names / dotted labels keep.
    for name in ("Alice Smith", "alice/bob", "docs/guide",
                 "read:docs", "llama3:8b", "team-alice",
                 "tenant alice", "café", "alice@example.com"):
        assert judged_participant_id(name) == name, name


def test_reserved_variants_and_human_display_prefix():
    from src.common.chat_value import shared_bot_name_or_none
    from src.common.human_value import judged_participant_id
    for name in ("global legacy", "global-legacy",
                 "global.legacy", "global/legacy",
                 "globallegacy", "GLOBAL_LEGACY"):
        assert judged_participant_id(name) is None, name
        assert shared_bot_name_or_none(name) is None, name
    # Fullwidth human: prefix folds to the one participant,
    # never displays as a second namespace identity.
    assert judged_participant_id("human：alice") == "alice"
    assert shared_bot_name_or_none("human：alice") == "alice"
    assert shared_bot_name_or_none("ｈｕｍａｎ：alice") == "alice"
    # Fullwidth display name itself keeps (ci35/thread-c).
    assert shared_bot_name_or_none("ａｌｉｃｅ") == "ａｌｉｃｅ"


def test_garbage_never_hides_or_inflates_participants():
    from src.common.chat_value import shared_participants_or_empty
    from src.common.human_value import (
        clean_participant_rows, clean_responsible_rows)
    # Garbage said tail hid the real turn (raw last-50 slice).
    rows = clean_participant_rows({"participants": {"alice": {
        "said": [{"text": "real"}] + [{"text": ""}] * 60
        + [{"x": 1}] * 60}}})
    assert rows[0]["said_count"] == 1
    assert rows[0]["last_said"] == "real"
    # Duplicate spellings merging inflated said_count past the
    # writer's per-person 50 cap.
    people = {"alice" + " " * i: {"said": [{"text": "x"}] * 50}
              for i in range(20)}
    rows = clean_participant_rows({"participants": people})
    assert rows[0]["said_count"] == 50
    # Garbage prefix hid real responsible / shared participants.
    assert clean_responsible_rows(["!!!"] * 10000 + ["alice"]) \
        == ["alice"]
    assert shared_participants_or_empty(
        ["!!!"] * 1000 + ["alice"]) == ["alice"]


def test_shadow_row_keys_judged_same_field():
    from src.common.human_value import clean_participant_rows
    rows = clean_participant_rows({"Participants": {"alice": {
        "Said": [{"Text": "shadow"}], "Responsible": ["bob"]}}})
    assert rows == [{"name": "alice", "said_count": 1,
                     "last_said": "shadow",
                     "responsible": ["bob"]}]
    # Exact + shadow datasets merge, never silently drop one.
    rows = clean_participant_rows({
        "participants": {"alice": {"said": [{"text": "a"}]}},
        "【participants】": {"alice": {"said": [{"text": "b"}]},
                             "bob": {"said": [{"text": "c"}]}}})
    by_name = {row["name"]: row for row in rows}
    assert by_name["alice"]["said_count"] == 2
    assert by_name["bob"]["said_count"] == 1
