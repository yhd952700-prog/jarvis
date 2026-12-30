from src.common.word_stem import stem_words


def test_stem_words_english():
    assert stem_words(["running", "runs", "ponies", "caresses"]) == {
        "language": "english",
        "stems": ["run", "run", "poni", "caress"],
    }
    assert stem_words(["RUNNING"])["stems"] == ["run"]
    assert stem_words(("happily",))["stems"] == ["happili"]


def test_stem_words_other_language():
    result = stem_words(["häuser"], language="german")
    assert result == {"language": "german", "stems": ["haus"]}


def test_stem_words_fail_closed():
    assert stem_words([]) is None
    assert stem_words("running") is None
    assert stem_words([""]) is None
    assert stem_words(["hello world"]) is None
    assert stem_words(["123"]) is None
    assert stem_words(["..."]) is None
    assert stem_words([None]) is None
    assert stem_words([b"running"]) is None
    assert stem_words([" running"]) is None
    assert stem_words(["x" * 129]) is None
    assert stem_words(["running"] * 1001) is None
    assert stem_words(["running"], language="klingon") is None
    assert stem_words(["running"], language="ENGLISH") is None
    assert stem_words(["running"], language=None) is None
    assert stem_words(None) is None
