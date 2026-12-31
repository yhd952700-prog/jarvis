"""Beauty6 b15: tools/apps/channels/social catalog auto catch-up.

Backend registries are membership authority; generated frontend
catalogs must match the generator byte-for-byte, so a new backend
tool/channel/social platform can never stay invisible again.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _generator():
    spec = importlib.util.spec_from_file_location(
        "generate_catalogs", ROOT / "scripts/generate_catalogs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_b15_catalogs_match_generator():
    module = _generator()
    for path, rendered in module.outputs(ROOT).items():
        assert path.read_text(encoding="utf-8") == rendered, (
            f"{path.name} stale; run python3 scripts/generate_catalogs.py")


def test_b15_tool_catalog_covers_backend():
    module = _generator()
    cat = (ROOT / "frontend/src/workbench/tool-catalog.ts").read_text(
        encoding="utf-8")
    data = json.loads(cat[cat.find("= [") + 2:cat.rfind("]") + 1])
    assert [d[0] for d in data] == [e[0] for e in module.tool_entries(ROOT)]
    for name in ("ocr_tesseract", "media_convert_ffmpeg",
                 "media_download_ytdlp", "map_osm_search", "tts_piper",
                 "chart_echarts_spec", "caldav_calendar_sync",
                 "translate_argos"):
        assert name in [d[0] for d in data], name


def test_b15_channels_cover_backend():
    module = _generator()
    for _pid, _kind, name, _desc in module.chat_platforms(ROOT):
        assert name in HOST, name
    assert "官方渠道" in HOST and "自托管渠道" in HOST
    assert "非官方桥（默认关）" in HOST


def test_b15_social_and_apps_cover_backend():
    module = _generator()
    _match, apps = module._host_array(HOST, "APPS")
    social = [a[0] for a in apps if a[2] == "社媒"]
    assert social == module.social_ids(ROOT)
    assert social[-1] == "xiaohongshu"
    ids = [a[0] for a in apps]
    assert len(ids) == len(set(ids))
    for pid in module.provider_ids(ROOT):
        assert pid in ids, pid
