import pytest
from plugins.lorem.lorem_ipsum_plugin import LoremIpsumPlugin
from plugins.pronounceable.pronounceable_plugin import PronounceablePlugin

@pytest.fixture()
def lorem():
    p = LoremIpsumPlugin(); p.initialize(); p.activate(); return p

@pytest.fixture()
def pron():
    p = PronounceablePlugin(); p.initialize(); p.activate(); return p

def test_caps(lorem, pron):
    for fn in [
        lambda: lorem.generate_words(count=100001),
        lambda: lorem.generate_words(count="x"),
        lambda: lorem.generate_words(count=True),
        lambda: lorem.generate_words(count=0),
        lambda: lorem.generate_words(language=123),
        lambda: lorem.generate_sentences(count=10001),
        lambda: lorem.generate_paragraphs(count=1001),
        lambda: lorem.generate_paragraphs(count=200, sentences_per_paragraph=100),
        lambda: lorem.generate_paragraphs(sentences_per_paragraph=101),
        lambda: lorem.generate_paragraphs(sentences_per_paragraph=-1),
        lambda: lorem.generate_html(heading="x" * 1001),
        lambda: lorem.generate_html(heading=123),
        lambda: pron.generate_word(syllables=101),
        lambda: pron.generate_word(syllables="x"),
        lambda: pron.generate_word(length=1001),
        lambda: pron.generate_word(length=-1),
        lambda: pron.generate_words(count=10001),
        lambda: pron.generate_words(count="x"),
        lambda: pron.generate_username(separator="x" * 101),
        lambda: pron.generate_username(separator=123),
        lambda: pron.generate_product_name(word_count=101),
        lambda: pron.generate_product_name(word_count="x"),
    ]:
        with pytest.raises(ValueError):
            fn()

def test_benign(lorem, pron):
    assert len(lorem.generate_words(count=5).split()) == 5
    assert lorem.generate_sentences(count=2).count(".") >= 2
    assert "\n\n" in lorem.generate_paragraphs(count=2, sentences_per_paragraph=2)
    assert "<h1>Hi</h1>" in lorem.generate_html(paragraphs=1, heading="Hi")
    w = pron.generate_word(syllables=2)
    assert w.word and w.length == len(w.word)
    assert pron.generate_word(length=6).length == 6
    assert len(pron.generate_words(count=3)) == 3
    assert pron.generate_words(count=0) == []
    assert pron.generate_username(separator="-")
    assert len(pron.generate_product_name(word_count=2).split()) == 2
