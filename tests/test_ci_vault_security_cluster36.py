"""vault/security cluster36: quoted-printable + second-layer mirror guard.

Quoted-printable =XX forms (=70assword, pass=77ord, password=3A v,
QP soft line break pass=\\nword) and second-layer encodings
(password%253A v, %2570assword, password&#38;colon;,
password&amp;colon;, password%26colon;) leaked through all three
faces (redact residual, leak_violations clean, scan_text 0); the
pass=77ord residual was detected but not redacted. Both evasion
pipelines now decode =XX/%25XX in the shared pattern, allow %/&
codes, and run a bounded three-pass decode with QP soft-break
joining; this guard pins the pattern mirror and three-face
behaviour. Base64-spelled labels remain a recorded candidate.
"""
from src.common import leak_scan, redaction

VAL = "Xk9fQ2mZ8pL4"
FORMS = [
    "=70assword: " + VAL,
    "pass=77ord: " + VAL,
    "password=3A " + VAL,
    "password=3a " + VAL,
    "password=3D" + VAL,
    "pass=\nword: " + VAL,
    "pass=\r\nword: " + VAL,
    "pass=77ord=3A " + VAL,
    "password%253A " + VAL,
    "%2570assword: " + VAL,
    "pass%2577ord: " + VAL,
    "password%253D" + VAL,
    "password&#38;colon; " + VAL,
    "password&amp;colon; " + VAL,
    "password%26colon; " + VAL,
    "password%25253A " + VAL,
]


def test_qp_second_layer_pattern_mirrored():
    assert redaction._ENCODED_LETTER.pattern == leak_scan._ENCODED.pattern
    assert redaction.REDACTION_VERSION == "58"


def test_qp_second_layer_forms_all_faces():
    for text in FORMS:
        assert VAL not in redaction.redact_text(text), text
        assert redaction.leak_violations(text), text
        assert sum(leak_scan.scan_text(text).values()) >= 1, text
        assert redaction._normalize_evasion(text) == \
            leak_scan._evasion_view(text), text


def test_benign_qp_percent_prose_preserved():
    for text in ("the =70 files are listed",
                 "count=42 items in stock",
                 "color=FF0000 is red",
                 "ratio 50%25 discussed at length",
                 "fish &amp; chips for dinner",
                 "equation x=\ny is shown",
                 "100% coverage &amp; counting",
                 "mode=3A is a setting name",
                 "password manager guidance and tips"):
        assert redaction.redact_text(text) == text
        assert not redaction.leak_violations(text)
        assert not leak_scan.scan_text(text)
