"""markdown-it-py Markdown 结构唯一权威等价/负测（全球扩展第十五批分片 A）。

旧面两处手写行扫描（替换前探针实测）：
- ``gateway.skill_import._heading_of/_first_paragraph``：代码围栏内
  ``# 注释`` 当技能名、首段取 ```` ``` ````、``#hashtag`` 当标题、
  Setext 标题漏检、缩进代码/引用内标题误收、行内标记原样进名/描述。
- ``gateway.a2a.parse_memory_import`` Markdown 分支：围栏内 ``#``/``-``
  当分类/条目、``#hashtag`` 当分类、行内标记原样进记忆条目。

新单出口 ``src.common.markdown_structure`` 委托 markdown-it-py
（MIT，锁 4.3.0，CommonMark）：只认顶层标题/段落/无序条目，
行内文本去标记、实体解码；围栏/缩进代码/引用/有序列表不冒充，
图片-only 段不作描述。knowledge/chunker 的中文/纯文本结构语义
不同，不经此出口。
"""

from __future__ import annotations

import pytest

from src.common.markdown_structure import (
    categorized_bullet_items,
    first_heading,
    first_paragraph,
)
from src.gateway.a2a import parse_memory_import
from src.gateway.skill_import import parse_agent_skill


@pytest.mark.parametrize("body,heading,para", [
    # 旧两面一致的普通契约逐值保留
    ("# Title\n\nFirst para.\n", "Title", "First para."),
    ("## Sub\n\nDesc line one\nline two\n\nnext\n", "Sub", "Desc line one line two"),
    ("para first\n\n# Later\n", "Later", "para first"),
    ("# \n\n## Second\n\npara\n", "Second", "para"),
    ("", "", ""),
    ("no heading, just text\n", "", "no heading, just text"),
    # 行内标记去净、实体解码、闭合井号不进名（旧面原样保留）
    ("# Real **Bold** [link](https://x) `code` ##\n\n"
     "Desc *em* `code` [txt](u) &amp; more\n",
     "Real Bold link code", "Desc em code txt & more"),
    # Setext 标题（旧面漏检、且把标题+下划线当首段）
    ("Setext Title\n===\n\npara text\n", "Setext Title", "para text"),
    # 围栏代码不冒充标题/首段（旧面取围栏内 # 与 ``` 本身）
    ("```\n# not heading\n- not para\n```\n\n# Real\n\nReal para.\n",
     "Real", "Real para."),
    ("~~~\n# not heading\n~~~\n\npara only\n", "", "para only"),
    # #hashtag 不是标题（旧面误收）；它本身是首段
    ("#hashtag\n\npara\n", "", "#hashtag"),
    # 缩进代码/引用内标题不冒充顶层标题（旧面误收）
    ("    # indented code\n\n> # quoted\n\npara\n", "", "para"),
    ("> quoted para\n\nreal para\n", "", "real para"),
    # 列表/hr 不作首段（旧面把列表行/hr 当描述）
    ("- list first\n- second\n\npara after\n", "", "para after"),
    ("---\n\npara after hr\n", "", "para after hr"),
    # 图片-only 段不作描述（alt 不是描述），取下一段
    ("![alt text](img.png)\n\nreal description\n", "", "real description"),
    # HTML 标签去净、文本保留
    ("# Title <span>x</span>\n\npara <b>bold</b> end\n",
     "Title x", "para bold end"),
])
def test_first_heading_and_paragraph(body, heading, para):
    assert first_heading(body) == heading
    assert first_paragraph(body) == para


def test_skill_import_name_description_fallback_contract():
    skill = parse_agent_skill(
        "SKILL.md", "```\n# fake\n```\n\n# **Real Skill**\n\nDoes *things* well.\n")
    assert skill.name == "Real Skill"
    assert skill.description == "Does things well."


@pytest.mark.parametrize("text,expected", [
    # 旧契约：标题分类 + -/* 条目、条目顺序、空分类无标签
    ("# Work\n- alpha\n* beta\n# Life\n- gamma\n",
     [("Work", "alpha"), ("Work", "beta"), ("Life", "gamma")]),
    ("- orphan\n", [("", "orphan")]),
    ("# A\n- one\n# \n- two\n", [("A", "one"), ("", "two")]),
    # 嵌套无序条目旧面扁平收（strip 后 - 开头），保留
    ("# A\n- parent\n  - child\n", [("A", "parent"), ("A", "child")]),
    # 行内标记去净（旧面原样进记忆）
    ("# **Work**\n- do *this* `now` &amp; later\n",
     [("Work", "do this now & later")]),
    # 围栏内 #/- 不冒充（旧面误收为分类/条目）
    ("```\n# Fake\n- fake item\n```\n# Real\n- real item\n",
     [("Real", "real item")]),
    # #hashtag 不是分类；有序/引用条目旧面不收，保留不收
    ("#hashtag\n- item\n1. ordered\n> - quoted\n",
     [("", "item")]),
    # Setext 标题作分类（旧面漏检）
    ("Work\n===\n- alpha\n", [("Work", "alpha")]),
    ("", []),
    ("just prose\n", []),
])
def test_categorized_bullet_items(text, expected):
    assert categorized_bullet_items(text) == expected


def test_memory_import_markdown_contract():
    entries, fmt, errors = parse_memory_import(
        b"```\n# Fake\n- fake\n```\n# Work\n- **alpha**\n", "m.md")
    assert fmt == "markdown"
    assert errors == []
    assert entries == [{"text": "alpha", "source": "import", "tags": ["Work"]}]


def test_memory_import_markdown_empty_error_contract():
    entries, fmt, errors = parse_memory_import("只有散文\n".encode(), "m.md")
    assert entries == []
    assert fmt == "markdown"
    assert errors == ["Markdown 里没有找到可导入的条目（用“- 内容”每行一条，# 标题可作分类）"]
