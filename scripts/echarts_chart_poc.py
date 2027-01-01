"""Face 6 POC: render real charts with official ECharts package.

Hughes whole-set order: echarts 6.1.0 (Apache-2.0) installed whole
via npm, rendered through its official SSR usage in
frontend/scripts/echarts-render.mjs -- never a self-built renderer.
chart.js lost the true-run selection: it needs a canvas context
(headless node fails to acquire one), echarts SSR needs no DOM.
Exit 0 only if bar/line/pie all render to SVG files on disk.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

ECHARTS_PIN = "echarts@6.1.0"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        home = os.environ.get("JARVIS_ECHARTS_HOME", "")
        if not home:
            proc = subprocess.run(
                ["npm", "install", "--prefix", tmp, "--no-audit",
                 "--no-fund", ECHARTS_PIN],
                capture_output=True, text=True, timeout=600)
            print(proc.stdout[-1000:])
            if proc.returncode != 0:
                print("FAIL npm install", ECHARTS_PIN, proc.stderr[-1000:])
                return 1
            home = str(Path(tmp) / "node_modules")
            os.environ["JARVIS_ECHARTS_HOME"] = home
        from src.ai.tools.oss_tools import chart_echarts_spec

        for chart_type in ("bar", "line", "pie"):
            result = chart_echarts_spec(
                title=f"face6-{chart_type}", chart_type=chart_type,
                labels=["甲", "乙", "丙"], values=[3, 5, 2])
            print(chart_type, result)
            path = Path(str(result.get("path", "")))
            if result.get("status") != "ok" or not path.is_file():
                print("FAIL", chart_type, "did not render")
                return 1
            svg = path.read_text(encoding="utf-8")
            if not svg.startswith("<svg") or f"face6-{chart_type}" not in svg:
                print("FAIL", chart_type, "svg content wrong")
                return 1
        bad = chart_echarts_spec(title="x", chart_type="bar",
                                 labels=["a"], values=["nope"])
        if bad.get("status") == "ok":
            print("FAIL bad input rendered")
            return 1
    print("PASS echarts official package SSR bar/line/pie")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
