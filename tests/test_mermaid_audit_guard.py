"""Mermaid audit guard (queue 128, MIT design learned).

Text-defined diagrams render from untrusted text: upstream
securityLevel strict (default) encodes HTML in labels and
disables click callbacks; loose/antiscript allow HTML and
clicks, sandbox isolates in an iframe. Jarvis stricter:
named Space, registered diagram type only, strict/sandbox
only, no click callbacks, no HTML labels, no external
images, bounded source and nodes, garbage None never renders.
"""
from src.common.render_value import (
    judged_text_diagram,
    text_diagram_may_render,
)

GOOD = dict(
    space_id="space-1",
    diagram_type="flowchart",
    source_chars=1200,
    node_count=12,
    security_level="strict",
    click_callbacks=False,
    html_labels=False,
    external_image_count=0,
)


def test_strict_registered_diagram_renders():
    assert judged_text_diagram(**GOOD) == "render"
    assert text_diagram_may_render(**GOOD) is True
    assert judged_text_diagram(
        **{**GOOD, "security_level": "sandbox",
           "diagram_type": "sequence"}) == "render"


def test_loose_security_and_clicks_refused():
    for level in ("loose", "antiscript"):
        assert judged_text_diagram(
            **{**GOOD, "security_level": level}
        ) == "refuse_security_level"
    assert judged_text_diagram(
        **{**GOOD, "click_callbacks": True}
    ) == "refuse_click_callbacks"
    assert judged_text_diagram(
        **{**GOOD, "html_labels": True}) == "refuse_html_labels"
    assert judged_text_diagram(
        **{**GOOD, "external_image_count": 1}
    ) == "refuse_external_images"


def test_unregistered_type_and_unnamed_space_refused():
    assert judged_text_diagram(
        **{**GOOD, "diagram_type": "freehand"}
    ) == "refuse_unregistered_diagram_type"
    for space in ("", "*", "  "):
        assert judged_text_diagram(
            **{**GOOD, "space_id": space}) == "refuse_unnamed_space"


def test_bounds_refused():
    assert judged_text_diagram(
        **{**GOOD, "source_chars": 50001}
    ) == "refuse_source_out_of_bounds"
    assert judged_text_diagram(
        **{**GOOD, "source_chars": 0}
    ) == "refuse_source_out_of_bounds"
    assert judged_text_diagram(
        **{**GOOD, "node_count": 501}
    ) == "refuse_node_count_out_of_bounds"
    assert judged_text_diagram(
        **{**GOOD, "node_count": 500,
           "source_chars": 50000}) == "render"


def test_garbage_reads_none_never_renders():
    for bad in (
        {**GOOD, "space_id": 1},
        {**GOOD, "diagram_type": None},
        {**GOOD, "source_chars": "1200"},
        {**GOOD, "node_count": True},
        {**GOOD, "security_level": 1},
        {**GOOD, "click_callbacks": "no"},
        {**GOOD, "html_labels": 0},
        {**GOOD, "external_image_count": -1},
    ):
        assert judged_text_diagram(**bad) is None
        assert text_diagram_may_render(**bad) is False
