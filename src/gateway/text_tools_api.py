"""Text-tools backend API for the workbench frontend (closure next17).

Patrol libraries were library-layer only: true-installed single exits in
``src.common`` with no daily entry Hughes could reach. This router is the
backend surface the frontend entry will call, batch 1: language detection
(py3langid, BSD-3-Clause), emoji listing/conversion (emoji, BSD-3-Clause),
Japanese kana conversion (jaconv, MIT) and cron description
(cron-descriptor, MIT) -- all reused through their existing single exits,
zero new dependencies, no hand-rolled tables. Batch 2 (closure next19) adds grapheme splitting (uniseg, MIT), code
highlight tokenising (pygments, BSD-2-Clause) and CSS parsing
(tinycss2, BSD-3-Clause) through their existing single exits. Remaining
patrol libraries still have no daily entry: owed, stated in
docs/CLOSURE-NEXT19-20261229.md, not hidden by this batch.

API-connected is NOT frontend-clickable and NOT repayment: the workbench
entry (beauty line, workbench-ui singleton) and the real backend cutover
are still owed, so ``frontend_connected`` stays honestly False/0.
Invalid input fails closed with 400 (the single exits return None);
unknown tools return 404, never fake results.

Auth: mounted in gateway main with ``Depends(_require_human)`` at the
include_router layer, same gate as real-jobs.
"""
from __future__ import annotations

from typing import Any, Callable, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/text-tools", tags=["text-tools"])

# (id, title, library, licence)
_CATALOG = [
    ("language-detect", "文字语言识别", "py3langid", "BSD-3-Clause"),
    ("emoji-list", "Emoji 清单与转换", "emoji", "BSD-3-Clause"),
    ("kana-convert", "日文假名转换", "jaconv", "MIT"),
    ("cron-describe", "定时表达式说人话", "cron-descriptor", "MIT"),
    ("grapheme-split", "用户感知字符切分", "uniseg", "MIT"),
    ("code-highlight", "代码高亮分词", "pygments", "BSD-2-Clause"),
    ("css-parse", "CSS 样式表解析", "tinycss2", "BSD-3-Clause"),
]


class TextToolRunRequest(BaseModel):
    text: str = Field(..., max_length=100000)
    options: Dict[str, Any] = Field(default_factory=dict)


def _bad(message: str) -> HTTPException:
    return HTTPException(status_code=400, detail=message)


def _run_language_detect(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.language_detect import detect_languages

    ranked = detect_languages(text, options.get("limit", 3))
    if ranked is None:
        raise _bad("cannot detect language from this text")
    return {"ranked": [
        {"lang": lang, "probability": probability}
        for lang, probability in ranked]}


def _run_emoji_list(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common import emoji_text

    mode = options.get("mode", "list")
    if mode == "list":
        found = emoji_text.list_emojis(text)
        if found is None:
            raise _bad("cannot list emojis in this text")
        return {"items": [
            {"start": start, "end": end, "emoji": emoji, "name": name}
            for start, end, emoji, name in found]}
    converters: Dict[str, Callable[[object], Any]] = {
        "demojize": emoji_text.demojize_text,
        "emojize": emoji_text.emojize_text,
        "strip": emoji_text.strip_emojis,
    }
    convert = converters.get(mode) if isinstance(mode, str) else None
    if convert is None:
        raise _bad("unknown emoji mode")
    result = convert(text)
    if result is None:
        raise _bad("cannot convert emojis in this text")
    return {"text": result}


def _run_kana_convert(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common import kana_text

    converters: Dict[str, Callable[[object], Any]] = {
        "hira2kata": kana_text.hiragana_to_katakana,
        "kata2hira": kana_text.katakana_to_hiragana,
        "romaji": kana_text.kana_to_romaji,
        "halfwidth": kana_text.to_halfwidth,
        "fullwidth": kana_text.to_fullwidth,
    }
    mode = options.get("mode", "romaji")
    convert = converters.get(mode) if isinstance(mode, str) else None
    if convert is None:
        raise _bad("unknown kana mode")
    result = convert(text)
    if result is None:
        raise _bad("cannot convert this text")
    return {"text": result}


def _run_cron_describe(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.cron_describe import describe_cron

    description = describe_cron(text, options.get("locale", "zh_CN"))
    if description is None:
        raise _bad("invalid cron expression or locale")
    return {"description": description}


def _run_grapheme_split(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.grapheme_text import grapheme_count, grapheme_split

    clusters = grapheme_split(text)
    count = grapheme_count(text)
    if clusters is None or count is None:
        raise _bad("cannot split this text into graphemes")
    return {"clusters": clusters, "count": count}


def _run_code_highlight(text: str, options: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.code_highlight import tokenize_code

    tokens = tokenize_code(text, options.get("language", "python"))
    if tokens is None:
        raise _bad("unknown language or cannot tokenise this code")
    return {"tokens": [
        {"type": kind, "text": chunk} for kind, chunk in tokens]}


def _run_css_parse(text: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.common.css_parse import parse_stylesheet

    rules = parse_stylesheet(text)
    if rules is None:
        raise _bad("cannot parse this stylesheet")
    return {"rules": rules}


_RUNNERS: Dict[str, Callable[[str, Dict[str, Any]], Dict[str, Any]]] = {
    "language-detect": _run_language_detect,
    "emoji-list": _run_emoji_list,
    "kana-convert": _run_kana_convert,
    "cron-describe": _run_cron_describe,
    "grapheme-split": _run_grapheme_split,
    "code-highlight": _run_code_highlight,
    "css-parse": _run_css_parse,
}


@router.get("/catalog")
def get_catalog() -> Dict[str, Any]:
    tools = []
    for tool_id, title, library, licence in _CATALOG:
        tools.append({
            "id": tool_id,
            "title": title,
            "library": library,
            "licence": licence,
            "api_connected": tool_id in _RUNNERS,
            "frontend_connected": False,
            "frontend_entry": {
                "method": "POST",
                "endpoint": "/v1/text-tools/run/" + tool_id,
                "fields": ["text", "options"],
            },
        })
    connected = sum(1 for tool in tools if tool["api_connected"])
    return {
        "total": len(tools),
        "api_connected": connected,
        "api_pending": len(tools) - connected,
        "frontend_connected": 0,
        "tools": tools,
    }


@router.post("/run/{tool_id}")
def run_tool(tool_id: str, request: TextToolRunRequest) -> Dict[str, Any]:
    runner = _RUNNERS.get(tool_id)
    if runner is None:
        raise HTTPException(status_code=404, detail="unknown text tool")
    return {"tool": tool_id, "result": runner(request.text, request.options)}
