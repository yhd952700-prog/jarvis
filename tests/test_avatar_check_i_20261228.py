"""avatar-check-i: leet reserved placeholders, labelled
PII/synonym-secret hyphen values, PII payload keys, bare-email
payload value, namespace garbage prefix, wrapped envelope Space.
Probe-proven 2026-12-28; profile/department/tag faces already
refused these shapes, the mascot face rode them."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, judged_avatar_params, judged_avatar_space,
    mascot_event_type_or_none, mascot_id_or_none,
    payload_or_none, persist_path_or_none, seen_ids_or_empty)

LABELLED = [
    "身份证号-110101199001011234", "magic_link-abc123xyz",
    "invite_code-abc123", "取件码-88231", "信用分-750",
    "voter-id-123456", "credit-score-750", "alarm_code-1234",
    "passw0rd", "s3cret", "t0ken",
]
KEEP_IDS = [
    "alice@example.com", "café", "llama3:8b", "read:docs",
    "alice.bob", "mary-ann", "AT&T", "token_count", "author",
    "password-manager", "magic_link", "身份证号",
    "credit score", "my avatar",
]


def test_leet_reserved_placeholder_identity_refused():
    for bad in ("nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert mascot_id_or_none(bad) is None, bad
    assert collaborators_or_empty(["nu11", "n0ne", "alice"]) == ["alice"]
    assert detail_or_empty({"employee_id": "nu11"}) == {}
    assert persist_path_or_none("data/nu11.db") is None
    assert persist_path_or_none("data/human密alice.db") is None
    for keep in KEEP_IDS:
        assert mascot_id_or_none(keep) == keep, keep


def test_labelled_pii_secret_value_refused_every_face():
    for bad in LABELLED:
        assert mascot_id_or_none(bad) is None, bad
        assert mascot_event_type_or_none(bad) is None, bad
        assert detail_text(bad) == "", bad
        assert payload_or_none({"note": bad}) is None, bad
        assert detail_or_empty({"prompt": bad}) == {"prompt": ""}, bad
        assert persist_path_or_none(f"data/{bad}.db") is None, bad
    for text in ("信用分 750", "credit score 750",
                 "voter id 123456", "alarm code 1234"):
        assert detail_text(text) == "", text
    act = activity_or_none({
        "type": "collaborating", "collaborators": ["alice"],
        "task_id": LABELLED[0], "step": LABELLED[0]})
    assert act["task_id"] is None and act["step"] == ""
    for keep in ("password manager", "token count",
                 "负责身份证号核验", "credit score explained",
                 "Weekly report"):
        assert detail_text(keep) == keep, keep
    assert mascot_event_type_or_none("session.open") == "session.open"
    assert persist_path_or_none("data/my avatar.db")
    assert persist_path_or_none("data/café.db")
    assert persist_path_or_none("data/password-manager.db")


def test_pii_keys_dropped_and_bare_email_value_kept():
    for key in ("voter_id", "credit_score", "sexual_orientation",
                "hiv_status", "marriage_certificate", "alarm_code",
                "交易流水号", "电表号"):
        assert payload_or_none({key: "123456"}) == {}, key
        assert detail_or_empty({key: "123456"}) == {}, key
    assert payload_or_none({"author": "alice@example.com"}) == {
        "author": "alice@example.com"}
    assert payload_or_none({"token_count": 3}) == {"token_count": 3}
    assert payload_or_none({"author": "alice"}) == {"author": "alice"}
    assert payload_or_none({"country_code": "CN"}) == {
        "country_code": "CN"}


def test_namespace_garbage_prefix_never_hides_real_rows():
    assert collaborators_or_empty(
        [f"human:alice{n}" for n in range(10001)] + ["bob"]) == ["bob"]
    assert collaborators_or_empty(
        [f"身份证号-{100000000000000000 + n}"
         for n in range(10001)] + ["bob"]) == ["bob"]
    assert seen_ids_or_empty(
        [f"human:alice{n}" for n in range(200001)]
        + ["evt-1"]) == ["evt-1"]


def test_envelope_space_and_params_judged():
    assert judged_avatar_space("[alice]") is None
    assert judged_avatar_space("gl0bal_legacy") is None
    assert judged_avatar_space("nu11") is None
    assert judged_avatar_space("global_legacy") == "global_legacy"
    assert judged_avatar_space("ops") == "ops"
    assert judged_avatar_space("中文空间") == "中文空间"
    assert judged_avatar_params(
        {"author": "身份证号-110101199001011234"}) is None
    assert judged_avatar_params(
        {"nested": {"author": "magic_link-abc123xyz"}}) is None
    assert judged_avatar_params(
        {"voter_id": "123456", "author": "alice"}) == {
            "author": "alice"}
    assert judged_avatar_params(
        {"author": "alice@example.com"}) == {
            "author": "alice@example.com"}
