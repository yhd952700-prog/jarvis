"""Markdown 结构唯一权威（markdown-it-py，全球扩展第十五批分片 A）。

旧面两处手写行扫描：``gateway.skill_import`` 的标题/首段提取与
``gateway.a2a`` 记忆导入的标题分类/无序条目提取。行扫描读不懂
CommonMark 结构：代码围栏内的 ``# 注释`` 被当标题、首段取到
```` ``` ```` 本身、``#hashtag`` 被当标题、Setext 标题漏检、
缩进代码/引用内标题误收、行内标记原样进技能名/描述/记忆条目。

本模块单出口委托 markdown-it-py（MIT，随包锁 4.3.0，CommonMark
预设）做结构判定，只做三件收紧：

1. 只认顶层（level 0）标题/段落；引用、列表、代码块内的同形
   内容不冒充。无序条目收嵌套层（旧面 strip 后扁平收的契约），
   但引用内条目不收、有序条目不收（旧契约）。
2. 行内文本去标记：强调/链接/代码跨度取文本、实体解码、HTML
   标签去净文本保留、软/硬换行归一为空格。
3. 图片-only 段不作首段（alt 不是描述）；空标题跳过（分类面
   空标题重置分类，保旧契约）。

``knowledge.chunker`` 的中文/纯文本结构（第X章、一、等）语义
不同，不经此出口。
"""

from __future__ import annotations

import re
from typing import List, Tuple

from markdown_it import MarkdownIt

_MD = MarkdownIt("commonmark")
_WS = re.compile(r"\s+")


def _inline_text(token, *, _in_image: bool = False) -> Tuple[str, bool]:
    """(去标记文本, 是否含图片外文本)。"""
    parts: List[str] = []
    has_text = False
    for child in token.children or []:
        if child.type in ("text", "code_inline"):
            parts.append(child.content)
            if child.content.strip() and not _in_image:
                has_text = True
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
        elif child.type == "image":
            alt, _ = _inline_text(child, _in_image=True)
            parts.append(alt)
        elif child.type == "html_inline":
            continue
        elif child.children:
            text, child_has = _inline_text(child, _in_image=_in_image)
            parts.append(text)
            has_text = has_text or child_has
    return _WS.sub(" ", "".join(parts)).strip(), has_text


def _tokens(text: str):
    if not isinstance(text, str) or not text.strip():
        return []
    return _MD.parse(text)


def first_heading(text: str) -> str:
    """首个非空顶层标题的去标记文本；无则空串。"""
    tokens = _tokens(text)
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.level == 0:
            if index + 1 < len(tokens) and tokens[index + 1].type == "inline":
                heading, _ = _inline_text(tokens[index + 1])
                if heading:
                    return heading
    return ""


def first_paragraph(text: str) -> str:
    """首个含真实文本的顶层段落去标记文本；无则空串。"""
    tokens = _tokens(text)
    for index, token in enumerate(tokens):
        if token.type == "paragraph_open" and token.level == 0:
            if index + 1 < len(tokens) and tokens[index + 1].type == "inline":
                para, has_text = _inline_text(tokens[index + 1])
                if para and has_text:
                    return para
    return ""


def categorized_bullet_items(text: str) -> List[Tuple[str, str]]:
    """(分类, 条目文本) 列表：顶层标题定分类，无序条目按文档序。

    条目文本取条目内首个段落的去标记文本；空条目不收。引用内
    条目与有序条目不收；嵌套无序条目扁平收（旧契约）。
    """
    items: List[Tuple[str, str]] = []
    category = ""
    list_stack: List[str] = []          # "bullet" / "ordered"
    item_stack: List[dict] = []         # 待填正文的条目占位
    blockquote_depth = 0
    tokens = _tokens(text)
    for index, token in enumerate(tokens):
        if token.type == "blockquote_open":
            blockquote_depth += 1
        elif token.type == "blockquote_close":
            blockquote_depth = max(0, blockquote_depth - 1)
        elif token.type == "heading_open" and token.level == 0 \
                and blockquote_depth == 0:
            if index + 1 < len(tokens) and tokens[index + 1].type == "inline":
                category, _ = _inline_text(tokens[index + 1])
        elif token.type == "bullet_list_open":
            list_stack.append("bullet")
        elif token.type == "ordered_list_open":
            list_stack.append("ordered")
        elif token.type in ("bullet_list_close", "ordered_list_close"):
            if list_stack:
                list_stack.pop()
        elif token.type == "list_item_open":
            collect = bool(list_stack) and list_stack[-1] == "bullet" \
                and blockquote_depth == 0
            entry = {"category": category, "body": None, "collect": collect}
            item_stack.append(entry)
            if collect:
                items.append(entry)  # type: ignore[arg-type]
        elif token.type == "list_item_close":
            if item_stack:
                item_stack.pop()
        elif token.type == "paragraph_open" and item_stack:
            entry = item_stack[-1]
            if entry["collect"] and entry["body"] is None:
                if index + 1 < len(tokens) \
                        and tokens[index + 1].type == "inline":
                    entry["body"], _ = _inline_text(tokens[index + 1])
    return [(e["category"], e["body"]) for e in items  # type: ignore[attr-defined]
            if e["body"]]  # type: ignore[attr-defined]
