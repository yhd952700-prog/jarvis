"""trigger-fe 片B Monaco 懒加载装入契约。

Monaco（MIT，monaco-editor 0.58.0）只以独立 ES chunk 存在于
ui2-clean/assets/（单源）并同步 ui2-workbench/assets/，files
预览打开文本时才 dynamic import；首屏 islands IIFE 与 index.html
不含 Monaco 本体。内容经既有 readFileContent 单通道；global28
分片D 起后端有原地保存面（PUT /v1/files/content），writable 时经
saveFileContent 单通道保存，不可写时只读如实标注，不造假保存。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_dependency_declared_and_locked():
    pkg = json.loads(_read("frontend/package.json"))
    assert pkg["dependencies"]["monaco-editor"] == "0.58.0"
    assert "build:monaco" in pkg["scripts"]
    lock = json.loads(_read("frontend/package-lock.json"))
    entry = lock["packages"]["node_modules/monaco-editor"]
    assert entry["version"] == "0.58.0"
    assert entry["license"] == "MIT"


def test_lazy_entry_mount_contract_and_trimmed_languages():
    src = _read("frontend/src/lazy/monaco-editor.ts")
    assert "export async function mount(" in src
    assert "export function languageForPath(" in src
    # 裁剪：只引 editor.api + 精选 contrib + basic-languages，
    # 不引 editor.main（全语言+语言服务）与语言 worker。
    assert "editor/editor.api.js" in src
    assert 'from "monaco-editor/editor/editor.main' not in src
    assert 'import "monaco-editor/editor/editor.main' not in src
    assert "language/typescript" not in src
    assert "ts.worker" not in src and "json.worker" not in src
    assert "editor.worker.js?worker" in src
    # 只读默认：无 onSave 即 readOnly，不造假保存。
    assert "props.readOnly ?? !bridge.onSave" in src


def test_files_island_dynamic_imports_chunk_only():
    src = _read("frontend/src/workbench/files-island.tsx")
    assert "resolveMonacoChunkUrl" in src
    assert "assets/monaco.js" in src
    assert "import(/* @vite-ignore */ resolveMonacoChunkUrl())" in src
    # islands 图内绝不静态 import monaco 本体（首屏零增重）。
    for path in (ROOT / "frontend/src/workbench").glob("*.tsx"):
        assert "from \"monaco-editor" not in path.read_text(encoding="utf-8"), path
    # 只读如实标注 + 加载失败纯文本回退。
    assert "只读预览" in src
    assert "代码编辑器加载失败，已显示纯文本预览" in src


def test_assets_single_source_and_synced():
    src_dir = ROOT / "ui2-clean" / "assets"
    dst_dir = ROOT / "ui2-workbench" / "assets"
    src = {p.name: hashlib.md5(p.read_bytes()).hexdigest()
           for p in src_dir.iterdir() if p.is_file()}
    dst = {p.name: hashlib.md5(p.read_bytes()).hexdigest()
           for p in dst_dir.iterdir() if p.is_file()}
    assert src == dst
    for required in ("monaco.js", "monaco.css", "monaco-codicon.ttf",
                     "monaco-editor.worker.js"):
        assert required in src
    assert any(name.startswith("monaco-monaco-editor-") for name in src)
    assert any(name.startswith("monaco-python-") for name in src)
    # 入口 chunk 导出 mount 契约。
    entry = (src_dir / "monaco.js").read_text(encoding="utf-8")
    assert "mount" in entry and "languageForPath" in entry


def test_first_screen_has_no_monaco_body():
    index = _read("ui2-clean/index.html")
    assert "monaco-monaco-editor-" not in index
    assert ".bc-monaco{" in index  # 预览面容器类（视觉 token 复用）
    assert index == _read("ui2-workbench/index.html")


def test_sync_check_passes():
    result = subprocess.run(
        [sys.executable, "ui2-clean/sync-workbench.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr


def test_compliance_registered():
    assert "monaco-editor" in _read("oss-registry.yaml")
    assert "Monaco Editor (MIT)" in _read("NOTICE.md")
    notices = _read("docs/compliance/THIRD-PARTY-NOTICES.txt")
    assert "monaco-editor | 0.58.0" in notices
    license_text = _read("docs/compliance/licenses/Monaco-MIT.txt")
    assert "Copyright (c) 2016 - present Microsoft Corporation" in license_text
