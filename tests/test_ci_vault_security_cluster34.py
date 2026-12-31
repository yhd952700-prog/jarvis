"""vault/security cluster34: named-entity separator mirror guard.

HTML named entities that render as assignment separators / leet chars /
quotes (password&colon;, p&commat;ssword, password: &quot;...&quot;)
leaked through all three faces (redact residual, leak_violations clean,
scan_text 0) because both evasion pipelines only decoded numeric/percent
encodings. Semicolon-less numeric refs (&#58) leaked the same way.
Both pipelines now decode the same named-entity table; this guard pins
the table/pattern mirror and the three-face behaviour.
"""
from src.common import leak_scan, redaction

VAL = "Xk9fQ2mZ8pL4"
FORMS = [
    "password&colon; " + VAL,
    "password&equals;" + VAL,
    "p&commat;ssword: " + VAL,
    "pa&dollar;&dollar;word: " + VAL,
    "password&Tab;" + VAL,
    "password&NewLine;" + VAL,
    "password: &quot;" + VAL + "&quot;",
    "password: &apos;" + VAL + "&apos;",
    "password: &lt;" + VAL + "&gt;",
    "password&#58 " + VAL,
    "password&#x3a " + VAL,
]


def test_named_entity_table_mirrored():
    assert redaction._NAMED_ENTITIES == leak_scan._NAMED_ENTITIES
    assert redaction._NAMED_ENTITY.pattern == leak_scan._NAMED_ENTITY.pattern
    assert redaction._ENCODED_LETTER.pattern == leak_scan._ENCODED.pattern


def test_named_entity_forms_all_faces():
    for text in FORMS:
        assert VAL not in redaction.redact_text(text), text
        assert redaction.leak_violations(text), text
        assert sum(leak_scan.scan_text(text).values()) >= 1, text
        assert redaction._normalize_evasion(text) == \
            leak_scan._evasion_view(text), text


def test_benign_entity_prose_preserved():
    for text in ("the ratio&colon; discussed at length today",
                 "fish &amp; chips for dinner tonight",
                 "password manager guidance &amp; tips"):
        assert redaction.redact_text(text) == text
        assert not redaction.leak_violations(text)
        assert not leak_scan.scan_text(text)
