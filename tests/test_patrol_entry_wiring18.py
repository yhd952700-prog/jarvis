"""patrol-entry-wiring18: geojson geojson-check daily entry guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

GJ = json.dumps({
    "type": "FeatureCollection",
    "features": [
        {"type": "Feature",
         "geometry": {"type": "Point", "coordinates": [121.5, 31.2]},
         "properties": {"name": "secret-depot", "qty": 3}},
        {"type": "Feature",
         "geometry": {"type": "LineString",
                      "coordinates": [[0, 0], [1, 1], [2, 2]]},
         "properties": {"name": "secret-route"}},
        {"type": "Feature", "geometry": None,
         "properties": {"note": "secret-note"}},
    ],
})


def test_geojson_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "geojson-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "geojson"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "ipynb-check" in ids and "bib-check" in ids


def test_geojson_check_runs_and_fails_closed():
    out = run_tool("geojson-check",
                   TextToolRunRequest(text=GJ, options={}))
    result = out["result"]
    assert result == {
        "type": "FeatureCollection", "feature_count": 3,
        "point_count": 1, "line_string_count": 1,
        "polygon_count": 0, "multi_point_count": 0,
        "multi_line_string_count": 0, "multi_polygon_count": 0,
        "geometry_collection_count": 0, "null_geometry_count": 1,
        "property_key_count": 3, "position_count": 4}
    assert "secret" not in json.dumps(result)
    assert "121.5" not in json.dumps(result)
    bad = ["", "not json", "{}", '{"type": "Nope"}',
           '{"type": "FeatureCollection", "features": []}',
           '{"type": "Point", "coordinates": ["a", "b"]}',
           '{"type": "Feature", "geometry": '
           '{"type": "Point", "coordinates": [1]},'
           ' "properties": {}}']
    for text in bad:
        try:
            run_tool("geojson-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("geojson-check",
                 TextToolRunRequest(text=GJ, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.geojson_summary import summarize_geojson

    assert summarize_geojson("x" * 100001) is None
    assert summarize_geojson(None) is None
    point = summarize_geojson(
        '{"type": "Point", "coordinates": [1, 2]}')
    assert point["type"] == "Point"
    assert point["feature_count"] == 0
    assert point["point_count"] == 1
    assert point["position_count"] == 1
