from src.common.render_value import (
    a2ui_surface_may_apply,
    judged_a2ui_surface,
)

CATALOG = ("Text", "Card", "Column", "Button", "TextField")


def test_catalog_components_on_open_surface_apply():
    assert judged_a2ui_surface(
        "createSurface", surface_open=False, catalog=CATALOG,
        component_types=("Column", "Text", "Button"),
        carries_code=False) == "apply"
    assert judged_a2ui_surface(
        "updateComponents", surface_open=True, catalog=CATALOG,
        component_types=("Text",), carries_code=False) == "apply"
    assert judged_a2ui_surface(
        "updateDataModel", surface_open=True, catalog=CATALOG,
        component_types=(), carries_code=False) == "apply"
    assert judged_a2ui_surface(
        "deleteSurface", surface_open=True, catalog=CATALOG,
        component_types=(), carries_code=False) == "apply"
    assert a2ui_surface_may_apply(
        "createSurface", surface_open=False, catalog=CATALOG,
        component_types=("Card",), carries_code=False) is True


def test_outside_catalog_and_code_refused():
    assert judged_a2ui_surface(
        "createSurface", surface_open=False, catalog=CATALOG,
        component_types=("Text", "RawHtml"),
        carries_code=False) == "refuse_component_outside_catalog"
    assert judged_a2ui_surface(
        "updateComponents", surface_open=True, catalog=CATALOG,
        component_types=("Text",),
        carries_code=True) == "refuse_executable_code"
    assert a2ui_surface_may_apply(
        "createSurface", surface_open=False, catalog=CATALOG,
        component_types=("Iframe",), carries_code=False) is False


def test_surface_lifecycle_and_unknown_refused():
    assert judged_a2ui_surface(
        "updateComponents", surface_open=False, catalog=CATALOG,
        component_types=("Text",),
        carries_code=False) == "refuse_no_open_surface"
    assert judged_a2ui_surface(
        "deleteSurface", surface_open=False, catalog=CATALOG,
        component_types=(),
        carries_code=False) == "refuse_no_open_surface"
    assert judged_a2ui_surface(
        "createSurface", surface_open=True, catalog=CATALOG,
        component_types=("Text",),
        carries_code=False) == "refuse_surface_already_open"
    assert judged_a2ui_surface(
        "updateComponents", surface_open=True, catalog=CATALOG,
        component_types=(),
        carries_code=False) == "refuse_empty_components"
    assert judged_a2ui_surface(
        "runScript", surface_open=True, catalog=CATALOG,
        component_types=(),
        carries_code=False) == "refuse_unknown_message"


def test_garbage_and_unbounded_read_none():
    assert judged_a2ui_surface(
        None, surface_open=True, catalog=CATALOG,
        component_types=(), carries_code=False) is None
    assert judged_a2ui_surface(
        "createSurface", surface_open="yes", catalog=CATALOG,
        component_types=("Text",), carries_code=False) is None
    assert judged_a2ui_surface(
        "createSurface", surface_open=False, catalog="Text",
        component_types=("Text",), carries_code=False) is None
    assert judged_a2ui_surface(
        "createSurface", surface_open=False, catalog=(),
        component_types=("Text",), carries_code=False) is None
    assert judged_a2ui_surface(
        "createSurface", surface_open=False, catalog=CATALOG,
        component_types=("Text",) * 129,
        carries_code=False) == "refuse_too_many_components"
    assert a2ui_surface_may_apply(
        None, surface_open=True, catalog=CATALOG,
        component_types=(), carries_code=False) is False
