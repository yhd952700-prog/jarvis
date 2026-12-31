"""vault/security cluster35: backslash-escape separator mirror guard.

Backslash escapes beyond \\u00XX/\\xXX adjacent-letter forms leaked
through all three faces (redact residual, leak_violations clean,
scan_text 0): JS brace escapes (\\u{70}assword, password\\u{3a} v),
C octal (\\160assword, password\\72 v), CSS hex escapes
(\\70 assword, pass\\77 ord, password\\3a v, pass\\77ord) and
\\x separator before a space (password\\x3a v). Both evasion
pipelines now decode the same extended pattern; this guard pins
the pattern mirror and the three-face behaviour.
"""
from src.common import leak_scan, redaction

VAL = "Xk9fQ2mZ8pL4"
FORMS = [
    r"\u{70}assword: " + VAL,
    r"pass\u{77}ord: " + VAL,
    r"password\u{3a} " + VAL,
    r"\160assword: " + VAL,
    r"pass\167ord: " + VAL,
    r"password\72 " + VAL,
    r"password\75 " + VAL,
    r"pass\77 ord: " + VAL,
    r"\70 assword: " + VAL,
    r"password\3a " + VAL,
    r"pass\77ord: " + VAL,
    r"password\x3a " + VAL,
    r"password\x3d " + VAL,
]


def test_backslash_escape_pattern_mirrored():
    assert redaction._ENCODED_LETTER.pattern == leak_scan._ENCODED.pattern
    assert redaction.REDACTION_VERSION == "58"


def test_backslash_escape_forms_all_faces():
    for text in FORMS:
        assert VAL not in redaction.redact_text(text), text
        assert redaction.leak_violations(text), text
        assert sum(leak_scan.scan_text(text).values()) >= 1, text
        assert redaction._normalize_evasion(text) == \
            leak_scan._evasion_view(text), text


def test_benign_backslash_prose_preserved():
    for text in (r"the \70 files are listed",
                 r"regex \d+ and \w+ classes",
                 r"escape \u{1F600} is an emoji",
                 r"ratio \3a discussed at length",
                 "password manager guidance and tips"):
        assert redaction.redact_text(text) == text
        assert not redaction.leak_violations(text)
        assert not leak_scan.scan_text(text)
