"""Leaflet audit guard (queue 132, BSD-2-Clause design learned).

Leaflet renders interactive maps from tile layers (URL
template {z}/{x}/{y}), vector layers, markers, GeoJSON and
controls; the library is BSD-2 but tiles/data carry their
own terms (attribution, no bulk download/prefetch). Jarvis
maps render only under stricter discipline: bound to a named
Space, registered tile source only (no arbitrary tile URL,
no CDN tiles), attribution always shown, zoom and markers
bounded, precise location needs owner approval, bulk
prefetch refused. Garbage reads None and never renders.
"""
from src.common.render_value import (
    judged_map_layer,
    map_layer_may_render,
)

GOOD = dict(
    space_id="space-1",
    tile_source="meta_maps",
    attribution_shown=True,
    min_zoom=3,
    max_zoom=18,
    marker_count=120,
    location_precise=False,
    location_approved=False,
    bulk_prefetch=False,
    dispose_planned=True,
)


def test_registered_source_in_space_renders():
    assert judged_map_layer(**GOOD) == "render"
    assert map_layer_may_render(**GOOD) is True
    assert judged_map_layer(
        **{**GOOD, "tile_source": "offline_pack",
           "marker_count": 10000, "max_zoom": 19}) == "render"
    assert judged_map_layer(
        **{**GOOD, "location_precise": True,
           "location_approved": True}) == "render"


def test_arbitrary_source_and_no_attribution_refused():
    assert judged_map_layer(
        **{**GOOD, "tile_source": "https://evil.example/{z}"}) == \
        "refuse_unregistered_tile_source"
    assert judged_map_layer(
        **{**GOOD, "attribution_shown": False}) == \
        "refuse_attribution_hidden"


def test_zoom_markers_location_prefetch_refused():
    assert judged_map_layer(
        **{**GOOD, "min_zoom": 10, "max_zoom": 5}) == \
        "refuse_zoom_out_of_bounds"
    assert judged_map_layer(
        **{**GOOD, "max_zoom": 20}) == \
        "refuse_zoom_out_of_bounds"
    assert judged_map_layer(
        **{**GOOD, "marker_count": 10001}) == \
        "refuse_marker_count_out_of_bounds"
    assert judged_map_layer(
        **{**GOOD, "location_precise": True}) == \
        "refuse_precise_location_unapproved"
    assert judged_map_layer(
        **{**GOOD, "bulk_prefetch": True}) == \
        "refuse_bulk_prefetch"
    assert judged_map_layer(
        **{**GOOD, "dispose_planned": False}) == \
        "refuse_no_dispose_plan"


def test_unnamed_space_refused():
    assert judged_map_layer(
        **{**GOOD, "space_id": " "}) == "refuse_unnamed_space"
    assert judged_map_layer(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_garbage_reads_none_never_renders():
    for bad in ({"space_id": 1}, {"tile_source": None},
                {"attribution_shown": 1},
                {"min_zoom": True}, {"max_zoom": 18.5},
                {"marker_count": -1},
                {"location_precise": "yes"},
                {"location_approved": None},
                {"bulk_prefetch": 0},
                {"dispose_planned": "true"}):
        assert judged_map_layer(**{**GOOD, **bad}) is None
        assert map_layer_may_render(**{**GOOD, **bad}) is False
