"""HTML 文本提取唯一权威（lxml.html，全球扩展第二十七批分片 A）。

旧面是 knowledge/extractors 手写 ``_HtmlTextParser``（stdlib
html.parser 回调状态机）。探针实测七类缺陷：标题自动闭合丢层级
（``<h1>Alpha<h2>Beta`` 时 Alpha 无 ``#``）、svg title 与正文晚
title 劫持文档标题、多 title 后者胜、select option 与 dl dt/dd
粘连、li>p 孤 ``-`` 块、单元格内标题与正文粘连、iframe fallback
文本泄漏。回调状态机读不懂树结构（隐含闭合、命名空间、head/body
归属），逐条打补丁只会继续漏。

本模块单出口委托 lxml.html（BSD-3-Clause，锁 6.1.3，pyproject 直接
声明 ``lxml>=6.0.0`` 已在位，XML 面第十七批 A 已用）做解析，树
遍历只做产品契约：

1. 标题成 markdown ``#`` 行（chunker heading_path 契约）、列表项
   ``- `` 前缀、表格行 ``| a | b |``、块间空行、行内空白折叠。
2. script/style/noscript/template/iframe 子树不进正文；文档标题
   只认 head 首个 ``<title>``（svg/正文 title 不劫持、不进正文）。
3. fail-closed：非 str、lxml 缺失、libxml2 FATAL 资源限额（超深
   嵌套会静默截断正文）一律 :class:`HtmlTextError`，不回落手写
   解析器。空输入返回空文本，由调用方按既有契约判空文档。

解析器硬化与 xml_parse 同口径：``recover=True``（HTML 本就容错，
畸形标记按浏览器式修复）、``no_network=True``（不取外部 DTD/实体）、
``huge_tree=False``（深度/文本走 libxml2 默认上限，超限 FATAL 拒绝）。
输入是已解码 str（编码判定归 text_decode 唯一权威），强制 UTF-8
喂解析器，meta charset 不得二次解码。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

__all__ = ["HtmlText", "HtmlTextError", "extract_html_text"]


class HtmlTextError(ValueError):
    """HTML 文本提取失败或被安全策略拒绝（fail-closed，不回落手写）。"""


@dataclass(frozen=True)
class HtmlText:
    """提取结果：文档标题（head 首个 title，无则 None）与正文文本。"""

    title: Optional[str]
    text: str


_SKIP_TAGS = frozenset(
    {"script", "style", "noscript", "template", "iframe", "head", "title"}
)
_BLOCK_TAGS = frozenset(
    {
        "p", "div", "section", "article", "header", "footer", "main",
        "aside", "ul", "ol", "dl", "blockquote", "pre", "figure",
        "figcaption", "hr", "form", "fieldset", "legend", "button",
        "address", "details", "summary", "dt", "dd", "option",
        "optgroup", "caption", "hgroup", "search",
    }
)
_HEADING_TAGS = frozenset({f"h{level}" for level in range(1, 7)})
_TABLE_SECTION_TAGS = frozenset({"thead", "tbody", "tfoot", "colgroup"})


def _local_name(node: Any) -> str:
    tag = node.tag
    if not isinstance(tag, str):
        return ""  # 注释/处理指令节点
    return tag.rsplit("}", 1)[-1].lower()


def _collapse(parts: List[str]) -> str:
    return " ".join("".join(parts).split())


class _Walker:
    """树遍历成块：块级元素 flush、行内文本累积、特殊结构单列。"""

    def __init__(self) -> None:
        self.blocks: List[str] = []
        self._buffer: List[str] = []

    def _flush(self, prefix: str = "") -> None:
        text = _collapse(self._buffer)
        self._buffer = []
        if text:
            self.blocks.append(f"{prefix}{text}")

    def _inline_text(self, node: Any) -> str:
        """子树行内文本：跳过 skip 子树，块/br 边界作空格。"""
        parts: List[str] = []

        def collect(current: Any) -> None:
            if current.text:
                parts.append(current.text)
            for child in current:
                name = _local_name(child)
                if name in _SKIP_TAGS:
                    pass
                elif name == "br":
                    parts.append(" ")
                elif name in _BLOCK_TAGS or name in _HEADING_TAGS or name in (
                    "li", "tr", "td", "th", "table",
                ):
                    parts.append(" ")
                    collect(child)
                    parts.append(" ")
                else:
                    collect(child)
                if child.tail:
                    parts.append(child.tail)

        collect(node)
        return _collapse(parts)

    def walk_children(self, node: Any) -> None:
        if node.text:
            self._buffer.append(node.text)
        for child in node:
            self.walk(child)
            if child.tail:
                self._buffer.append(child.tail)

    def walk(self, node: Any) -> None:
        name = _local_name(node)
        if not name or name in _SKIP_TAGS:
            return
        if name in _HEADING_TAGS:
            self._flush()
            self._walk_heading(node, int(name[1]))
            return
        if name == "li":
            self._flush()
            self._walk_li(node)
            return
        if name == "table":
            self._flush()
            self._walk_table(node)
            self._flush()
            return
        if name == "tr":
            self._flush()
            self._walk_row(node)
            return
        if name == "br":
            self._buffer.append("\n")
            return
        if name in _BLOCK_TAGS:
            self._flush()
            self.walk_children(node)
            self._flush()
            return
        # 行内元素：文本进缓冲，子元素递归（块级子元素自行 flush）。
        self.walk_children(node)

    def _walk_heading(self, node: Any, level: int) -> None:
        # libxml2 不做 h1 后接 h2 的隐含闭合，内层标题嵌在外层里：
        # 外层文本（不含内层标题子树）先成行，内层标题再单独成行。
        nested = [c for c in node if _local_name(c) in _HEADING_TAGS]
        if not nested:
            text = self._inline_text(node)
            if text:
                self.blocks.append(f"{'#' * level} {text}")
            return
        parts: List[str] = []
        if node.text:
            parts.append(node.text)
        for child in node:
            if _local_name(child) in _HEADING_TAGS:
                text = _collapse(parts)
                if text:
                    self.blocks.append(f"{'#' * level} {text}")
                parts = []
                self._walk_heading(child, int(_local_name(child)[1]))
            else:
                parts.append(self._inline_text(child))
            if child.tail:
                parts.append(child.tail)
        text = _collapse(parts)
        if text:
            self.blocks.append(f"{'#' * level} {text}")

    def _walk_li(self, node: Any) -> None:
        # li 自身行内文本成 '- ...' 块；块级/标题/嵌套列表子元素
        # 单独成块且不留孤 '-'（旧面 li>p 产孤 '-' 块）。
        outer_buffer = self._buffer
        self._buffer = []
        if node.text:
            self._buffer.append(node.text)
        emitted = False
        for child in node:
            child_name = _local_name(child)
            if child_name in _BLOCK_TAGS and child_name not in ("ul", "ol", "dl"):
                # p 等块级子元素并入 li 文本，不单独成块。
                self._buffer.append(" ")
                self._buffer.append(self._inline_text(child))
                self._buffer.append(" ")
            elif child_name in _HEADING_TAGS or child_name in (
                "ul", "ol", "dl", "table",
            ) or child_name == "li":
                self._flush("- ")
                emitted = True
                self.walk(child)
            else:
                self.walk(child)
            if child.tail:
                self._buffer.append(child.tail)
        text = _collapse(self._buffer)
        self._buffer = outer_buffer
        if text:
            self.blocks.append(f"- {text}")
        elif not emitted:
            self.blocks.append("-")

    def _walk_table(self, node: Any) -> None:
        if node.text and node.text.strip():
            self._buffer.append(node.text)
            self._flush()
        for child in node:
            name = _local_name(child)
            if name == "tr":
                self._flush()
                self._walk_row(child)
            elif name in _TABLE_SECTION_TAGS:
                for grandchild in child:
                    if _local_name(grandchild) == "tr":
                        self._flush()
                        self._walk_row(grandchild)
                    if grandchild.tail and grandchild.tail.strip():
                        self._buffer.append(grandchild.tail)
                        self._flush()
            elif name == "caption":
                self._flush()
                text = self._inline_text(child)
                if text:
                    self.blocks.append(text)
            elif name not in _SKIP_TAGS:
                self.walk(child)
            if child.tail and child.tail.strip():
                self._flush()
                self._buffer.append(child.tail)
                self._flush()

    def _walk_row(self, node: Any) -> None:
        cells = [
            self._inline_text(child)
            for child in node
            if _local_name(child) in ("td", "th")
        ]
        cells = [cell for cell in cells if cell]
        if cells:
            self.blocks.append("| " + " | ".join(cells) + " |")

    def result(self) -> str:
        self._flush()
        return "\n\n".join(self.blocks).strip()


def _document_title(root: Any) -> Optional[str]:
    # 只认 head 首个 title；svg/正文 title 在遍历面已跳过、不劫持。
    for node in root.iter():
        if _local_name(node) == "head":
            for child in node:
                if _local_name(child) == "title":
                    text = _collapse([child.text or ""])
                    return text or None
            return None
    return None


def extract_html_text(html_text: str) -> HtmlText:
    """HTML 字符串 -> (文档标题, 结构保留正文)；失败抛 HtmlTextError。"""
    if not isinstance(html_text, str):
        raise HtmlTextError(
            f"HTML 输入类型不支持：{type(html_text).__name__}"
        )
    if not html_text.strip():
        return HtmlText(title=None, text="")
    # 延迟导入 lxml（冷导入约 200ms）：只在真提取 HTML 时付费；
    # 缺失即 fail-closed，不回落手写解析器。
    try:
        from lxml import html as lxml_html
    except ImportError as exc:
        raise HtmlTextError("lxml 未安装，HTML 文本提取不可用") from exc
    parser = lxml_html.HTMLParser(
        encoding="utf-8",
        recover=True,
        no_network=True,
        huge_tree=False,
    )
    try:
        root = lxml_html.fromstring(html_text.encode("utf-8"), parser=parser)
    except Exception as exc:  # lxml ParserError/XMLSyntaxError/ValueError
        raise HtmlTextError(f"HTML 解析失败：{exc}") from exc
    # FATAL（如超深嵌套 ERR_RESOURCE_LIMIT）意味着正文已被静默截断，
    # 拒绝入库而非丢内容；普通畸形标记的 ERROR 按容错修复放行。
    for entry in parser.error_log:
        if entry.level_name == "FATAL":
            raise HtmlTextError(f"HTML 解析被资源限额拒绝：{entry.message}")
    title = _document_title(root)
    walker = _Walker()
    walker.walk(root)
    return HtmlText(title=title, text=walker.result())
