"""富文本流式渲染 chunk 契约（2026-12-19 前端新建议 B 片B续跑）。

react-markdown + remark-gfm + lowlight（MIT）/ highlight.js
（BSD-3-Clause）为独立懒加载 ES chunk：构建落
ui2-clean/assets/rich-text.js，sync-workbench.py 同步
ui2-workbench/assets/，/ui2 同源 dynamic import，富文本面
（聊天助手消息 / kind 卡 / 任务审查摘要）首次挂载才加载，
首屏 islands IIFE 零 Markdown 本体。原始 HTML 永不渲染
（skipHtml、无 rehype-raw），链接/图片/结构化来源过
http/https/mailto fail-closed 门；流式增量按
splitMarkdownBlocks 分块 memo，完成块不重解析不闪烁。
旧手写渲染已删：islands inlineMd 子集与 hermes mdHTML 全套。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHUNK_SRC = ROOT / "ui2-clean" / "assets" / "rich-text.js"
CHUNK_DST = ROOT / "ui2-workbench" / "assets" / "rich-text.js"
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
AUTHOR = re.sub(
    r"/\*__JARVIS_ISLANDS_START__\*/.*?/\*__JARVIS_ISLANDS_END__\*/",
    "/*ISLANDS*/", INDEX, flags=re.S)
RICH_TS = (ROOT / "frontend/src/workbench/rich-text.tsx").read_text(
    encoding="utf-8")
MOUNT_TS = (ROOT / "frontend/src/workbench/rich-text-mount.tsx").read_text(
    encoding="utf-8")
ISLANDS_TS = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
    encoding="utf-8")
TASK_TS = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(
    encoding="utf-8")
HERMES = (ROOT / "ui2-clean/hermes.inline.js").read_text(encoding="utf-8")


def test_rich_text_dependency_declared_and_locked():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    deps = pkg["dependencies"]
    assert deps["react-markdown"] == "10.1.0"
    assert deps["remark-gfm"] == "4.0.1"
    assert deps["lowlight"] == "3.3.0"
    assert deps["hast-util-to-jsx-runtime"] == "2.3.7"
    assert "rehype-highlight" not in deps
    assert "rehype-raw" not in deps
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    pkgs = lock["packages"]
    for name, version, license_id in [
            ("react-markdown", "10.1.0", "MIT"),
            ("remark-gfm", "4.0.1", "MIT"),
            ("lowlight", "3.3.0", "MIT"),
            ("hast-util-to-jsx-runtime", "2.3.7", "MIT"),
            ("highlight.js", "11.11.2", "BSD-3-Clause")]:
        entry = pkgs["node_modules/" + name]
        assert entry["version"] == version, name
        assert entry["license"] == license_id, name
    assert "build:richtext" in pkg["scripts"]
    assert "vite.richtext.config.ts" in pkg["scripts"]["build:islands"]


def test_chunk_built_synced_and_exports_mount():
    assert CHUNK_SRC.is_file() and CHUNK_DST.is_file()
    assert (hashlib.md5(CHUNK_SRC.read_bytes()).hexdigest()
            == hashlib.md5(CHUNK_DST.read_bytes()).hexdigest())
    chunk = CHUNK_SRC.read_text(encoding="utf-8")
    assert "as mount" in chunk
    assert "jc-rich" in chunk and "来源" in chunk
    sync = (ROOT / "ui2-clean/sync-workbench.py").read_text(encoding="utf-8")
    assert "_sync_assets" in sync


def test_first_screen_zero_markdown_lazy_import_only():
    # ci-i 2026-12-21: lazy-chunk sole authority; bundle references
    # the chunk by bare name, loader resolves assets/ + standalone preset.
    assert '"rich-text.js"' in INDEX
    # Markdown 本体只在 chunk，首屏 bundle 无解析器/高亮本体
    for leaked in ("micromark", "createLowlight",
                   "splitMarkdownBlocks", "mdast-util"):
        assert leaked not in INDEX, leaked
    assert 'lazyImport<RichTextModule>("rich-text.js")' in MOUNT_TS
    assert 'from "./lazy-chunk"' in MOUNT_TS
    # islands 侧只 type-only 引 chunk，不带本体
    assert 'import type {' in MOUNT_TS
    assert "from \"./rich-text\"" in MOUNT_TS
    # 真接面：聊天助手/kind 卡 + 任务审查摘要共用同一挂载器
    assert "RichTextMount" in ISLANDS_TS
    assert "sources={m.sources}" in ISLANDS_TS
    assert "RichTextMount" in TASK_TS and "r.summary" in TASK_TS
    # 加载失败/未到时纯文本回退，fail-closed 不空白
    assert "jc-rich-plain" in MOUNT_TS


def test_xss_fail_closed_and_old_renderers_deleted():
    # 原始 HTML 永不渲染、无 HTML 字符串通道
    assert "skipHtml" not in RICH_TS  # raw tags show as escaped text
    assert 'from "rehype-raw"' not in RICH_TS
    assert "innerHTML" not in RICH_TS
    assert "dangerouslySetInnerHTML" not in RICH_TS
    # URL 门只放行 http/https/mailto 与页内锚点
    assert "SAFE_SCHEME" in RICH_TS and "https?:" in RICH_TS
    assert "javascript" not in RICH_TS.split("SAFE_SCHEME")[1][:80]
    assert "urlTransform" in RICH_TS
    assert 'rel="noopener noreferrer"' in RICH_TS
    # 外部图片不自动加载，降级为标注链接
    assert "图片：" in RICH_TS
    # 流式分块 memo：完成块不重解析
    assert "splitMarkdownBlocks" in RICH_TS
    assert "React.memo" in RICH_TS
    # 旧手写渲染已删（替换删旧，唯一权威）
    assert "inlineMd" not in ISLANDS_TS
    assert "function mdHTML" not in HERMES
    assert "function inlineHTML" not in HERMES
    assert "mdHTML:" not in HERMES
    assert "mdPlain" in HERMES  # 列表预览纯文本保留
    # chunk 纯呈现，不直连后端
    assert "/v1/" not in RICH_TS
    assert "fetch(" not in RICH_TS


def test_author_counts_and_dual_entry():
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 7 !important exact-locked (ci-ddA beauty2 batch5 calendar +3),
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 7
    assert AUTHOR.count("data-act") == 0
    assert AUTHOR.count("addEventListener") == 3  # DOMContentLoaded + JarvisClean.on dispatch + batchC adv fold toggle (2fb383c02), exact-locked
    assert AUTHOR.count("!important") == 10
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_oss_notice_sbom_registered():
    oss = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    for name in ("react-markdown", "remark-gfm", "lowlight",
                 "hast-util-to-jsx-runtime", "highlight.js"):
        assert "name: " + name in oss, name
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "react-markdown 10.1.0 MIT" in notice
    assert "highlight.js 11.11.2 BSD-3-Clause" in notice
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text())
    names = {c.get("name") for c in sbom["components"]}
    assert {"react-markdown", "remark-gfm", "lowlight",
            "hast-util-to-jsx-runtime", "highlight.js"} <= names
    tpn = (ROOT / "docs/compliance/THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8")
    assert "react-markdown | 10.1.0" in tpn
    assert "highlight.js | 11.11.2" in tpn
    for fname in ("ReactMarkdown-MIT.txt", "RemarkGfm-MIT.txt",
                  "Lowlight-MIT.txt", "HastUtilToJsxRuntime-MIT.txt",
                  "HighlightJs-BSD-3-Clause.txt"):
        assert (ROOT / "docs/compliance/licenses" / fname).is_file(), fname
