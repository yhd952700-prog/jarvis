"""ci-check-cluster-a37: garbage text limits judged before compare.

a31-a36 judged NaN/kwonly/central/standalone/bound-named
bounds; the per-integration text faces still compared
``len(text) > limit`` first, so a str/None/complex/bytes/
list/dict/bool/Decimal-NaN/inf limit crashed the judgement
face with TypeError instead of reading each face's existing
garbage form (None / ValueError / ""). Limits are now judged
exact-int before any comparison.
"""
from decimal import Decimal

import pytest

from src.common import (airtable_value, asana_value, box_value,
                        bulk_value, confluence_value, discord_value,
                        dropbox_value, github_value, google_value,
                        inbox_value, integration_value, jira_value,
                        mail_value, microsoft_value, notion_value,
                        publish_value, salesforce_value, slack_value,
                        social_value, workflow_value, wordpress_value,
                        zendesk_value)

GARBAGE = ["x", None, complex(1, 2), b"x", [1], {"a": 1}, True,
           Decimal("NaN"), float("inf"), float("nan")]

RAISE_FACES = [
    airtable_value.airtable_text_or_raise,
    asana_value.asana_text_or_raise,
    box_value.box_text_or_raise,
    confluence_value.confluence_text_or_raise,
    discord_value.discord_text_or_raise,
    dropbox_value.dbx_text_or_raise,
    google_value.gw_text_or_raise,
    jira_value.jira_text_or_raise,
    mail_value.mail_text_or_raise,
    microsoft_value.ms_text_or_raise,
    notion_value.ntn_text_or_raise,
    publish_value.pub_text_or_raise,
    salesforce_value.sf_text_or_raise,
    slack_value.slk_text_or_raise,
    social_value.soc_text_or_raise,
    wordpress_value.wp_text_or_raise,
    zendesk_value.zendesk_text_or_raise,
]


def test_garbage_limits_read_garbage_form():
    for g in GARBAGE:
        for face in RAISE_FACES:
            with pytest.raises(ValueError):
                face("hi", "field", g)
        with pytest.raises(ValueError):
            bulk_value._require_token("tok", "field", g)
        with pytest.raises(ValueError):
            inbox_value._label_or_raise("hi", "field", g)
        with pytest.raises(ValueError):
            inbox_value._text_or_raise("hi", "field", g)
        with pytest.raises(ValueError):
            integration_value.config_text("hi", "field", g)
        with pytest.raises(ValueError):
            github_value.str_list(["a"], "field", g)
        with pytest.raises(ValueError):
            box_value.box_response_json("{}", g)
        assert workflow_value._past_epoch_or_none(
            1.0, future_seconds=g) is None


def test_benign_limits_unchanged():
    for face in RAISE_FACES:
        assert face("hi", "field", 255) == "hi"
        with pytest.raises(ValueError):
            face("x" * 300, "field", 255)
    assert bulk_value._require_token("tok", "field", 128) == "tok"
    assert inbox_value._label_or_raise("hi", "field", 64) == "hi"
    assert integration_value.config_text("hi", "field", 64) == "hi"
    assert github_value.str_list(["a"], "field", 10) == ["a"]
    assert box_value.box_response_json("{}", 1024) == {}
    assert workflow_value._past_epoch_or_none(
        1.0, future_seconds=60) == 1.0
