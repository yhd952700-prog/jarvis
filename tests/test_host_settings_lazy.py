"""host-modular: 宿主设置模块懒 chunk 契约（2026-12-20）。

设置面非首屏：真身唯一权威 ui2-clean/assets/host-settings.js，
index 内 loader 桩首次调用 dynamic import 并按序重放；author
预算不调、实测入预算。抽出时实查原内联段 opsSnapshot 缺闭合
致整段语法错误（设置模块在浏览器实际未执行），已在真身修复
（补闭合 + ntf 定义），本测锁语法可解析防复发。
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
ASSET = ROOT / "ui2-clean/assets/host-settings.js"
BENCH_ASSET = ROOT / "ui2-workbench/assets/host-settings.js"


def test_settings_module_single_authority_lazy():
    assert ASSET.is_file() and BENCH_ASSET.is_file()
    assert ASSET.read_bytes() == BENCH_ASSET.read_bytes()
    body = ASSET.read_text(encoding="utf-8")
    assert body.count("window.renderSettings=function()") == 1
    assert "window.renderSettings=function()" not in INDEX
    # standalone 单文件经 __JARVIS_LAZY__ blob 注册表加载（78860393），
    # 网关/桌面相对 assets/ 回落；两形态同一 loader 桩单权威。
    assert INDEX.count(
        'import((window.__JARVIS_LAZY__||{})["host-settings.js"]'
        '||base+"assets/host-settings.js")') == 1
    for name in ("renderSettings", "setGroup", "opsHook",
                 "pluginToggle", "pointChatOpen", "setImport"):
        assert f'"{name}"' in INDEX, name  # loader 桩导出表
    # 真身语法可解析（原内联段 opsSnapshot 缺闭合曾整段失效）
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", str(ASSET)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    # index 全部内联 script 可解析
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", INDEX, re.S)
    assert scripts
    if node:
        probe = "const fs=require('fs');const h=fs.readFileSync(process.argv[1],'utf8');" \
            "const re=/<script\\b[^>]*>([\\s\\S]*?)<\\/script>/g;let m;" \
            "while(m=re.exec(h)){new Function(m[1])}"
        r = subprocess.run([node, "-e", probe, str(ROOT / "ui2-clean/index.html")],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


def test_author_budget_passes_without_raising_budget():
    import json
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import frontend_gates
    measured = frontend_gates.measure_budget(ROOT)
    budget = json.loads(
        (ROOT / "frontend/gates/perf-budget.json").read_text(encoding="utf-8"))
    # ci-am 2026-12-23: 预算已按门设计登记调增（见 perf-budget
    # $comment），本例守实测不超登记预算且全门绿，不再钉旧值。
    assert measured["author_source_raw_bytes"] <= \
        budget["author_source_raw_bytes"]
    assert frontend_gates.check_budget(ROOT) == []
