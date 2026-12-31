import pytest
from plugins.anagram.anagram_plugin import AnagramPlugin
from plugins.brainfuck.brainfuck_plugin import BrainfuckPlugin

@pytest.fixture()
def anagram():
    p = AnagramPlugin(); p.initialize(); p.activate(); return p

@pytest.fixture()
def bf():
    p = BrainfuckPlugin(); p.initialize(); p.activate(); return p

def test_caps(anagram, bf):
    for fn in [
        lambda: anagram.generate_anagrams("abcdefghij", max_results=100001),
        lambda: anagram.generate_anagrams("abc", max_results="x"),
        lambda: anagram.generate_anagrams("abc", max_results=True),
        lambda: anagram.generate_anagrams(123),
        lambda: anagram.phrase_anagrams("abc", max_words=11),
        lambda: anagram.phrase_anagrams("abc", max_words="x"),
        lambda: anagram.phrase_anagrams("abc", max_results=1001),
        lambda: anagram.phrase_anagrams("x" * 101),
        lambda: anagram.scrabble_words("abc", min_length="x"),
        lambda: anagram.scrabble_words("abc", max_length=True),
        lambda: anagram.find_anagrams(123),
        lambda: anagram.is_anagram("ab", 123),
        lambda: anagram.validate_word(123),
        lambda: bf.execute("+", memory_size=1000001),
        lambda: bf.execute("+", memory_size=0),
        lambda: bf.execute("+", memory_size=-5),
        lambda: bf.execute("+", memory_size="x"),
        lambda: bf.execute("+", max_steps=10000001),
        lambda: bf.execute("+", max_steps=True),
        lambda: bf.execute(123),
        lambda: bf.execute("+", input_data=123),
        lambda: bf.step_execute("+", num_steps=100001),
        lambda: bf.step_execute("+", num_steps="x"),
        lambda: bf.encode_text("x" * 100001),
        lambda: bf.encode_text(123),
        lambda: bf.optimize(123),
        lambda: bf.validate(123),
        lambda: bf.visualize_memory([1], width=0),
        lambda: bf.visualize_memory([1], width=257),
        lambda: bf.visualize_memory("x"),
        lambda: bf.visualize_memory([1], pointer=-1),
    ]:
        with pytest.raises(ValueError):
            fn()
    bad = BrainfuckPlugin()
    assert bad.initialize({"memory_size": "x"}) is False
    bad2 = BrainfuckPlugin()
    assert bad2.initialize({"max_steps": 10**15}) is False

def test_benign(anagram, bf):
    assert anagram.generate_anagrams("abc", max_results=2) == ["abc", "acb"]
    assert anagram.generate_anagrams("abc", max_results=0) == []
    assert anagram.is_anagram("listen", "silent")
    assert anagram.find_anagrams("listen").count >= 1
    assert anagram.validate_word("listen")[0] is True
    assert isinstance(anagram.phrase_anagrams("listen", max_words=2), list)
    assert isinstance(anagram.scrabble_words("listen", min_length=3), list)
    hello = bf.execute("++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.>++.")
    assert hello.output == "Hello World!\n" and hello.success
    assert bf.execute("+[]", max_steps=100).success is False
    assert bf.execute("+.", memory_size=10).memory == [1] + [0] * 9
    assert len(bf.step_execute("+++", num_steps=2)) == 2
    assert bf.encode_text("A")
    assert bf.optimize("++--") == ""
    assert bf.validate("[]") == (True, "Valid Brainfuck code")
    assert "Memory (2 cells" in bf.visualize_memory([65, 66], width=2)
