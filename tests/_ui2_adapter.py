"""ui2 内嵌 adapter 段提取（治理 F-02）。

外置 ``ui2-workbench/adapter.js`` 是已分叉的旧 fork（运行时 index
零外部 script 引用它），已删除。adapter 的唯一真源是 index.html
内嵌段（标记 ``/* adapter.js 内嵌``，段界为其所在 ``<script>``
块）。所有 adapter 契约测试从这里取内嵌段文本 / 临时文件，
测的必须是运行时真跑的那份代码，不再测旧 fork。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-workbench" / "index.html"
_MARKER = "/* adapter.js 内嵌"


def extract_adapter(html: str) -> str:
    """从 index.html 文本提取内嵌 adapter 段（不含 script 标签）。"""
    assert html.count(_MARKER) == 1, "内嵌 adapter 标记须恰好一处"
    start = html.index(_MARKER)
    open_end = html.index(">", html.rfind("<script", 0, start)) + 1
    close = html.index("</script>", start)
    segment = html[open_end:close]
    assert "window.JarvisAdapter" in segment, "内嵌段缺 JarvisAdapter 出口"
    return segment


def adapter_text() -> str:
    """运行时内嵌 adapter 全文（ui2-workbench/index.html 内嵌段）。"""
    return extract_adapter(INDEX.read_text(encoding="utf-8"))


def write_adapter(directory: Path) -> Path:
    """把内嵌 adapter 段写成临时 .js 文件供 node harness 实跑。"""
    path = Path(directory) / "adapter-embedded.js"
    path.write_text(adapter_text(), encoding="utf-8")
    return path
