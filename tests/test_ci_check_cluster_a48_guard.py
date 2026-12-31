"""ci-check-cluster-a48: lone surrogates must fail closed, not crash.

Probe fed surrogate/huge-digit/Decimal-sNaN/memoryview garbage into
450 *_value modules from a valid baseline (5059 faces, 29664 calls).
The surrogate family crashed with UnicodeEncodeError -- which
OSError-catching callers miss -- in judged_path_text readers
(read_marker/read_bounded/handoff), prune read_bounded_json_dict,
relay secret_equal (docstring: never crashes), env_renewal_days /
env_ttl_seconds name lookup, and download open_fresh_download_file.
Surrogate judgement delegates to policy_value.has_surrogate.
"""
import pytest

from src.common import (
    download_value, handoff_value, prune_value, relay_value,
    renewal_value, ttl_value, upgrade_value,
)

S = "\ud800alpha"


def test_surrogate_path_readers_fail_closed():
    assert upgrade_value.judged_path_text(S) is None
    assert upgrade_value.read_marker_json_file(S) == ("unreadable", None)
    assert upgrade_value.read_bounded_json_file(S) == ("unreadable", None)
    assert handoff_value.read_wrapper_file(S) == ("unreadable", None)
    assert handoff_value.read_notice_file(S) is False
    assert prune_value.read_bounded_json_dict(S, 100) is None
    # normal paths unchanged
    assert upgrade_value.judged_path_text("a/b.json") == "a/b.json"
    assert upgrade_value.read_marker_json_file(
        "no-such-file-a48.json") == ("missing", None)


def test_surrogate_secret_and_env_names_fail_closed():
    assert relay_value.secret_equal(S, "alpha") is False
    assert relay_value.secret_equal("alpha", S) is False
    assert relay_value.secret_equal("alpha", "alpha") is True
    assert renewal_value.env_renewal_days(S, 5) == 5
    assert ttl_value.env_ttl_seconds(S, 5.0) == 5.0


def test_surrogate_download_path_is_unsafe_value_error():
    with pytest.raises(ValueError) as excinfo:
        download_value.open_fresh_download_file(S)
    # UnicodeEncodeError is a ValueError subclass; the unsafe-path
    # verdict must be the plain house ValueError, not the codec crash.
    assert type(excinfo.value) is ValueError
