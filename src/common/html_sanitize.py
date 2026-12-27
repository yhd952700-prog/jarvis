"""HTML 清洗唯一权威（nh3，be-add2 分片 A，2026-12-20）。

旧面是 ``security/input_sanitizer.XssGuard`` 手写正则清洗三档
（``_strip_all_tags``/``_remove_dangerous_tags``/``_clean_attributes``）：
正则读不懂 HTML 树（嵌套/命名空间/畸形标记/属性引号变体），
svg/math/form/select 等上下文里的事件属性与 javascript: URI
靠黑名单枚举必然漏。本模块单出口委托 nh3（MIT，实测 0.3.8，
Rust ammonia 绑定，零传递依赖）做白名单清洗：

* ``clean_html_fragment``（moderate）：富文本呈现面——保留安全
  结构标签与链接（http/https/mailto），script/style/iframe/svg/
  math/form 等整棵子树连内容删除，事件属性/style 属性全剥，
  外链强制 ``rel="noopener noreferrer"``。
* ``clean_html_document``（知识/邮件摄入面）：在 fragment 白名单
  上额外保留 head/title/meta（作者/日期元数据不丢）与 class/id
  （正文识别启发式要用，非 XSS 向量），清洗后才进
  web_extract/html_text 提取，提取面不再直面未清洗标记。
* ``strip_html_to_text``（strict）：剥全部标签且 script/style 等
  内容不进文本。
* ``escape_html_text``（lenient）：纯文本转义进 HTML 上下文。

fail-closed：nh3 缺失或清洗抛错一律 :class:`HtmlSanitizeError`，
绝不回落手写正则。输入上限在进解析器前检查，防解析炸弹。
"""
from __future__ import annotations

import html as _html
from typing import Any, Dict

from .text_value import exact_text_or_none

__all__ = [
    "HtmlSanitizeError",
    "clean_html_document",
    "clean_html_fragment",
    "escape_html_text",
    "html_sanitize_status",
    "strip_html_to_text",
]

#: 进 nh3 的输入字符上限（知识库上传上限 20MB；清洗面 4M 字符
#: 已远超任何富文本/邮件正文，超限拒绝而非截断冒充已清洗）。
MAX_INPUT_CHARS = 4_000_000

_FRAGMENT_TAGS = frozenset({
    "a", "abbr", "b", "blockquote", "br", "caption", "cite", "code",
    "dd", "del", "details", "summary", "div", "dl", "dt", "em",
    "h1", "h2", "h3", "h4", "h5", "h6", "hr", "i", "img", "ins",
    "kbd", "li", "mark", "ol", "p", "pre", "q", "s", "small", "span",
    "strong", "sub", "sup", "table", "tbody", "td", "tfoot", "th",
    "thead", "tr", "u", "ul",
})
_DOCUMENT_TAGS = _FRAGMENT_TAGS | {
    "html", "head", "body", "title", "meta",
    # 结构标签必须保留：剥掉 aside/footer/nav 标签会把噪声文本
    # 并入正文，trafilatura 去噪与 html_text 分块随之失效。
    "article", "aside", "footer", "header", "nav", "main", "section",
    "figure", "figcaption", "address", "hgroup", "search", "time",
}
#: 连内容一起删的标签（只剥标签会把脚本源码/样式留成文本）。
_CLEAN_CONTENT_TAGS = frozenset({
    "script", "style", "iframe", "object", "embed", "form",
    "noscript", "template", "svg", "math", "link", "base",
    "input", "button", "textarea", "select", "option", "video",
    "audio", "source", "track", "canvas", "map", "area",
})
_FRAGMENT_ATTRS = {
    "a": {"href", "title"},
    "abbr": {"title"},
    "blockquote": {"cite"},
    "img": {"src", "alt", "title", "width", "height"},
    "q": {"cite"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan", "scope"},
    "ol": {"start"},
    "li": {"value"},
    "time": {"datetime"},
}
_DOCUMENT_ATTRS = {
    **_FRAGMENT_ATTRS,
    # class/id 供正文识别启发式；style 属性仍全剥（CSS 注入面）。
    "*": {"class", "id", "title", "lang", "dir"},
    "meta": {"name", "content", "property", "charset"},
    "html": {"lang"},
}
_URL_SCHEMES = frozenset({"http", "https", "mailto"})


class HtmlSanitizeError(ValueError):
    """HTML 清洗失败或被安全策略拒绝（fail-closed，不回落手写）。"""


def _nh3() -> Any:
    try:
        import nh3
    except ImportError as exc:
        raise HtmlSanitizeError("nh3 未安装，HTML 清洗不可用") from exc
    return nh3


def _check(value: Any) -> str:
    # Exact text only (text-check): str subclasses carry hooks and
    # an attacker-chosen type name must never echo into the error.
    text = exact_text_or_none(value, MAX_INPUT_CHARS)
    if text is None:
        raise HtmlSanitizeError("HTML 输入类型不支持或超限")
    return text


def clean_html_fragment(value: str) -> str:
    """富文本片段白名单清洗（moderate）；失败抛 HtmlSanitizeError。"""
    text = _check(value)
    if not text:
        return ""
    try:
        return _nh3().clean(
            text,
            tags=set(_FRAGMENT_TAGS),
            clean_content_tags=set(_CLEAN_CONTENT_TAGS),
            attributes={k: set(v) for k, v in _FRAGMENT_ATTRS.items()},
            url_schemes=set(_URL_SCHEMES),
            strip_comments=True,
            link_rel="noopener noreferrer",
        )
    except HtmlSanitizeError:
        raise
    except Exception as exc:  # noqa: BLE001 - fail-closed 统一出口
        raise HtmlSanitizeError(f"HTML 清洗失败：{type(exc).__name__}") from exc


def clean_html_document(value: str) -> str:
    """整文档清洗（知识/邮件摄入前置）：保 head 元数据与结构。

    nh3 是片段清洗器，会剥 html/head/body 外壳；清洗后把
    title/meta 重组进 head、其余进 body 还原整文档，否则
    trafilatura 正文识别与作者/日期元数据提取失效（实测）。
    重组只搬运已清洗标记，不做任何手写清洗判定。
    """
    text = _check(value)
    if not text:
        return ""
    try:
        cleaned = _nh3().clean(
            text,
            tags=set(_DOCUMENT_TAGS),
            clean_content_tags=set(_CLEAN_CONTENT_TAGS - {"link"}),
            attributes={k: set(v) for k, v in _DOCUMENT_ATTRS.items()},
            url_schemes=set(_URL_SCHEMES),
            strip_comments=True,
            link_rel="noopener noreferrer",
        )
    except HtmlSanitizeError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HtmlSanitizeError(f"HTML 清洗失败：{type(exc).__name__}") from exc
    import re

    head_parts = re.findall(
        r"<title>.*?</title>|<meta\b[^>]*>", cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    body = re.sub(
        r"<title>.*?</title>|<meta\b[^>]*>", "", cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return (
        "<html><head>" + "".join(head_parts) + "</head><body>"
        + body + "</body></html>"
    )


def strip_html_to_text(value: str) -> str:
    """strict：剥全部标签，script/style 等内容不进文本。"""
    text = _check(value)
    if not text:
        return ""
    try:
        return _nh3().clean(
            text,
            tags=set(),
            clean_content_tags=set(_CLEAN_CONTENT_TAGS),
            attributes={},
            strip_comments=True,
            link_rel=None,
        )
    except HtmlSanitizeError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HtmlSanitizeError(f"HTML 清洗失败：{type(exc).__name__}") from exc


def escape_html_text(value: str) -> str:
    """lenient：纯文本转义（不解析标记，全部按字面呈现）。"""
    return _html.escape(_check(value), quote=True)


def html_sanitize_status() -> Dict[str, Any]:
    """状态档：清洗引擎是否可用（不摊内容）。"""
    try:
        import nh3

        version = exact_text_or_none(
            getattr(nh3, "__version__", ""), 64) or ""
        return {"engine": "nh3", "enabled": True,
                "version": version or None}
    except ImportError:
        return {"engine": "nh3", "enabled": False, "version": None}
