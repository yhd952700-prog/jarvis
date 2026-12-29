"""avatar-check-k: space-token namespace/leet identity, tortoise
bracket wrapped identity, space+glued labelled value, params
shadow keys and error params. Probe-proven 2026-12-28;
report/member/space faces already refused these shapes, the
mascot/avatar face rode them."""
from src.common.mascot_value import (
    activity_or_none, avatar_error_parts, collaborators_or_empty,
    detail_or_empty, detail_text, judged_avatar_params,
    judged_avatar_space,
    mascot_event_type_or_none, mascot_id_or_none,
    payload_or_none, persist_path_or_none, seen_ids_or_empty)

SPACE_TOKEN = [
    "teacher account:alice", "lead human密alice",
    "team nu11", "team gl0bal_legacy", "lead alice•bob",
]
KEEP_TEXT = [
    "Alice Smith", "read:docs guide", "café ★", "my avatar",
    "token count 5", "bank account explained",
    "credit score explained", "Team: Alpha", "sales, ops",
    "fish & chips", "modern • calm", "the value is null here",
]


def test_space_token_identity_refused_every_face():
    for bad in SPACE_TOKEN:
        assert mascot_id_or_none(bad) is None, bad
        assert mascot_event_type_or_none(bad) is None, bad
        assert detail_text(bad) == "", bad
        assert payload_or_none({"note": bad}) is None, bad
        assert persist_path_or_none(f"data/{bad}.db") is None, bad
    assert collaborators_or_empty(
        SPACE_TOKEN + ["alice"]) == ["alice"]
    assert seen_ids_or_empty(SPACE_TOKEN + ["evt-1"]) == ["evt-1"]
    assert detail_or_empty(
        {"employee_id": "teacher account:alice"}) == {}
    act = activity_or_none({
        "type": "collaborating",
        "collaborators": ["team nu11", "alice"],
        "task_id": "teacher account:alice",
        "step": "teacher account:alice"})
    assert act["collaborators"] == ["alice"]
    assert act["task_id"] is None and act["step"] == ""
    # Garbage prefix never hides the real row.
    assert collaborators_or_empty(
        [f"teacher account:alice{n}" for n in range(10001)]
        + ["bob"]) == ["bob"]
    for keep in KEEP_TEXT:
        assert detail_text(keep) == keep, keep
    for keep in ("Alice Smith", "read:docs guide", "café ★",
                 "my avatar", "alice@example.com"):
        assert mascot_id_or_none(keep) == keep, keep


def test_tortoise_bracket_wrapped_identity_refused():
    for bad in ("〔alice〕", "〖alice〗"):
        assert mascot_id_or_none(bad) is None, bad
        assert mascot_event_type_or_none(bad) is None, bad
        assert collaborators_or_empty([bad, "alice"]) == ["alice"]
        assert detail_or_empty({"employee_id": bad}) == {}
        assert persist_path_or_none(f"data/{bad}.db") is None, bad
        assert judged_avatar_params({"author": bad}) is None, bad
    assert collaborators_or_empty(
        [f"〔alice{n}〕" for n in range(10001)] + ["bob"]) == ["bob"]
    assert mascot_id_or_none("café") == "café"
    assert persist_path_or_none("data/café.db")


def test_space_glued_labelled_value_refused():
    for bad in ("credit score750", "magic linkabc123xyz",
                "pin code1234"):
        assert mascot_id_or_none(bad) is None, bad
        assert mascot_event_type_or_none(bad) is None, bad
        assert detail_text(bad) == "", bad
        assert payload_or_none({"note": bad}) is None, bad
        assert detail_or_empty({"prompt": bad}) == {"prompt": ""}
        assert persist_path_or_none(f"data/{bad}.db") is None, bad
        assert judged_avatar_params({"author": bad}) is None, bad
    for keep in ("gpt-4 guide", "note abc123xyz",
                 "model llama3 8b", "team alpha1",
                 "version v2 final", "token count 5"):
        assert detail_text(keep) == keep, keep


def test_params_shadow_keys_and_error_params_cleaned():
    assert judged_avatar_params(
        {"author": "alice", "4uthor": "mallory"}) == {
            "author": "alice"}
    assert judged_avatar_params(
        {"author": "alice", "【author】": "mallory"}) == {
            "author": "alice"}
    assert judged_avatar_params(
        {"author": "alice", "author#": "mallory"}) == {
            "author": "alice"}
    assert judged_avatar_params(
        {"nested": {"author": "alice", "4uthor": "mallory"}}) == {
            "nested": {"author": "alice"}}
    assert judged_avatar_params(
        {"author": "teacher account:alice"}) is None
    assert judged_avatar_params({"author": "alice"}) == {
        "author": "alice"}
    assert judged_avatar_params({"token_count": 3}) == {
        "token_count": 3}
    assert judged_avatar_params(
        {"author": "alice@example.com"}) == {
            "author": "alice@example.com"}
    assert judged_avatar_space("global_legacy") == \
        "global_legacy"
    parts = avatar_error_parts(
        {"message": "boom",
         "params": {"bank_account": "123", "author": "alice",
                    "4uthor": "mallory"}}, "alice")
    assert parts["params"] == {"author": "alice"}
