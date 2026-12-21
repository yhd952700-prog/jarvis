"""ci-e1: 命令面板懒 chunk 契约（2026-12-21，host-modular 同模式）。

命令面板非首屏：真身唯一权威 ui2-clean/assets/global-search.js，
index 内 loader 桩首次调用 dynamic import 并按序重放；Ctrl+K/?
监听、搜索入口钮、globalsearch 注册在桩内单权威，资产不重复。
author 预算不调、实测入预算（frontend_gates 门另锁）。
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
ASSET = ROOT / "ui2-clean/assets/global-search.js"
BENCH_ASSET = ROOT / "ui2-workbench/assets/global-search.js"


def test_global_search_single_authority_lazy():
    assert ASSET.is_file() and BENCH_ASSET.is_file()
    assert ASSET.read_bytes() == BENCH_ASSET.read_bytes()
    body = ASSET.read_text(encoding="utf-8")
    assert body.count("window.jcGlobalSearch=function()") == 1
    assert body.count("window.jcShortcuts=function()") == 1
    assert "window.jcGlobalSearch=function()" not in INDEX
    assert INDEX.count(
        'import((window.__JARVIS_LAZY__||{})["global-search.js"]'
        '||base+"assets/global-search.js")') == 1
    for name in ("jcGlobalSearch", "jcShortcuts"):
        assert f'"{name}"' in INDEX, name  # loader 桩导出表
    # 监听/入口钮/注册单权威在桩，资产不重复挂载
    assert INDEX.count('register("globalsearch"') == 1
    assert 'register("globalsearch"' not in body
    assert "mountGlobalSearchButton" in INDEX
    assert "mountGlobalSearchButton" not in body
    # standalone 单文件懒清单含本 chunk（blob 注册表可加载）
    standalone = (ROOT / "ui2-clean/build-standalone.py").read_text(
        encoding="utf-8")
    assert '"global-search.js"' in standalone
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", str(ASSET)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
