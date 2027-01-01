"""tools-connect-b guards: map/Piper/ECharts/CalDAV/Argos."""
import json
import math
import shutil

from src.ai.tools.oss_tools import (
    caldav_calendar_sync, chart_echarts_spec, map_osm_search,
    translate_argos, tts_piper)

IDS = {"jarvis.tools.map", "jarvis.tools.tts_piper", "jarvis.tools.chart",
       "jarvis.tools.caldav", "jarvis.tools.translate_argos"}
NAMES = {"map_osm_search", "tts_piper", "chart_echarts_spec",
         "caldav_calendar_sync", "translate_argos"}


def test_map_shape():
    assert map_osm_search("")["success"] is False
    assert map_osm_search(123)["success"] is False
    assert map_osm_search("x", limit=0)["success"] is False
    assert map_osm_search("x", limit=True)["success"] is False


def test_map_parse_cleans(monkeypatch):
    import src.ai.tools.oss_tools as m

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=-1):  # 生产有界 read(2MiB+1)，mock 同形
            return json.dumps([
                {"display_name": "A", "lat": "1.5", "lon": "2.5"},
                {"display_name": "bad", "lat": "999", "lon": "0"},
                {"display_name": "bad2", "lat": "x", "lon": "0"},
                "junk",
            ]).encode()

    monkeypatch.setattr(m._urlrequest, "urlopen", lambda req, timeout=0: Resp())
    out = map_osm_search("somewhere")
    assert out["success"] is True and len(out["places"]) == 1
    assert out["places"][0]["map_url"].startswith(
        "https://www.openstreetmap.org/")
    assert "OpenStreetMap" in out["attribution"]


def test_piper_shape_and_unavailable():
    assert tts_piper("")["success"] is False
    assert tts_piper(123)["success"] is False
    if not shutil.which("piper"):
        out = tts_piper("hello")
        assert out["success"] is False and out["status"] == "unavailable"


def test_chart_spec():
    # Face6: whole official ECharts SSR renders a real SVG file;
    # package not installed -> honest unavailable, never a spec
    # dressed as a chart.
    out = chart_echarts_spec("t", "bar", ["a", "b"], [1, 2.5])
    if out["success"]:
        assert out["engine"] == "echarts-6.1.0-ssr"
        assert out["bytes"] > 0 and out["path"].endswith(".svg")
    else:
        assert out["status"] == "unavailable"
    assert chart_echarts_spec("t", "radar", ["a"], [1])["success"] is False
    assert chart_echarts_spec("t", "bar", ["a"], [1, 2])["success"] is False
    assert chart_echarts_spec("t", "bar", ["a"], [math.nan])["success"] is False
    assert chart_echarts_spec("t", "bar", ["a"], [True])["success"] is False
    assert chart_echarts_spec("t", "bar", [], [])["success"] is False


def test_caldav_shape_no_password_echo():
    assert caldav_calendar_sync("", "u", "p")["success"] is False
    assert caldav_calendar_sync(
        "http://example.com/cal", "u", "secretpw")["success"] is False
    out = caldav_calendar_sync("https://example.com/cal", "u", "")
    assert out["success"] is False and "secretpw" not in str(out)


def test_argos_shape_and_unavailable():
    assert translate_argos("")["success"] is False
    assert translate_argos("hi", from_code="zh;rm")["success"] is False
    try:
        import importlib

        importlib.import_module("argostranslate")
    except Exception:
        out = translate_argos("hello", "en", "zh")
        assert out["success"] is False and out["status"] == "unavailable"


def test_registered_default_off():
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
    assert IDS <= {c["id"] for c in PLUGIN_TOOL_CATALOG}
    assert NAMES <= {t.name for t in build_plugin_tools()}
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES
    for tid in IDS:
        assert CHAT_TOOL_GRADES[tid]["default_enabled"] is False
