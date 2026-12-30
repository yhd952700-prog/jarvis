"""Chinese word segmentation via jieba (MIT).

Single exit point: segmenting Chinese text into words (and
TF-IDF keyword extraction over that segmentation) delegates to
the mature ``jieba`` library (MIT, Copyright (c) 2013 Sun Junyi)
instead of hand-written dictionary/regex splitting. Retrieval
bigram tokenisation stays with ``search_tokens`` and known-set
keyword scanning stays with ``keyword_extract``; this exit is
only dictionary word segmentation. Verified by real install/run
2026-12-30 (0.42.1, isolated target: 南京市长江大桥 and
智能员工平台 really segmented, keywords really extracted).
Fail-closed: missing library, non-str/empty/oversized text, or
lone surrogates (upstream passes them through untouched) ->
None, never fabricated tokens.
"""
from __future__ import annotations

_MAX_TEXT = 20000
_MAX_TOKENS = 10000
_MAX_KEYWORDS = 100


def _checked(text: object) -> str | None:
    if type(text) is not str or not text.strip():
        return None
    if len(text) > _MAX_TEXT:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def _jieba():
    try:
        import jieba
    except Exception:
        return None
    jieba.setLogLevel(60)
    return jieba


def segment_zh(text: object) -> list[str] | None:
    """Segment Chinese text into words; None on garbage input."""
    checked = _checked(text)
    if checked is None:
        return None
    jieba = _jieba()
    if jieba is None:
        return None
    try:
        tokens = [t for t in jieba.cut(checked) if t.strip()]
    except Exception:
        return None
    if not tokens or len(tokens) > _MAX_TOKENS:
        return None
    return tokens


def zh_keywords(text: object, top_k: object = 10) -> list[str] | None:
    """TF-IDF keywords over jieba segmentation; None on garbage."""
    checked = _checked(text)
    if checked is None:
        return None
    if type(top_k) is not int or not 1 <= top_k <= _MAX_KEYWORDS:
        return None
    if _jieba() is None:
        return None
    try:
        import jieba.analyse

        keywords = jieba.analyse.extract_tags(checked, topK=top_k)
    except Exception:
        return None
    if not keywords or len(keywords) > top_k:
        return None
    return list(keywords)
