"""Face 6 guard: chart face is official ECharts whole package.

echarts 6.1.0 (Apache-2.0) chosen over chart.js by true run:
chart.js needs a canvas context (headless node cannot acquire
one), echarts official SSR renders SVG with no DOM. The old
spec-only hand-built option return is deleted; the tool renders
a real SVG file or reports unavailable honestly.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_echarts_pinned_whole_package():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert pkg["dependencies"]["echarts"] == "6.1.0"
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    entry = lock["packages"]["node_modules/echarts"]
    assert entry["version"] == "6.1.0"
    assert entry["license"] == "Apache-2.0"
    assert entry["integrity"].startswith("sha512-")
    assert "chart.js" not in pkg["dependencies"]


def test_official_ssr_usage_no_self_built_renderer():
    script = (ROOT / "frontend/scripts/echarts-render.mjs").read_text()
    assert "renderer: 'svg', ssr: true" in script
    assert "renderToSVGString" in script
    assert "chart.dispose()" in script
    tool = (ROOT / "src/ai/tools/oss_tools.py").read_text()
    assert "echarts-spec" not in tool
    assert "echarts-6.1.0-ssr" in tool


def test_bad_input_never_renders():
    from src.ai.tools.oss_tools import chart_echarts_spec

    for kwargs in (
        dict(title="x", chart_type="radar", labels=["a"], values=[1]),
        dict(title="x", chart_type="bar", labels=["a"], values=["no"]),
        dict(title="x", chart_type="bar", labels=[], values=[]),
        dict(title="x", chart_type="bar", labels=["a"], values=[True]),
    ):
        assert chart_echarts_spec(**kwargs)["success"] is False


def test_notice_and_registry_same_batch():
    notice = (ROOT / "NOTICE.md").read_text()
    assert "Apache ECharts 6.1.0" in notice
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: echarts" in registry
    workflow = (ROOT / ".github/workflows/tools-verify.yml").read_text()
    assert "echarts_chart_poc.py" in workflow
