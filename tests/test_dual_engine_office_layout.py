"""Office layout judgement: TS sole authority (dual137 A)."""
from __future__ import annotations

import pytest

from src.company_space.store import validate_office_layout
from src.dual_engine import office_layout as contract


def test_contract_methods_and_envelope():
    assert frozenset({
        "layout", "template_update",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_layout_ok_and_none():
    assert validate_office_layout(None) == {}
    assert validate_office_layout(
        {"theme_color": "#a1B2c3", "scale": "1.1"}) == {
        "theme_color": "#a1B2c3", "scale": 1.1}
    assert validate_office_layout({"zones": {"meeting": True}}) == {
        "zones": {"meeting": True}}


def test_layout_rejections():
    with pytest.raises(ValueError, match="must be an object"):
        validate_office_layout([1])
    with pytest.raises(ValueError, match="must not contain Task"):
        validate_office_layout({"zones": [{"Task": 1}]})
    with pytest.raises(ValueError, match="unknown office layout keys"):
        validate_office_layout({"bogus": 1, "also_bad": 2})
    with pytest.raises(ValueError, match="theme_color"):
        validate_office_layout({"theme_color": "red"})
    with pytest.raises(ValueError, match="scale out of range"):
        validate_office_layout({"scale": 2})
    with pytest.raises(ValueError, match="too large"):
        validate_office_layout({"style": "x" * 20000})


def test_layout_conversion_errors_propagate():
    with pytest.raises(TypeError):
        validate_office_layout({"scale": None})
    with pytest.raises(ValueError, match="could not convert"):
        validate_office_layout({"scale": "wide"})
