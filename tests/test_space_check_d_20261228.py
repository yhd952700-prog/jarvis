"""space-check-d: separator/camel shadow keys are one identity."""
from src.common.space_value import (
    auth_space_row_out, office_layout_out, ownership_meta_view,
    shadow_key_or_none,
)

SEPS = ["\u00a0", "-", ".", "/", " ", "\t", "\u2009", ":", "|"]


def test_ownership_separator_and_camel_shadow_refused():
    for sep in SEPS:
        assert ownership_meta_view({f"space{sep}id": "s1"}) is None
        assert ownership_meta_view({f"company{sep}id": "c1"}) is None
        assert ownership_meta_view({f"agent{sep}id": "a1"}) is None
    for key in ("spaceId", "SpaceId", "SPACEID", "companyId",
                "agentId"):
        assert ownership_meta_view({key: "s1"}) is None
    assert ownership_meta_view({"space_id": "s1"}) == {"space_id": "s1"}
    assert ownership_meta_view({"note": "x"}) == {"note": "x"}


def test_row_separator_twin_refused():
    for sep in SEPS:
        row = {"space_id": "s1", f"space{sep}id": "s2",
               "company_id": "c1", "name": "Acme", "owner": "alice"}
        assert auth_space_row_out(row) is None
    row = {"space_id": "s1", "company_id": "c1",
           "name": "Acme", "owner": "alice"}
    assert auth_space_row_out(row)["space_id"] == "s1"


def test_layout_separator_twin_refused():
    for sep in SEPS:
        layout = {"theme_color": "red", f"theme{sep}color": "blue"}
        assert office_layout_out(layout) == {}
    assert office_layout_out({"theme_color": "red"}) == {
        "theme_color": "red"}


def test_shadow_key_squashes_separators():
    assert shadow_key_or_none("space-id") == \
        shadow_key_or_none("space_id") == "spaceid"
    assert shadow_key_or_none("caf\u00e9") is not None
