"""altair single-exit guard, Hughes 2026-12-30 global hot patrol4."""
from src.common.chart_spec import chart_spec


def test_chart_spec_builds_vega_lite_spec():
    rows = [{"month": "Jan", "sales": 10},
            {"month": "Feb", "sales": 25}]
    out = chart_spec(rows, "month", "sales", "bar")
    assert out is not None
    assert out["provider"] == "altair"
    assert out["mark"] == "bar"
    assert out["rows"] == 2
    spec = out["spec"]
    assert spec["mark"]["type"] == "bar"
    assert spec["encoding"]["x"]["field"] == "month"
    assert spec["encoding"]["y"]["field"] == "sales"
    assert spec["data"]["values"] == rows


def test_chart_spec_rejects_bad_input():
    assert chart_spec([], "a", "b", "bar") is None
    assert chart_spec([{"a": 1}], "a", "b", "bar") is None
    assert chart_spec([{"a": "x", "b": "y"}], "a", "b",
                      "bar") is None
    assert chart_spec([{"a": "x", "b": 1}], "a", "b",
                      "pie") is None
    assert chart_spec("nope", "a", "b", "bar") is None
