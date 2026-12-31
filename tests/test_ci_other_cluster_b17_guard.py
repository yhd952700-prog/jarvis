"""ci-other-cluster-b17: digit-text int faces vs superscript/huge text.

Probe of src/common judgement faces fed superscript two (U+00B2,
``str.isdigit()`` true but ``int()`` rejects it) and a 5000-digit
string (past the 4300-digit int conversion limit) found 17 crash
faces in 15 files: ``isdigit()`` guards admitted text ``int()``
then crashed on, and uncapped faces hit the conversion limit.
Fix: ``isdecimal()`` (exactly the Nd digits ``int()`` accepts, so
Arabic-Indic digits keep working) plus a length bound on the
previously uncapped faces.  Garbage now reads each face's own
fallback/None/documented ValueError; benign digit text unchanged.
Excluded, recorded: safe_math raises its documented syntax
ValueError; faces that normalize superscript via unicodedata
(dashboard/probation/vision/goal/tag counters) keep that reading.
"""
from __future__ import annotations

import pytest

from src.common import (
    argument_value, chunk_value, confluence_value, download_value,
    env_value, gdrive_value, github_value, gitlab_value, jira_value,
    launch_value, lock_value, quality_value, social_value,
    upgrade_value, wordpress_value, zendesk_value,
)

_SUPER = "\u00b2"
_HUGE = "9" * 5000


def test_superscript_and_huge_digit_text_read_garbage_not_crash():
    for value in (_SUPER, "1" + _SUPER, _HUGE):
        assert argument_value.tool_call_index_or_none(value) is None
        assert chunk_value.sanitized_chunk_index(value, None) == 0
        assert download_value.judged_content_length(value, 7, 10 ** 9) == 7
        assert env_value.parse_env_int_text(value) is None
        assert gdrive_value._size_value(value) is None
        assert github_value.header_int(value) is None
        assert launch_value.judged_port(value) == launch_value.DEFAULT_PORT
        assert lock_value.pid_or_none(value) is None
        assert lock_value.idle_timeout_env_or_none(value) is None
        assert social_value.soc_error_code(value) is None
        assert upgrade_value.judged_port(value) is None


def test_raise_faces_raise_documented_message():
    for value in (_SUPER, _HUGE):
        with pytest.raises(ValueError, match="invalid confluence id"):
            confluence_value.confluence_id_or_raise(value)
        with pytest.raises(ValueError, match="invalid gitlab path"):
            gitlab_value.gitlab_path_or_raise(value)
        with pytest.raises(ValueError, match="invalid jira id"):
            jira_value.jira_positive_id_or_raise(value)
        with pytest.raises(ValueError, match="quality verdict shape invalid"):
            quality_value.verdict_int(value)
        with pytest.raises(ValueError, match="invalid wordpress id"):
            wordpress_value.wp_id_or_raise(value)
        with pytest.raises(ValueError, match="invalid zendesk id"):
            zendesk_value.zendesk_id_or_raise(value)


def test_benign_digit_text_unchanged():
    assert argument_value.tool_call_index_or_none("12") == 12
    assert chunk_value.sanitized_chunk_index("doc#3", None) == 3
    assert confluence_value.confluence_id_or_raise("8080") == "8080"
    assert download_value.judged_content_length("8080", 7, 10 ** 9) == 8080
    assert env_value.parse_env_int_text("-42") == -42
    assert gdrive_value._size_value("8080") == 8080
    assert github_value.header_int("8080") == 8080
    assert gitlab_value.gitlab_path_or_raise("8080") == "8080"
    assert jira_value.jira_positive_id_or_raise("8080") == 8080
    assert launch_value.judged_port("8080") == 8080
    assert lock_value.pid_or_none("8080") == 8080
    assert lock_value.idle_timeout_env_or_none("8080") == 8080
    assert quality_value.verdict_int("-12") == -12
    assert social_value.soc_error_code("190") == 190
    assert upgrade_value.judged_port("8080") == 8080
    assert wordpress_value.wp_id_or_raise("8080") == 8080
    assert zendesk_value.zendesk_id_or_raise("8080") == 8080
    # Arabic-Indic decimal digits were accepted before, still are.
    assert upgrade_value.judged_port("\u0668\u0660\u0668\u0660") == 8080
    assert launch_value.judged_port("\u0668\u0660\u0668\u0660") == 8080
