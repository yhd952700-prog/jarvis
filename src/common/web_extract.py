"""网页正文提取唯一权威（Trafilatura，后端新增分片 C，2026-12-20）。

知识库 HTML 入库此前只有 ``src/common/html_text`` 的 lxml 全文面：
导航、页眉、侧栏、页脚广告噪声与正文一起入库，检索被噪声污染，
且无作者/日期元数据。本模块单出口委托 Trafilatura（Apache-2.0，
实测 2.4.0；传递依赖 courlan/htmldate 同为 Apache-2.0、
dateparser BSD-3-Clause，lxml/charset-normalizer/urllib3 已在树内）
做正文识别与元数据提取，输出 markdown 正文 + 标题/作者/日期。

诚实回落（fail-closed，不编造）：Trafilatura 缺失、抛错、提取
为空或过短（非文章页如短手册/表格页，正文识别会丢结构）、输入
超限时，回落既有 lxml 全文面，并以 ``method="lxml-fulltext"`` 与
``fallback_reason`` 标注来源；调用方把标注写进文档 metadata，
前端按档呈现，不把回落冒充正文提取。

安全边界：只解析调用方已取得的 HTML 字符串，不新增任何抓取面
（抓取仍走既有 egress/net_guard）；输入字符上限在进解析器前
检查，防解析炸弹；全文面自身带 libxml2 资源限额（html_text）。
Space 门沿知识库入库既有口径，本模块不接触账号/Space。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from src.common.html_text import HtmlTextError, extract_html_text

__all__ = [
    "WebArticle",
    "WebExtractError",
    "extract_web_article",
    "web_extract_status",
]

#: 进 Trafilatura 的输入字符上限。知识库上传上限 20MB，网页正文
#: 识别对数 MB 以上输入收益为零、解析成本陡增；超限回落全文面。
MAX_INPUT_CHARS = 2_000_000
#: 正文最小长度：短于此判非文章页（短手册/说明页），回落全文面
#: 保标题层级与列表结构，不让正文识别吞掉结构。
MIN_ARTICLE_CHARS = 200


class WebExtractError(ValueError):
    """HTML 输入不合法（类型错误等）；提取失败走回落不抛此错。"""


@dataclass(frozen=True)
class WebArticle:
    """提取结果：正文 markdown、元数据与提取方式标注。"""

    text: str
    title: Optional[str]
    author: Optional[str]
    date: Optional[str]
    #: "trafilatura"（正文提取）或 "lxml-fulltext"（回落全文）。
    method: str
    #: 回落原因（method 为 trafilatura 时为 None）。
    fallback_reason: Optional[str] = None


def _fallback(html_text: str, reason: str) -> WebArticle:
    try:
        full = extract_html_text(html_text)
    except HtmlTextError as exc:
        raise WebExtractError(str(exc)) from exc
    return WebArticle(
        text=full.text,
        title=full.title,
        author=None,
        date=None,
        method="lxml-fulltext",
        fallback_reason=reason,
    )


def _clean(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    return text or None


def extract_web_article(
    html_text: str, *, max_input_chars: int = MAX_INPUT_CHARS
) -> WebArticle:
    """已取得的 HTML 字符串 -> 正文 markdown + 元数据（或标注回落）。"""
    if not isinstance(html_text, str):
        raise WebExtractError(
            f"HTML 输入类型不支持：{type(html_text).__name__}"
        )
    if not html_text.strip():
        return WebArticle(
            text="", title=None, author=None, date=None,
            method="lxml-fulltext", fallback_reason="empty_input",
        )
    # 摄入前置清洗（nh3 单出口 html_sanitize，be-add2 分片 A）：
    # script/style/iframe/svg/form 子树、事件属性、javascript: URI
    # 先剥掉，提取面（trafilatura/lxml 全文回落）只见清洗后标记；
    # head/title/meta 与 class/id 保留，元数据与正文识别不丢。
    # 清洗失败 fail-closed 抛 WebExtractError，不回落未清洗原文。
    from src.common.html_sanitize import (
        HtmlSanitizeError,
        clean_html_document,
    )

    try:
        html_text = clean_html_document(html_text)
    except HtmlSanitizeError as exc:
        raise WebExtractError(str(exc)) from exc
    if len(html_text) > max_input_chars:
        return _fallback(html_text, "input_too_large")
    # 延迟导入（冷导入含 dateparser 链）：只在真提取网页时付费；
    # 缺失即诚实回落全文面并标注，不编造正文/元数据。
    try:
        import trafilatura
    except ImportError:
        return _fallback(html_text, "trafilatura_unavailable")
    try:
        document = trafilatura.bare_extraction(
            html_text, with_metadata=True
        )
        markdown = trafilatura.extract(
            html_text, output_format="markdown"
        )
    except Exception:
        return _fallback(html_text, "trafilatura_error")
    text = (markdown or "").strip()
    if document is None or len(text) < MIN_ARTICLE_CHARS:
        return _fallback(html_text, "article_too_short")
    return WebArticle(
        text=text,
        title=_clean(getattr(document, "title", None)),
        author=_clean(getattr(document, "author", None)),
        date=_clean(getattr(document, "date", None)),
        method="trafilatura",
    )


def web_extract_status() -> Dict[str, Any]:
    """计数-only 状态档：正文提取引擎是否可用、回落面是什么。

    不摊文档名单/标题；前端知识面按此呈现「正文提取已启用 /
    回落全文」分档。
    """
    try:
        import trafilatura

        version = str(getattr(trafilatura, "__version__", "") or "")
        enabled = True
    except ImportError:
        version = ""
        enabled = False
    return {
        "engine": "trafilatura",
        "enabled": enabled,
        "version": version or None,
        "fallback": "lxml-fulltext",
    }
