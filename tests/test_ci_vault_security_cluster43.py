"""cluster43: redaction's own output is a fixed point of its own faces.

Static census (no probe construction): cluster42 pinned that the 50
pattern placeholder forms + 14 PII placeholders read clean on the
detection faces.  Nobody pinned the second pass: log pipelines and
export gates re-run redaction over already-redacted text, so every
own-output form must survive redact_text / redact_pii_text /
redact_log_text / sanitize_text byte-for-byte, and redact_secrets
must report nothing left to redact.  A placeholder form that a later
pattern re-matches would be mangled on every re-scan (prefix growth,
double masking) while detection still read clean.  Census floors
stop shrink-to-green; the 10 callable replacements are counted so
the str-form census cannot silently lose coverage to lambdas.
"""
from src.common import redaction


def _own_forms():
    forms = {
        repl
        for _pattern, repl in redaction._SECRET_PATTERNS
        if isinstance(repl, str) and "REDACTED" in repl
    }
    forms.add(redaction.REDACTED)
    for name in redaction.__all__:
        if name.endswith("_PLACEHOLDER"):
            forms.add(getattr(redaction, name))
    return forms


def test_own_output_census_floors():
    assert len(redaction._SECRET_PATTERNS) >= 94
    callable_repls = [r for _p, r in redaction._SECRET_PATTERNS if callable(r)]
    assert len(callable_repls) >= 10
    assert len(_own_forms()) >= 64


def test_own_output_fixed_point():
    for form in sorted(_own_forms()):
        assert redaction.redact_text(form) == form, form
        assert redaction.redact_pii_text(form) == form, form
        assert redaction.redact_log_text(form) == form, form
        assert redaction.sanitize_text(form) == form, form


def test_own_output_nothing_left_to_redact():
    for form in sorted(_own_forms()):
        assert redaction.redact_secrets(form) == {}, form


def test_version_pin():
    assert redaction.REDACTION_VERSION == "58"
