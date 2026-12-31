from src.common import scheduler_value as s


def test_pipe_variant_second_identity_refused():
    for v in ("alice│bob", "alice┃bob", "alice¦bob", "alice❘bob"):
        assert s.label_or_empty(v) == ""
        assert s.judged_job_identity(v, 128) is None
        assert s.judged_schedule_space(v) is None
    for v in ("alice•bob", "alice·bob"):
        assert s.judged_schedule_space(v) is None
    assert s.judged_schedule_space("alice") == "alice"
    assert s.judged_schedule_space("global_legacy") == "global_legacy"
    assert s.label_or_empty("Alice Smith") == "Alice Smith"
    assert s.label_or_empty("modern • calm") == "modern • calm"


def test_space_token_display_refused():
    for v in ("teacher account:alice", "team nu11"):
        assert s.presentation_text(v) == ""
        assert s.event_title_or_empty(v) == ""
        assert s.judged_result_text(v) == "null"
        assert s.judged_error_text(v) == "error details withheld"
    for v in ("token count 5", "bank account explained",
              "password manager notes", "Every day at 9"):
        assert s.presentation_text(v) == v


def test_space_token_params_payload_dropped():
    params = s.judged_schedule_params(
        {"teacher account:alice": 1, "team nu11": 2,
         "author": "a", "x": "teacher account:alice",
         "rows": [{"team nu11": 1, "ok": 2}]})
    assert params == {"author": "a", "x": None,
                      "rows": [{"ok": 2}]}
    payload = s.judged_payload_dict(
        {"teacher account:alice": 1, "author": "a",
         "x": "team nu11"})
    assert payload == {"author": "a", "x": None}
    assert s.judged_enqueue_payload(
        {"team nu11": 1, "author": "a"}) == {"author": "a"}


def test_shadow_key_duplicate_first_wins():
    assert s.judged_payload_dict(
        {"author": "a", "4uthor": "b"}) == {"author": "a"}
    assert s.judged_payload_dict(
        {"author": "a", "a.uthor": "b"}) == {"author": "a"}


def test_token_count_keep_restored():
    assert s.judged_payload_dict({"token_count": 3}) == {
        "token_count": 3}
    assert s.judged_schedule_params({"token_count": 3}) == {
        "token_count": 3}
