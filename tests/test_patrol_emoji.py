from src.common.emoji_text import (
    demojize_text,
    emojize_text,
    list_emojis,
    strip_emojis,
)


def test_emoji_sequences():
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467\u200d\U0001f466"
    flag = "\U0001f1ed\U0001f1f0"
    heart = "\u2764\ufe0f"
    thumb = "\U0001f44d\U0001f3fd"
    text = f"hi {family} {flag} {heart} {thumb}"
    found = list_emojis(text)
    assert [item[2] for item in found] == [family, flag, heart, thumb]
    assert found[0][:2] == (3, 3 + len(family))
    assert found[2][3] == "red_heart"
    assert demojize_text(heart) == ":red_heart:"
    assert emojize_text(":red_heart:") == heart
    assert strip_emojis(text) == "hi    "
    assert list_emojis("plain text") == []


def test_round_trip():
    text = "ok \U0001f600 done"
    assert emojize_text(demojize_text(text)) == text


def test_fail_closed():
    assert list_emojis(None) is None
    assert list_emojis(123) is None
    assert demojize_text(b"abc") is None
    assert emojize_text("a" * 100001) is None
    assert strip_emojis(object()) is None
