"""subtitle-check 20261227 guards: markup/bidi/timing shapes."""
import pytest

from src.common.subtitle_value import (
    dual_entry_or_raise, plain_text_or_empty, subtitle_text_or_raise,
    verdict_rows_or_raise)


def test_ass_and_vtt_markup_not_literal():
    assert subtitle_text_or_raise(r"{\an8}top") == "top"
    assert subtitle_text_or_raise(r"{\pos(100,100)\fad(1,2)}x") == "x"
    assert subtitle_text_or_raise(r"hello\Nworld") == "hello\nworld"
    assert subtitle_text_or_raise(r"hello\hworld") == "hello world"
    assert subtitle_text_or_raise("<b>bold</b>") == "bold"
    assert subtitle_text_or_raise("<v Speaker>hi</v>") == "hi"
    assert subtitle_text_or_raise("<c.red>hi</c>") == "hi"
    assert subtitle_text_or_raise("<00:00:01.000>hi") == "hi"
    # ordinary comparison text is not markup
    assert subtitle_text_or_raise("a < b > c") == "a < b > c"


def test_cue_arrow_and_bidi_neutralised():
    out = subtitle_text_or_raise("00:00:01.000 --> 00:00:02.000")
    assert "-->" not in out
    assert subtitle_text_or_raise("hello\u202eevil") == "helloevil"
    assert subtitle_text_or_raise("a\u2066b\u2069c") == "abc"
    assert plain_text_or_empty(r"{\an8}x") == "x"


def test_dual_entry_times_judged():
    ok = dual_entry_or_raise(
        {"start": 0, "end": 1.5, "source": "a", "translated": "b"})
    assert ok["end"] == 1.5
    for start, end in ((-5, -1), (5, 5), (5, 4), (0, 10 ** 18)):
        with pytest.raises(ValueError):
            dual_entry_or_raise({"start": start, "end": end,
                                 "source": "a", "translated": "b"})


def test_verdict_rows_must_be_sorted():
    rows = [{"index": 0, "start_ms": 1000, "end_ms": 2000},
            {"index": 1, "start_ms": 0, "end_ms": 500}]
    with pytest.raises(RuntimeError):
        verdict_rows_or_raise({"rows": rows}, 2)
    rows.reverse()
    assert len(verdict_rows_or_raise({"rows": rows}, 2)) == 2
