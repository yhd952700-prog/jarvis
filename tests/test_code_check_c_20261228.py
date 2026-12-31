"""code-check-c guards: presented/stored code spelling judgement.

Code-check first/b (shadow/grouped/encoded presented, stored
hash spellings, duplicate rows, garbage prefix), invite a-g,
totp a-b, pairing a-d, mfa are not redone. This batch covers
residual shapes probe-proven 2026-12-28 where one code face
already folds a spelling and another refuses it, so the same
issued code never matches on the refusing face: variant-hyphen
grouping (invite one-time face folds, digit/backup refuse),
invisible filler/variation-selector inserts (invite strips,
digit refuses), and NBSP/newline padding on
stored hashes (space/tab padding canonicalizes, other
whitespace padding reads dead).
"""
import hashlib

from src.common.invite_value import (
    invite_identity_or_none,
    one_time_code_or_none,
    stored_code_hash_or_empty,
)
from src.common.totp_value import (
    backup_code_canonical_or_none,
    digit_code_or_none,
)

HYPHENS = ("‐", "‑", "‒", "–", "—", "−", "－")


def test_variant_hyphen_grouping_matches_on_all_faces():
    for hyphen in HYPHENS:
        assert digit_code_or_none(
            f"123{hyphen}456", min_len=6, max_len=6) == "123456", hyphen
        assert backup_code_canonical_or_none(
            hyphen.join(
                ("ABCD", "EFGH", "IJKL", "MNOP"))
        ) == "ABCDEFGHIJKLMNOP", hyphen
        assert one_time_code_or_none(
            hyphen.join(("AC", "ABCD", "EFGH"))) == "AC-ABCD-EFGH"
    # Doubled/leading/trailing grouping still refuses.
    assert digit_code_or_none(
        "123--456", min_len=6, max_len=6) is None
    assert digit_code_or_none(
        "-123456", min_len=6, max_len=6) is None
    assert backup_code_canonical_or_none(
        "ABCD--EFGH-IJKL-MNOP") is None


def test_filler_inserts_do_not_split_digit_code():
    for filler in ("⠀", "ㅤ", "ﾠ", "️"):
        assert digit_code_or_none(
            f"123{filler}456", min_len=6, max_len=6) == "123456", filler
    # Bidi controls still refuse, never stripped into a match.
    assert digit_code_or_none(
        "123‮456", min_len=6, max_len=6) is None
    assert digit_code_or_none(
        "12345a", min_len=6, max_len=6) is None


def test_stored_hash_whitespace_padding_canonical():
    from src.common.device_value import secret_hash_or_none
    from src.kernels.identity._accounts import code_matches, hash_code

    code = "AC-ABCD-EFGH-IJKL-MNOP-QRST-UVWX"
    digest = hash_code(code)
    bare = hashlib.sha256(b"12345678").hexdigest()
    for pad in (" ", "\n", "\r\n", "\t", " "):
        assert stored_code_hash_or_empty(
            pad + digest + pad) == digest, repr(pad)
        assert code_matches(code, pad + digest + pad) is True
        assert secret_hash_or_none(pad + bare + pad) == bare, repr(pad)
    # Internal whitespace is not padding; garbage stays dead.
    assert stored_code_hash_or_empty(
        digest[:10] + " " + digest[11:]) == ""
    assert secret_hash_or_none(bare[:10] + " " + bare[11:]) is None


def test_invite_bare_email_identity_keeps():
    # Principal authority keeps a bare email; the invite face
    # refused it via the secret-shape scan (baseline red in
    # invite-check-f). Labelled/secret spellings still refuse.
    assert invite_identity_or_none(
        "alice@example.com") == "alice@example.com"
    assert invite_identity_or_none("alice;bob") is None
