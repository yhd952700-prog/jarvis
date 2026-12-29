"""code-check-d guards: presented/stored code spelling judgement.

Code-check first/b/c (shadow/grouped/encoded presented,
variant-hyphen/filler, stored hash spellings, duplicate
rows, garbage prefix), invite a-g, totp a-b, pairing a-d,
mfa are not redone. This batch covers residual shapes
probe-proven 2026-12-29: line-wrap whitespace grouping
refused on digit/backup faces while tab/Zs grouping is
tolerated (and backup silently folded U+2028 even doubled
or at the edge), enclosing/keycap/parenthesised shadow
digits refused while circled/superscript digits fold,
parenthesised/small-caps letters refused on backup and
one-time faces while circled letters fold and the invite
prefix face folds small caps, and filler/VS/zero-width
inserts in a stored sha256 hash reading dead on the
invite face and verbatim-never-matching on the device
face while presented faces strip the same inserts.
"""
import hashlib

from src.common.device_value import secret_hash_or_none
from src.common.invite_value import (
    one_time_code_or_none,
    stored_code_hash_or_empty,
)
from src.common.totp_value import (
    backup_code_canonical_or_none,
    digit_code_or_none,
)

WRAPS = ("\n", "\r", "\r\n", "\v", "\f", "\x85", "\u2028", "\u2029")


def test_line_wrap_grouping_matches_on_digit_and_backup():
    for wrap in WRAPS:
        assert digit_code_or_none(
            f"123{wrap}456", min_len=6, max_len=6) == "123456", repr(wrap)
        assert backup_code_canonical_or_none(
            wrap.join(("ABCD", "EFGH", "IJKL", "MNOP"))
        ) == "ABCDEFGHIJKLMNOP", repr(wrap)
    # Doubled/edge grouping still refuses, U+2028 included.
    assert digit_code_or_none(
        "123\n\n456", min_len=6, max_len=6) is None
    assert backup_code_canonical_or_none(
        "ABCD\u2028\u2028EFGH-IJKL-MNOP") is None
    assert backup_code_canonical_or_none(
        "\u2028ABCD-EFGH-IJKL-MNOP") == "ABCDEFGHIJKLMNOP"
    assert backup_code_canonical_or_none(
        "ABCD\u2028-EFGH-IJKL-MNOP") is None


def test_enclosing_and_parenthesised_shadow_digits_fold():
    assert digit_code_or_none(
        "1\ufe0f\u20e32\ufe0f\u20e33\ufe0f\u20e34\ufe0f\u20e35\ufe0f\u20e36\ufe0f\u20e3", min_len=6, max_len=6) == "123456"
    assert digit_code_or_none(
        "1\u20dd2\u20dd3\u20dd4\u20dd5\u20dd6\u20dd", min_len=6, max_len=6) == "123456"
    assert digit_code_or_none(
        "⑴⑵⑶⑷⑸⑹", min_len=6, max_len=6) == "123456"
    assert digit_code_or_none(
        "⒈⒉⒊⒋⒌⒍", min_len=6, max_len=6) == "123456"
    # A leading combining mark has no digit to ride; letters
    # and roman numerals still refuse.
    assert digit_code_or_none(
        "\u030112345", min_len=6, max_len=6) is None
    assert digit_code_or_none(
        "ⅠⅡⅢⅣⅤⅥ", min_len=6, max_len=6) is None


def test_parenthesised_and_small_caps_letters_fold():
    assert backup_code_canonical_or_none(
        "⒜⒝⒞⒟-⒠⒡⒢⒣-⒤⒥⒦⒧-⒨⒩⒪⒫") == "ABCDEFGHIJKLMNOP"
    assert backup_code_canonical_or_none(
        "ᴀʙᴄᴅ-ᴇꜰɢʜ-ɪᴊᴋʟ-ᴍɴᴏᴘ") == "ABCDEFGHIJKLMNOP"
    assert one_time_code_or_none(
        "⒜⒞-⒜⒝⒞⒟-⒠⒡⒢⒣") == "AC-ABCD-EFGH"
    assert one_time_code_or_none(
        "ᴀᴄ-ᴀʙᴄᴅ-ᴇꜰɢʜ") == "AC-ABCD-EFGH"
    # ß expansion still refuses, never mints a spelling.
    assert backup_code_canonical_or_none(
        "ßBCD-EFGH-IJKL-MNOP") is None


def test_stored_hash_filler_inserts_canonical():
    digest = hashlib.sha256(b"12345678").hexdigest()
    for insert in ("\u2800", "\ufe0f", "\u200b", "\u00ad", "\u2060"):
        stored = digest[:10] + insert + digest[10:]
        assert stored_code_hash_or_empty(
            "sha256:" + stored) == "sha256:" + digest, repr(insert)
        assert secret_hash_or_none(stored) == digest, repr(insert)
        assert stored_code_hash_or_empty(
            insert + "sha256:" + digest + insert
        ) == "sha256:" + digest, repr(insert)
    # Bidi controls still refuse, never stripped into a match.
    assert stored_code_hash_or_empty(
        "sha256:" + digest[:10] + "\u202e" + digest[10:]) == ""
    assert secret_hash_or_none(
        digest[:10] + "\u202e" + digest[10:]) is None
