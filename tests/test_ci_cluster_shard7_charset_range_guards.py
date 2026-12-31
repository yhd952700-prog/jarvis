"""CI cluster shard7: charset-range notation is not a split secret.

CI 52734254767: the TS skill-draft core refusal
"frontmatter name must be a lowercase slug (a-z, 0-9, -)" was
swallowed whole by failure_text_or_empty (secret-shape judge
false positive on the character-range parenthetical), so the
adapter surfaced only the generic "skill draft core refused"
and three pyyaml frontmatter tests failed.  A parenthesised
character-class range spec is prose, not a credential; a real
labelled secret beside it must still refuse.
"""

from src.common.failure_value import failure_text_or_empty
from src.common.session_value import secret_shaped_text

SLUG_MESSAGE = "frontmatter name must be a lowercase slug (a-z, 0-9, -)"


def test_charset_range_message_survives_failure_text():
    assert failure_text_or_empty(SLUG_MESSAGE) == SLUG_MESSAGE
    assert not secret_shaped_text(SLUG_MESSAGE)


def test_charset_range_variants_are_prose():
    for text in (
        "name must match (a-z, 0-9, _)",
        "frontmatter name must be a lowercase slug (a-z, 0-9)",
    ):
        assert not secret_shaped_text(text), text


def test_labelled_secret_beside_charset_range_still_refuses():
    assert secret_shaped_text(SLUG_MESSAGE + " password: hunter2secret")
    assert failure_text_or_empty(
        SLUG_MESSAGE + " password: hunter2secret") == ""
