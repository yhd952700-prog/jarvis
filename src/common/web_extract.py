"""网页正文提取唯一权威（Trafilatura + TS 判定，双引擎 253A）。

知识库 HTML 入库此前只有 ``src/common/html_text`` 的 lxml 全文面：
导航、页眉、侧栏、页脚广告噪声与正文一起入库，检索被噪声污染，
且无作者/日期元数据。本模块单出口委托 Trafilatura（Apache-2.0，
实测 2.4.0；传递依赖 courlan/htmldate 同为 Apache-2.0、
dateparser BSD-3-Clause，lxml/charset-normalizer/urllib3 已在树内）
做正文识别与元数据提取，输出 markdown 正文 + 标题/作者/日期。

判定（类型/空门、清洗错误翻译、超限/缺失/提取错/过短回落
选取与原因、200 字正文下限、元数据 clean-to-None、状态字典
骨架）唯一权威在 TS 核 ``sidecar/src/web-extract-judgement.ts``
（IPC ``web.extract``，global_legacy 信封——本模块不接触
账号/Space，Space 门沿知识库入库既有口径归调用方）；本模块只
按旧序探针（isinstance、strip、nh3 清洗、长度、trafilatura
导入/提取、元数据 clean、lxml 回落），typed facts（布尔与
长度）进 IPC，HTML/清洗后 HTML/正文/标题作者日期/版本串/
异常原文不进 IPC、本地回填，核心不可用 fail-closed（连空
输入回落也不本地编造）。

诚实回落（fail-closed，不编造）：Trafilatura 缺失、抛错、提取
为空或过短（非文章页如短手册/表格页，正文识别会丢结构）、输入
超限时，回落既有 lxml 全文面，并以 ``method="lxml-fulltext"`` 与
``fallback_reason`` 标注来源；调用方把标注写进文档 metadata，
前端按档呈现，不把回落冒充正文提取。

安全边界：只解析调用方已取得的 HTML 字符串，不新增任何抓取面
（抓取仍走既有 egress/net_guard）；输入字符上限在进解析器前
检查，防解析炸弹；全文面自身带 libxml2 资源限额（html_text）。
"""
from __future__ import annotations

import math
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
#: 保标题层级与列表结构，不让正文识别吞掉结构。判定下限唯一
#: 权威在 TS 核；本导出只保留兼容，不再被读取（收窄登记）。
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


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import web_extract_judgement as contract

    return contract.judge("web_extract_judgement", params)


def _clean_probe(value: Any) -> str:
    return str(value or "").strip()


def extract_web_article(
    html_text: str, *, max_input_chars: int = MAX_INPUT_CHARS
) -> WebArticle:
    """已取得的 HTML 字符串 -> 正文 markdown + 元数据（或标注回落）。"""
    facts: dict[str, Any] = {
        "phase": "extract",
        "is_str": isinstance(html_text, str),
    }
    probe_exc: BaseException | None = None
    sanitize_exc: BaseException | None = None
    fallback_exc: BaseException | None = None
    cleaned = ""
    full: Any = None
    text = ""
    cleaned_meta: dict[str, str] = {}

    def _fallback_probe() -> None:
        nonlocal full, fallback_exc
        try:
            full = extract_html_text(cleaned)
        except HtmlTextError as exc:
            fallback_exc = exc
            facts["fallback_error"] = True

    if facts["is_str"]:
        try:
            stripped = html_text.strip()
        except Exception as exc:  # noqa: BLE001 - 子类 hook 探针
            probe_exc = exc
            facts["strip_error"] = True
            stripped = ""
        facts["stripped_empty"] = not stripped
        if stripped and probe_exc is None:
            # 摄入前置清洗（nh3 单出口 html_sanitize）：清洗失败
            # fail-closed，不回落未清洗原文（判定归 TS）。
            try:
                from src.common.html_sanitize import (
                    HtmlSanitizeError,
                    clean_html_document,
                )
            except Exception as exc:  # noqa: BLE001 - 导入探针
                probe_exc = exc
                facts["sanitize_error_kind"] = "other"
            else:
                try:
                    cleaned = clean_html_document(html_text)
                except HtmlSanitizeError as exc:
                    sanitize_exc = exc
                    facts["sanitize_error_kind"] = "sanitize"
                except Exception as exc:  # noqa: BLE001 - 清洗探针
                    probe_exc = exc
                    facts["sanitize_error_kind"] = "other"
                else:
                    facts["sanitize_error_kind"] = "none"
                    facts["cleaned_len"] = len(cleaned)
                    if type(max_input_chars) in (int, float) and (
                        not isinstance(max_input_chars, float)
                        or math.isfinite(max_input_chars)
                    ):
                        facts["max_input_chars"] = max_input_chars
                        too_large = len(cleaned) > max_input_chars
                    else:
                        # 非数值上限比较 hook 留本地旧序探针，
                        # 只有布尔进 IPC（收窄登记）。
                        try:
                            too_large = bool(
                                len(cleaned) > max_input_chars)
                        except Exception as exc:  # noqa: BLE001
                            probe_exc = exc
                            facts["sanitize_error_kind"] = "other"
                            too_large = False
                        facts["too_large"] = too_large
                    if probe_exc is not None:
                        pass
                    elif too_large:
                        _fallback_probe()
                    else:
                        _extract_probe(
                            facts, cleaned, _fallback_probe,
                            locals_out := {},
                        )
                        probe_exc = locals_out.get("probe_exc")
                        text = locals_out.get("text", "")
                        cleaned_meta = locals_out.get("meta", {})
    verdict = _judge(facts)
    action = verdict.get("action")
    if action == "error_type":
        raise WebExtractError(
            f"HTML 输入类型不支持：{type(html_text).__name__}"
        )
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "empty":
        return WebArticle(
            text="", title=None, author=None, date=None,
            method=verdict["method"],
            fallback_reason=verdict["fallback_reason"],
        )
    if action == "error_sanitize":
        raise WebExtractError(str(sanitize_exc)) from sanitize_exc
    if action == "error_fallback":
        raise WebExtractError(str(fallback_exc)) from fallback_exc
    if action == "fallback":
        return WebArticle(
            text=full.text,
            title=full.title,
            author=None,
            date=None,
            method=verdict["method"],
            fallback_reason=verdict["fallback_reason"],
        )
    return WebArticle(
        text=text,
        title=cleaned_meta["title"] if verdict["title_present"]
        else None,
        author=cleaned_meta["author"] if verdict["author_present"]
        else None,
        date=cleaned_meta["date"] if verdict["date_present"]
        else None,
        method=verdict["method"],
    )


def _extract_probe(facts, cleaned, fallback_probe, out) -> None:
    """trafilatura 导入/提取/元数据探针（旧序，判定归 TS）。"""
    # 延迟导入（冷导入含 dateparser 链）：只在真提取网页时付费；
    # 缺失即诚实回落全文面并标注，不编造正文/元数据。
    try:
        import trafilatura
    except ImportError:
        facts["import_error_kind"] = "import"
        fallback_probe()
        return
    except Exception as exc:  # noqa: BLE001 - 导入探针
        facts["import_error_kind"] = "other"
        out["probe_exc"] = exc
        return
    facts["import_error_kind"] = "none"
    try:
        document = trafilatura.bare_extraction(
            cleaned, with_metadata=True
        )
        markdown = trafilatura.extract(
            cleaned, output_format="markdown"
        )
    except Exception:  # noqa: BLE001 - 提取探针，判定归 TS
        facts["extraction_error"] = True
        fallback_probe()
        return
    facts["extraction_error"] = False
    try:
        text = (markdown or "").strip()
    except Exception as exc:  # noqa: BLE001 - truthiness/strip 探针
        facts["text_error"] = True
        out["probe_exc"] = exc
        return
    out["text"] = text
    facts["text_len"] = len(text)
    facts["document_is_none"] = document is None
    if document is None or len(text) < MIN_ARTICLE_CHARS:
        # 探针排序镜像旧序：回落面只在回落路径探针；200 下限
        # 判定归 TS，本处只决定探不探回落面。
        fallback_probe()
        return
    meta: dict[str, str] = {}
    for field in ("title", "author", "date"):
        try:
            value = _clean_probe(getattr(document, field, None))
        except Exception as exc:  # noqa: BLE001 - clean 探针
            facts["clean_error"] = True
            out["probe_exc"] = exc
            return
        meta[field] = value
        facts[f"{field}_empty"] = not value
    out["meta"] = meta


def web_extract_status() -> Dict[str, Any]:
    """计数-only 状态档：正文提取引擎是否可用、回落面是什么。

    不摊文档名单/标题；前端知识面按此呈现「正文提取已启用 /
    回落全文」分档。
    """
    facts: dict[str, Any] = {"phase": "status"}
    probe_exc: BaseException | None = None
    version = ""
    try:
        import trafilatura
    except ImportError:
        facts["import_error_kind"] = "import"
    except Exception as exc:  # noqa: BLE001 - 导入探针
        facts["import_error_kind"] = "other"
        probe_exc = exc
    else:
        facts["import_error_kind"] = "none"
        try:
            version = str(getattr(trafilatura, "__version__", "") or "")
        except Exception as exc:  # noqa: BLE001 - 版本探针
            facts["version_error"] = True
            probe_exc = exc
        facts["version_empty"] = not version
    verdict = _judge(facts)
    if verdict.get("action") == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    values: dict[str, Any] = {
        "engine": verdict["engine"],
        "enabled": verdict["enabled"],
        "version": version if verdict["version_present"] else None,
        "fallback": verdict["fallback"],
    }
    return {key: values[key] for key in verdict["keys"]}
