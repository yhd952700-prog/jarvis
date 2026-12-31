"""ci-cluster shard27: identity labels with all-alpha values
(voter id: ABCDEFGH / passport/ABCDEFG) rode preview/label
while digit-bearing values already refused (shard26 residual:
labelled authority value gate required a digit)."""
from src.common import session_value as sv


def test_identity_label_alpha_value_refused():
    for text in ("voter id: ABCDEFGH", "voter id: abcdefgh",
                 "passport: ABCDEFG", "national id: ABCDEFGH",
                 "voter/ABCDEFGH", "passport/ABCDEFG"):
        assert sv.session_preview_or_none(text) is None, text
        assert sv.session_label_or_none(text, 200) is None, text
    for text in ("voter id explained", "passport photo",
                 "passport: photo", "docs/passport/guide.md",
                 "status: OKAY", "error code: FAILED"):
        assert sv.session_preview_or_none(text) == text, text
