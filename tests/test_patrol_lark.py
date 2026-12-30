from src.common.grammar_parse import parse_with_grammar

GRAMMAR = """
start: expr
?expr: term (("+" | "-") term)*
?term: factor (("*" | "/") factor)*
?factor: NUMBER | "(" expr ")" | "-" factor
%import common.NUMBER
%import common.WS
%ignore WS
"""


def test_parse_and_fail_closed():
    out = parse_with_grammar(GRAMMAR, "1+2*3")
    assert out is not None
    assert out["rule"] == "start"
    flat = str(out)
    assert "'1'" in flat and "'2'" in flat and "'3'" in flat
    assert parse_with_grammar(GRAMMAR, "1+") is None
    assert parse_with_grammar(GRAMMAR, "") is None
    assert parse_with_grammar(GRAMMAR, 123) is None
    assert parse_with_grammar(123, "1") is None
    assert parse_with_grammar("", "1") is None


def test_grammar_import_escape_rejected():
    evil = "start: WORD\n%import os.path.WORD\n"
    assert parse_with_grammar(evil, "x") is None
    evil2 = "start: WORD\n%import common.WORD\n%import ../secret.WORD\n"
    assert parse_with_grammar(evil2, "x") is None
