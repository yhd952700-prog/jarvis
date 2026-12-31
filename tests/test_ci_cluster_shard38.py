"""ci-cluster shard38: redacted marker is not a secret.

Diagnostics bundle redacts a leaked key to ``sk-***REDACTED***``;
the split-secret scan deleted punctuation and reassembled
``sk-REDACTED`` (8 letters), so secret_shaped flagged the whole
redacted log and log_entries dropped it -- model_health then
reported log_verdict=unknown for an invalid_key log line
(CI 52734254767 test_bundle_classifies_invalid_key_from_logs).
A redaction marker carries no credential; a real split secret
beside it must still refuse.
"""
from src.common.distill_value import secret_shaped
from src.common.grant_value import _split_secret
from src.common.signal_value import log_entries

LINE = ("2026-01-01 10:00:00 INFO model probe failed "
        "provider=openai model=gpt-4o reason=invalid_key "
        "detail=Incorrect API key provided: sk-***REDACTED***")


def test_redacted_marker_not_secret():
    assert _split_secret("sk-***REDACTED***") is False
    assert secret_shaped(LINE) is False
    entries = log_entries({"logs/app.log.txt": LINE})
    assert entries == [("logs/app.log.txt", LINE)]


def test_real_split_secret_still_refused():
    # Separator-split real secret, marker or not, still refuses.
    assert _split_secret("sk-/ abcdefgh12345678") is True
    assert _split_secret("note sk-***REDACTED*** sk-/ abcdefgh12345678") is True
    assert secret_shaped("note sk-/ abcdefgh12345678") is True
