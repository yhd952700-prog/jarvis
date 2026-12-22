"""Markdown 结构唯一权威（TS 双引擎，148 批 A）。

结构判定（顶层标题/段落选取、空标题跳过与分类重置、
图片-only 段不作首段、行内去标记组装、无序条目嵌套
扁平收/有序与引用内不收/条目首段正文/空条目过滤）
唯一权威在 TS 核心
``sidecar/src/markdown-structure-judgement.ts``
（IPC ``markdown.structure``，global_legacy 信封）；
本模块只做薄适配：markdown-it-py（MIT，CommonMark
预设）解析与词片提取留 Python 数据面（percentile/
numpy 先例），typed facts（token 类型/level、行内
子节点类型树、词片不透明索引、首尾空白/含文本
布尔）进 IPC，原文/标题/条目文本不进 IPC、本地按
索引回填。核心不可用 fail-closed 上抛，绝不本地
猜结构结论。

旧契约不变：只认顶层（level 0）标题/段落；无序
条目收嵌套层，引用内条目与有序条目不收；行内文本
去标记（强调/链接/代码跨度取文本、实体解码、HTML
标签去净文本保留、软/硬换行归一为空格）；图片-only
段不作首段；空标题跳过（分类面空标题重置分类）。

``knowledge.chunker`` 的中文/纯文本结构（第X章、
一、等）语义不同，不经此出口。
"""

from __future__ import annotations

import re
from typing import Any

from markdown_it import MarkdownIt

from src.dual_engine import markdown_structure as _contract

_MD = MarkdownIt("commonmark")
_PIECE = re.compile(r"\S+")
_WS = re.compile(r"\s")


def _child_facts(child: Any, pieces: list[str]) -> dict[str, Any]:
    content = child.content if isinstance(child.content, str) else ""
    indices = []
    for match in _PIECE.finditer(content):
        indices.append(len(pieces))
        pieces.append(match.group(0))
    return {
        "kind": child.type,
        "pieces": indices,
        "lead_ws": bool(_WS.match(content)),
        "trail_ws": bool(content) and bool(_WS.match(content[-1])),
        "has_ws": bool(_WS.search(content)),
        "strip_nonempty": bool(content.strip()),
        "children": [
            _child_facts(grandchild, pieces)
            for grandchild in (child.children or [])
        ],
    }


def _facts(text: Any) -> tuple[dict[str, Any], list[str]]:
    pieces: list[str] = []
    if not isinstance(text, str) or not text.strip():
        return {"input_ok": False, "tokens": []}, pieces
    tokens = []
    for token in _MD.parse(text):
        fact: dict[str, Any] = {"type": token.type, "level": token.level}
        if token.type == "inline":
            fact["children"] = [
                _child_facts(child, pieces)
                for child in (token.children or [])
            ]
        tokens.append(fact)
    return {"input_ok": True, "tokens": tokens}, pieces


def _refill(words: Any, pieces: list[str]) -> str:
    return " ".join(
        "".join(pieces[index] for index in word) for word in (words or []))


def _judge(method: str, text: Any) -> tuple[dict[str, Any], list[str]]:
    params, pieces = _facts(text)
    verdict = _contract.judge(method, _contract.GLOBAL_SPACE, params)
    return verdict, pieces


def first_heading(text: str) -> str:
    """首个非空顶层标题的去标记文本；无则空串。"""
    verdict, pieces = _judge("first_heading", text)
    return _refill(verdict.get("words"), pieces)


def first_paragraph(text: str) -> str:
    """首个含真实文本的顶层段落去标记文本；无则空串。"""
    verdict, pieces = _judge("first_paragraph", text)
    return _refill(verdict.get("words"), pieces)


def categorized_bullet_items(text: str) -> list[tuple[str, str]]:
    """(分类, 条目文本) 列表：顶层标题定分类，无序条目按文档序。"""
    verdict, pieces = _judge("categorized_bullet_items", text)
    return [
        (_refill(item.get("category"), pieces),
         _refill(item.get("body"), pieces))
        for item in (verdict.get("items") or [])
    ]
