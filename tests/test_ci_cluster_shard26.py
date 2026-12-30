"""ci-cluster shard26: early benign-shape returns bypassed the
labelled authority -- spaced uppercase-code masking hid the
value after a label (voter id: ABC123456) and slash-segment
judging hid slash-labelled values (magic/link/<value>)."""
from src.common import session_value as sv

S = "AbC123xYz9QwErTyUiOpAsDfGhJk"


def test_spaced_labelled_uppercase_value_refused():
    for text in ("voter id: ABC123456", "passport: AB1234567",
                 "national id: ABC123456", "voter id ABC123456"):
        assert sv.session_preview_or_none(text) is None, text
        assert sv.session_label_or_none(text, 200) is None, text
    for text in ("status: OK123", "error code: E12345",
                 "run 550e8400-e29b-41d4-a716-446655440000 done",
                 "voter id explained", "emergency contact list"):
        assert sv.session_preview_or_none(text) == text, text


def test_slash_labelled_value_refused():
    for text in (f"magic/link/{S}", f"invite/code/{S}",
                 "voter/ABC123456", "passport/AB1234567"):
        assert sv.session_label_or_none(text, 200) is None, text
        assert sv.session_preview_or_none(text) is None, text
    for text in ("docs/token/guide.md", "magic/link/guide"):
        assert sv.session_label_or_none(text, 200) == text, text
