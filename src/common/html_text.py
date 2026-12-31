"""HTML 文本提取唯一权威（lxml.html 探针 + TS 判定，双引擎 255A）。

旧面是 knowledge/extractors 手写 ``_HtmlTextParser``（stdlib
html.parser 回调状态机）。探针实测七类缺陷：标题自动闭合丢层级
（``<h1>Alpha<h2>Beta`` 时 Alpha 无 ``#``）、svg title 与正文晚
title 劫持文档标题、多 title 后者胜、select option 与 dl dt/dd
粘连、li>p 孤 ``-`` 块、单元格内标题与正文粘连、iframe fallback
文本泄漏。回调状态机读不懂树结构（隐含闭合、命名空间、head/body
归属），逐条打补丁只会继续漏。

本模块单出口委托 lxml.html（BSD-3-Clause，锁 6.1.3，pyproject 直接
声明 ``lxml>=6.0.0`` 已在位，XML 面第十七批 A 已用）做解析；
判定（类型/空门、lxml 缺失与解析/FATAL 错误选取、head 首个
title 选取、整棵树遍历分块：标题成 markdown ``#`` 行、列表项
``- `` 前缀、表格行 ``| a | b |``、块间空行、行内空白折叠、
script/style/noscript/template/iframe 子树不进正文）唯一权威在
TS 核 ``sidecar/src/html-text-judgement.ts``（IPC ``html.text``，
global_legacy 信封——本模块不接触账号/Space，Space 门归调用方）；
本模块只按旧序探针（isinstance、strip、lxml 导入/解析器/解析、
error_log 扫描、树形提取），typed facts（布尔、标签名哈希与
文本 token 身份/空白边界旗标）进 IPC，HTML/正文/标题/标签名/
异常原文不进 IPC、本地按 token 身份回填，核心不可用 fail-closed
（连空输入结果也不本地编造）。

fail-closed：非 str、lxml 缺失、libxml2 FATAL 资源限额（超深
嵌套会静默截断正文）一律 :class:`HtmlTextError`，不回落手写
解析器。空输入返回空文本，由调用方按既有契约判空文档。

解析器硬化与 xml_parse 同口径：``recover=True``（HTML 本就容错，
畸形标记按浏览器式修复）、``no_network=True``（不取外部 DTD/实体）、
``huge_tree=False``（深度/文本走 libxml2 默认上限，超限 FATAL 拒绝）。
输入是已解码 str（编码判定归 text_decode 唯一权威），强制 UTF-8
喂解析器，meta charset 不得二次解码。
"""

from __future__ import annotations

import hashlib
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


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import html_text_judgement as contract

    return contract.judge("html_text_judgement", params)


def _text_fact(value: Any, tokens: List[str]) -> Any:
    # 空白切分探针（Python split 语义）：只有 token 身份与
    # 首尾空白旗标进 IPC，token 原文留本地回填（收窄登记）。
    if not value:
        return None
    ids = []
    for part in value.split():
        ids.append(len(tokens))
        tokens.append(part)
    return [value[0].isspace(), value[-1].isspace(), ids]


def _tree_fact(node: Any, tokens: List[str]) -> list:
    # 本地名提取探针（命名空间剥离 + lower）：只有标签名
    # 哈希进 IPC，分类判定在 TS 核（收窄登记）。
    tag = node.tag
    name = tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""
    return [
        hashlib.sha256(name.encode("utf-8")).hexdigest() if name else None,
        _text_fact(node.text, tokens),
        _text_fact(node.tail, tokens),
        [_tree_fact(child, tokens) for child in node],
    ]


def _refill(pieces: Any, tokens: List[str]) -> str:
    parts = []
    for piece in pieces:
        if isinstance(piece, str):
            parts.append(piece)
        else:
            parts.append("".join(tokens[index] for index in piece))
    return "".join(parts)


def extract_html_text(html_text: str) -> HtmlText:
    """HTML 字符串 -> (文档标题, 结构保留正文)；失败抛 HtmlTextError。"""
    facts: dict[str, Any] = {"is_str": isinstance(html_text, str)}
    probe_exc: BaseException | None = None
    import_exc: BaseException | None = None
    parse_exc: BaseException | None = None
    fatal_message: Any = None
    tokens: List[str] = []

    if facts["is_str"]:
        try:
            strip_empty = not html_text.strip()
        except BaseException as exc:  # noqa: BLE001 - 旧序探针
            probe_exc = exc
            facts["strip_error"] = True
            strip_empty = False
        facts["strip_empty"] = strip_empty
        if probe_exc is None and not strip_empty:
            probe_exc, import_exc, parse_exc, fatal_message = _probe_parse(
                facts, html_text, tokens
            )
    verdict = _judge(facts)
    action = verdict.get("action")
    if action == "error_type":
        raise HtmlTextError(
            f"HTML 输入类型不支持：{type(html_text).__name__}"
        )
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "empty":
        return HtmlText(title=None, text="")
    if action == "error_lxml_missing":
        raise HtmlTextError(
            "lxml 未安装，HTML 文本提取不可用"
        ) from import_exc
    if action == "error_parse":
        raise HtmlTextError(f"HTML 解析失败：{parse_exc}") from parse_exc
    if action == "error_fatal":
        raise HtmlTextError(f"HTML 解析被资源限额拒绝：{fatal_message}")
    if action == "ok":
        title_pieces = verdict.get("title_pieces")
        return HtmlText(
            title=(
                _refill(title_pieces, tokens)
                if title_pieces is not None
                else None
            ),
            text=_refill(verdict.get("text_pieces") or [], tokens),
        )
    raise HtmlTextError("HTML 文本判定核心返回无效结果")


def _probe_parse(facts, html_text, tokens):
    # 延迟导入 lxml（冷导入约 200ms）：只在真提取 HTML 时付费；
    # 缺失即 fail-closed，不回落手写解析器。
    try:
        from lxml import html as lxml_html
    except ImportError as exc:
        facts["import_error"] = "import"
        return None, exc, None, None
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        facts["import_error"] = "other"
        return exc, None, None, None
    facts["import_error"] = "none"
    try:
        parser = lxml_html.HTMLParser(
            encoding="utf-8",
            recover=True,
            no_network=True,
            huge_tree=False,
        )
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        facts["parser_error"] = True
        return exc, None, None, None
    try:
        root = lxml_html.fromstring(
            html_text.encode("utf-8"), parser=parser
        )
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        if isinstance(exc, Exception):
            facts["parse_error"] = True
            return None, None, exc, None
        facts["parse_probe_error"] = True
        return exc, None, None, None
    # FATAL（如超深嵌套 ERR_RESOURCE_LIMIT）意味着正文已被静默截断，
    # 拒绝入库而非丢内容；普通畸形标记的 ERROR 按容错修复放行。
    try:
        for entry in parser.error_log:
            if entry.level_name == "FATAL":
                facts["fatal_error"] = True
                return None, None, None, entry.message
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        facts["error_log_error"] = True
        return exc, None, None, None
    try:
        facts["tree"] = _tree_fact(root, tokens)
    except BaseException as exc:  # noqa: BLE001 - 旧序探针
        facts["tree_error"] = True
        return exc, None, None, None
    return None, None, None, None
