"""general-translate entrypoint: translate.

Universal translation skill: the translation itself is done by a model
call; this script only prepares and quality-checks.

Chain: language detection -> sentence segmentation -> glossary hits ->
(with a draft) QA checks; without a draft only the preparation
result is returned with needs_model set.

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

Honesty boundary: this script NEVER translates. Neural translation
requires a model call (DeepSeek Key on the real machine); the script
only prepares segments/glossary hits and checks a model-produced
draft for numbers, dates, glossary terms, placeholders, length
ratio and untranslated fragments.

Pure stdlib. No network, no file reads, no file writes.
"""

from __future__ import annotations

import json
import os
import re
import sys

SKILL = "general-translate"
VERSION = "1.0.0"

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_ASCII_LETTER_RE = re.compile(r"[A-Za-z]")
_SEG_RE = re.compile(r"[^。！？.!?]+(?:[。！？.!?]+|$)")
_NUMBER_RE = re.compile(
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d+(?:\.\d+)?%?|\d{1,2}:\d{2}"
)
_PLACEHOLDER_RE = re.compile(r"\{[^}]*\}")
_EN_WORD_RE = re.compile(r"[A-Za-z]{2,}")

# Length ratio (draft / source) considered reasonable. A heuristic
# bound defined by this package, not a linguistic fact.
_RATIO_LOW = 0.4
_RATIO_HIGH = 3.5


def detect_lang(text: str) -> str:
    """Heuristic detection: CJK share > 0.3 -> zh; mostly ASCII
    letters -> en; otherwise unknown. Empty text -> unknown."""
    chars = [ch for ch in text if not ch.isspace()]
    if not chars:
        return "unknown"
    cjk = sum(1 for ch in chars if _CJK_RE.match(ch))
    if cjk / len(chars) > 0.3:
        return "zh"
    alpha = [ch for ch in chars if ch.isalpha()]
    if alpha:
        ascii_letters = sum(1 for ch in alpha if _ASCII_LETTER_RE.match(ch))
        if ascii_letters / len(alpha) > 0.8:
            return "en"
    return "unknown"


def split_segments(text: str) -> list[str]:
    """Split on sentence-final punctuation, keeping the punctuation
    on the segment it ends. Text without punctuation is one segment."""
    return [m.group(0).strip() for m in _SEG_RE.finditer(text)
            if m.group(0).strip()]


def glossary_hits(text: str, glossary: list) -> list[dict]:
    """Glossary entries whose term occurs in the source text."""
    hits = []
    for entry in glossary:
        if not isinstance(entry, dict):
            continue
        term = str(entry.get("term") or "")
        translation = str(entry.get("translation") or "")
        if not term or not translation:
            continue
        count = text.count(term)
        if count:
            hits.append({"term": term, "translation": translation,
                         "count": count})
    return hits


def untranslated_fragments(source_lang: str, draft: str,
                           source_text: str) -> list[str]:
    """Draft segments that still carry source-language characters.

    zh source: a draft segment containing CJK characters.
    en source: a draft segment containing a whole English word from
    the source. unknown source: a draft segment identical to a
    source segment.
    """
    found = []
    source_segments = split_segments(source_text)
    if source_lang == "en":
        words = set(_EN_WORD_RE.findall(source_text))
    for seg in split_segments(draft):
        if source_lang == "zh":
            if _CJK_RE.search(seg):
                found.append(seg)
        elif source_lang == "en":
            if any(re.search(r"\b" + re.escape(w) + r"\b", seg,
                             re.IGNORECASE) for w in words):
                found.append(seg)
        elif seg in source_segments:
            found.append(seg)
    return found


def qa_draft(source_text: str, draft: str, lang: str,
             hits: list[dict]) -> dict:
    """QA checks on a model-produced draft. Never translates."""
    checks = []

    numbers = _NUMBER_RE.findall(source_text)
    missing_numbers = [n for n in numbers if n not in draft]
    checks.append({
        "name": "numbers_dates",
        "passed": not missing_numbers,
        "detail": ("数字/日期全部原样保留。"
                   if not missing_numbers
                   else f"以下数字/日期在译文中丢失：{', '.join(missing_numbers)}。"),
        "missing": missing_numbers,
    })

    bad_terms = []
    for hit in hits:
        term = hit["term"]
        translation = hit["translation"]
        if translation not in draft:
            bad_terms.append(term)
        elif term != translation and term in draft:
            bad_terms.append(term)
    checks.append({
        "name": "glossary",
        "passed": not bad_terms,
        "detail": ("术语均按术语表翻译。"
                   if not bad_terms
                   else f"以下术语未按术语表翻译：{', '.join(bad_terms)}。"),
        "violations": bad_terms,
    })

    placeholders = _PLACEHOLDER_RE.findall(source_text)
    missing_ph = [p for p in placeholders if p not in draft]
    checks.append({
        "name": "placeholders",
        "passed": not missing_ph,
        "detail": ("占位符全部完整保留。"
                   if not missing_ph
                   else f"以下占位符缺失或损坏：{', '.join(missing_ph)}。"),
        "missing": missing_ph,
    })

    ratio = (len(draft) / len(source_text)) if source_text else 0.0
    in_range = _RATIO_LOW <= ratio <= _RATIO_HIGH
    checks.append({
        "name": "length_ratio",
        "passed": in_range,
        "detail": (f"译文/原文长度比 {ratio:.2f}"
                   f"（合理范围 {_RATIO_LOW}–{_RATIO_HIGH}）。"),
        "ratio": round(ratio, 2),
    })

    untranslated = untranslated_fragments(lang, draft, source_text)
    passed = all(c["passed"] for c in checks) and not untranslated
    return {
        "passed": passed,
        "checks": checks,
        "untranslated_fragments": untranslated,
        "summary": ("QA 通过：数字/日期、术语、占位符、长度比均正常，无未译片段。"
                    if passed
                    else "QA 未通过：见 checks 与 untranslated_fragments。"),
    }


def _fail(message: str) -> int:
    print(json.dumps({"status": "failed", "error": message},
                     ensure_ascii=False))
    return 1


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        return _fail(f"参数不是合法 JSON：{exc}")
    if not isinstance(params, dict):
        return _fail("参数须为 JSON 对象。")
    source_text = params.get("source_text")
    if source_text is None:
        return _fail("source_text 缺失。")
    if not isinstance(source_text, str):
        return _fail("source_text 须为字符串。")
    target_lang = params.get("target_lang")
    if not isinstance(target_lang, str) or not target_lang.strip():
        return _fail("target_lang 缺失或为空。")
    source_lang = params.get("source_lang")
    if source_lang is not None and (
            not isinstance(source_lang, str) or not source_lang.strip()):
        return _fail("source_lang 须为非空字符串。")
    glossary = params.get("glossary")
    if glossary is None:
        glossary = []
    if not isinstance(glossary, list):
        return _fail("glossary 须为列表。")
    draft = params.get("draft")
    if draft is not None and not isinstance(draft, str):
        return _fail("draft 须为字符串。")

    detected = (source_lang.strip() if source_lang
                else detect_lang(source_text))
    segments = split_segments(source_text)
    hits = glossary_hits(source_text, glossary)
    result = {
        "skill": SKILL,
        "version": VERSION,
        "source_lang": detected,
        "detected_lang": detected,
        "target_lang": target_lang.strip(),
        "segments": segments,
        "glossary_hits": hits,
        "needs_model": draft is None,
    }
    if draft is None:
        result["note"] = ("本脚本不自行翻译：神经翻译需模型调用"
                          "（真机用 DeepSeek Key），请把 segments 与 "
                          "glossary_hits 交给模型翻译后再用 draft 回填"
                          "本技能做 QA。")
    else:
        result["qa"] = qa_draft(source_text, draft, detected, hits)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
