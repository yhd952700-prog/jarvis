"""Excalidraw audit guard (queue 127, MIT design learned).

Excalidraw is an infinite hand-drawn whiteboard: open JSON
scene of typed elements, images embedded as base64 files,
web embeds, export PNG/SVG/JSON, and live collaboration /
share links end-to-end encrypted with the key in the URL
fragment (anyone with the full link can join). Jarvis
whiteboards open only under stricter discipline: bound to a
named Space, bounded elements and embedded files, no web
embeds, sharing needs owner approval, an encryption key on
the server refuses the E2EE claim. Garbage reads None.
"""
from src.common.render_value import (
    judged_whiteboard_scene,
    whiteboard_scene_may_open,
)

GOOD = dict(
    space_id="space-1",
    format_version=2,
    element_count=120,
    embedded_file_bytes=1024,
    web_embed_count=0,
    collaboration=False,
    share_approved=False,
    encryption_key_on_server=False,
    export_format="json",
)


def test_bounded_scene_in_space_opens():
    assert judged_whiteboard_scene(**GOOD) == "open"
    assert whiteboard_scene_may_open(**GOOD) is True
    assert judged_whiteboard_scene(
        **{**GOOD, "export_format": "png"}) == "open"
    assert judged_whiteboard_scene(
        **{**GOOD, "collaboration": True,
           "share_approved": True}) == "open"


def test_unapproved_share_and_server_key_refused():
    assert judged_whiteboard_scene(
        **{**GOOD, "collaboration": True}) == \
        "refuse_share_unapproved"
    assert judged_whiteboard_scene(
        **{**GOOD, "collaboration": True, "share_approved": True,
           "encryption_key_on_server": True}) == \
        "refuse_encryption_key_on_server"


def test_web_embeds_and_oversize_refused():
    assert judged_whiteboard_scene(
        **{**GOOD, "web_embed_count": 1}) == \
        "refuse_web_embed_not_admitted"
    assert judged_whiteboard_scene(
        **{**GOOD, "element_count": 10001}) == \
        "refuse_element_count_out_of_bounds"
    assert judged_whiteboard_scene(
        **{**GOOD, "embedded_file_bytes": 33554433}) == \
        "refuse_embedded_files_too_large"
    assert judged_whiteboard_scene(
        **{**GOOD, "format_version": 0}) == \
        "refuse_unversioned_scene"


def test_unnamed_space_refused():
    assert judged_whiteboard_scene(
        **{**GOOD, "space_id": " "}) == "refuse_unnamed_space"
    assert judged_whiteboard_scene(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_garbage_reads_none_never_opens():
    for bad in ({"space_id": 1}, {"format_version": True},
                {"element_count": "120"},
                {"embedded_file_bytes": -1},
                {"web_embed_count": -1},
                {"collaboration": 1},
                {"share_approved": "yes"},
                {"encryption_key_on_server": None},
                {"export_format": "exe"}):
        assert judged_whiteboard_scene(**{**GOOD, **bad}) is None
        assert whiteboard_scene_may_open(**{**GOOD, **bad}) is False
