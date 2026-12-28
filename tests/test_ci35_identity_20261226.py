"""ci35-identity guards: CI 52319353909 identity/upgrade cluster.

Root causes were cross-batch judgement conflicts, not one bug:
reserved-placeholder refusal leaked across faces (free text /
OIDC declaration / bot actor / display name / path target /
2999 release sentinel) and missed on others (n/a separator
fold), plus a random base64 STH signature tripping the generic
secret scan.
"""
import base64
import os


def test_reserved_separator_spelling_refused():
    from src.common.approval_value import _reserved_identity
    from src.common.wall_value import wall_person_or_none

    assert _reserved_identity("n/a") is True
    assert wall_person_or_none("n/a") is None
    assert wall_person_or_none("null corp") == "null corp"


def test_non_identity_faces_keep_ordinary_words():
    from src.common import model_value as m
    from src.common.oauth_value import (
        client_id_or_none, declared_list_or_none)

    assert m.model_text_or_empty("null") == "null"
    assert m.model_id_or_none("null") is None
    assert declared_list_or_none(["code", "none"]) == ["code", "none"]
    assert client_id_or_none("none") is None


def test_targets_path_distinct_bare_shadow_refused():
    from src.common.approval_value import targets_or_none

    assert targets_or_none(["/tmp/ｆｉｌｅ", "/tmp/file"]) == \
        ["/tmp/file", "/tmp/ｆｉｌｅ"]
    assert targets_or_none(["alice", "ａｌｉｃｅ"]) is None


def test_bot_display_name_kept_participants_one_identity():
    from src.common.chat_value import (
        shared_bot_name_or_none, shared_participants_or_empty)

    assert shared_bot_name_or_none("Ａｌｉｃｅ") == "Ａｌｉｃｅ"
    assert shared_participants_or_empty(
        ["Ａｌｉｃｅ", "Alice"]) == ["Ａｌｉｃｅ"]


def test_release_2999_kept_9999_refused():
    from src.common.budget_value import judged_release_row

    row = judged_release_row(
        {"expires_at": "2999-01-01T00:00:00", "extra_cost": 1})
    assert row is not None
    assert row["expires_at"] == "2999-01-01T00:00:00"
    assert judged_release_row(
        {"expires_at": "9999-01-01T00:00:00"}) is None


def test_actor_bot_namespace_only():
    from src.common.permission_value import actor_or_none

    assert actor_or_none("bot:agent-1") == "bot:agent-1"
    assert actor_or_none("agent:alice") is None
    assert actor_or_none("bot:null") is None
    assert actor_or_none("Alice Smith") == "Alice Smith"


def test_signature_judged_as_base64_not_secret_scan():
    from src.common.anchor_value import signature_text_or_none

    for _ in range(50):
        sig = base64.b64encode(os.urandom(384)).decode()
        assert signature_text_or_none(sig) == sig
    assert signature_text_or_none("not base64!!") is None
    assert signature_text_or_none("AA") is None  # non-canonical
    assert signature_text_or_none("") is None
