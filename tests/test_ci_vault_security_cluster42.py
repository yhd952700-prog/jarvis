"""cluster42: redaction's own placeholder forms stay clean on all faces.

Static census (no probe construction): _SECRET_PATTERNS carries 84 string
replacements (50 distinct forms, most keeping a vendor prefix in front of
***REDACTED***) and __all__ exports 14 PII placeholders.  Nothing pinned
that these own-output forms read clean on leak_violations / scan_text /
contains_secret / pii_violations -- a new prefixed placeholder that a
RULES pattern flags would make the export gate block redaction's own
output.  Census floors stop shrink-to-green.
"""
from src.common import leak_scan, redaction


def _placeholder_forms():
    forms = {
        repl
        for _pattern, repl in redaction._SECRET_PATTERNS
        if isinstance(repl, str) and "REDACTED" in repl
    }
    forms.add(redaction.REDACTED)
    return forms


def test_placeholder_census_floors():
    assert len(redaction._SECRET_PATTERNS) >= 94
    assert len(leak_scan.RULES) >= 68
    assert len(_placeholder_forms()) >= 50
    placeholders = [k for k in redaction.__all__ if k.endswith("_PLACEHOLDER")]
    assert len(placeholders) >= 14


def test_placeholder_forms_clean_on_all_faces():
    for form in sorted(_placeholder_forms()):
        assert redaction.leak_violations(form) == [], form
        assert leak_scan.scan_text(form) == {}, form
        assert redaction.contains_secret(form) is False, form


def test_pii_placeholders_clean_on_all_faces():
    for name in redaction.__all__:
        if not name.endswith("_PLACEHOLDER"):
            continue
        form = getattr(redaction, name)
        assert redaction.leak_violations(form) == [], name
        assert leak_scan.scan_text(form) == {}, name
        assert redaction.pii_violations(form) == [], name


def test_version_pin():
    assert redaction.REDACTION_VERSION == "58"
