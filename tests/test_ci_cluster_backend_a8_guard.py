"""Evil list/bytes subclasses must not crash judgement faces.

Exact-type first: a list/bytes subclass hook (__iter__/__bool__/
decode) raised inside ten *_value faces (backend cluster A8 probe,
450 modules). Garbage reads fail-closed; benign values keep.
pkce verifier_strength_facts is excluded: its docstring states the
caller guarantees bounded exact str.
"""
import pytest

from src.common.delivery_value import dedupe_channels
from src.common.env_value import env_text_unsafe
from src.common.gitlab_value import gitlab_strict_json
from src.common.pagerduty_value import pagerduty_strict_json
from src.common.pairing_value import revoked_flag
from src.common.path_value import filler_or_noncharacter
from src.common.publish_value import pub_strict_json
from src.common.step_value import workflow_step_out
from src.common.store_value import clean_row
from src.common.volume_value import rms_volume


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("evil-list-iter")

    def __bool__(self):
        raise RuntimeError("evil-list-bool")


class EvilBytes(bytes):
    def decode(self, *args, **kwargs):
        raise RuntimeError("evil-bytes-decode")


def test_evil_containers_fail_closed_not_crash():
    assert dedupe_channels(EvilList(["a"])) == []
    assert env_text_unsafe(EvilList(["a"])) is True
    assert filler_or_noncharacter(EvilList(["a"])) is True
    assert revoked_flag(EvilList([1])) is True
    assert workflow_step_out(EvilList([1]))["retryable"] is None
    assert clean_row(EvilList([1])) == {}
    assert rms_volume(EvilList([0.5])) == 0.0
    for strict in (gitlab_strict_json, pagerduty_strict_json,
                   pub_strict_json):
        with pytest.raises(ValueError):
            strict(EvilBytes(b"{}"))


def test_benign_values_keep():
    assert env_text_unsafe("abc") is False
    assert filler_or_noncharacter("abc") is False
    assert [revoked_flag(v) for v in (None, False, 0, "", [])] == \
        [False] * 5
    assert revoked_flag("2026-01-01") is True
    assert gitlab_strict_json(b'{"a": 1}') == {"a": 1}
    assert pagerduty_strict_json(b'{"a": 1}') == {"a": 1}
    assert pub_strict_json(b'{"a": 1}') == {"a": 1}
    row = workflow_step_out({"name": "x", "retryable": 1})
    assert row["name"] == "x" and row["retryable"] == 1
    assert clean_row({"allowed": 1}) == {"allowed": 1}
