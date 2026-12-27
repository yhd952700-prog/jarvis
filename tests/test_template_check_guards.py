"""Template-check guards (2026-12-27): residual template shapes fail closed."""
import pytest

import src.ai.external_requests as er
from src.errors.error_codes import (
    ErrorCategory, ErrorDefinition, ErrorSeverity)

CAT = [{"sku": "W1", "name": "widget", "keywords": ["widget"],
        "unit_cost": "10", "list_price": "100", "moq": 1, "unit": "pc"}]
LINES = [{"name": "widget", "unit_price": "100.00", "unit": "pc", "qty": 2}]


def _err(template):
    return ErrorDefinition(code="X", category=ErrorCategory.INTERNAL,
                           severity=ErrorSeverity.MEDIUM,
                           message_template=template)


@pytest.mark.parametrize("template", [
    {"secret": "tok"}, 123, True, ["{name}"],
    "{name:>999999999}", "{name:{width}}", "{name.__class__}",
])
def test_external_configure_garbage_template_rejected(tmp_path, template):
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp", name="t", catalog=CAT,
                             draft_template=template,
                             path=tmp_path / "s.json")


@pytest.mark.parametrize("template", [
    {"secret": "tok"}, "{name.__class__} {lines}", "{name:>9999999}",
    "{unknown} {lines}", 123,
])
def test_external_tampered_template_falls_back(template):
    body = er._draft_body({"draft_template": template},
                          {"name": "Ann"}, LINES)
    assert "USD 100.00" in body
    assert "tok" not in body and "__class__" not in body
    assert "<class" not in body and len(body) < 5000


def test_external_good_template_still_renders():
    body = er._draft_body(
        {"draft_template": "{greeting}\n{lines}\n{name}"},
        {"name": "Ann"}, LINES)
    assert "USD 100.00" in body and "Ann" in body


def test_error_template_garbage_fail_closed():
    assert _err({"secret": "tok"}).format_message() == "An error occurred"
    assert "tok" not in _err("hi {detail}").format_message(
        detail={"secret": "tok"})
    assert "<class" not in _err("{detail.__class__}").format_message(
        detail="x")
    assert _err("{detail:zzz}").format_message(detail=1)
    assert len(_err("{detail:>9999999}").format_message(detail="x")) < 5000
    assert "nan" not in _err("{detail}").format_message(
        detail=float("nan")).lower()


def test_error_template_good_and_missing_unchanged():
    assert _err("Parameter '{name}' bad: {reason}").format_message(
        name="email", reason="bad") == "Parameter 'email' bad: bad"
    assert "Error:" in _err("Error: {missing_var}").format_message()
