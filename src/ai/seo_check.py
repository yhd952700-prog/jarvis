"""SEO 文章结构检查一期（创作组候选审计 2026-12-21）。

纯本地确定性检查：标题/元描述长度、Markdown 标题层级、字数、
关键词密度与位置、可读性（英文 Flesch + 中文平均句长）。不联网、
不抓取、不冒充搜索引擎排名结论；分数只是结构完整度参考。

成熟开源裁定：textstat（MIT，维护中）为可读性升级候选 B——其传递
依赖 pyphen 为 GPLv2+/LGPLv2+/MPL-1.1 三选一，引入前须目录级许可
核查并登记 SBOM；一期先用透明公式实现同口径指标，样本对照过线后
替换并删旧，不双写。Yoast SEO（GPL）/advertools 等整包不嵌入。
报告按 Space 隔离落盘（仿 opinion_monitor/finance_ledger 定式）。
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

ENGINE = "seo-structure-v1"
_lock = threading.Lock()
_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")
_SENT = re.compile(r"[.!?。！？]+")


class SeoError(ValueError):
    """SEO 检查输入非法（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise SeoError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "seo-reports.json", env_var="JARVIS_SEO_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        raw = json.loads(_store_path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"reports": []}
    if not isinstance(raw, dict):
        return {"reports": []}
    raw.setdefault("reports", [])
    return raw


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def _syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and groups > 1:
        groups -= 1
    return max(groups, 1)


def analyze(*, space_id: str, title: str, body: str,
            keywords: Optional[List[str]] = None,
            meta_description: str = "",
            path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    text = str(body or "")
    if not text.strip():
        raise SeoError("正文不能为空")
    title = str(title or "").strip()
    meta = str(meta_description or "").strip()
    issues: List[Dict[str, str]] = []

    def flag(code: str, detail: str) -> None:
        issues.append({"code": code, "detail": detail})

    if len(title) < 10:
        flag("title_too_short", "标题少于 10 字符")
    elif len(title) > 60:
        flag("title_too_long", "标题超过 60 字符，搜索结果可能截断")
    if not meta:
        flag("meta_missing", "缺元描述")
    elif len(meta) > 160:
        flag("meta_too_long", "元描述超过 160 字符")
    elif len(meta) < 50:
        flag("meta_too_short", "元描述少于 50 字符")

    headings = {"h1": 0, "h2": 0, "h3": 0}
    for line in text.splitlines():
        m = re.match(r"^(#{1,3})\s+\S", line.strip())
        if m:
            headings[f"h{len(m.group(1))}"] += 1
    if headings["h1"] == 0:
        flag("no_h1", "正文缺一级标题")
    elif headings["h1"] > 1:
        flag("multiple_h1", "一级标题多于一个")
    if headings["h2"] == 0:
        flag("no_h2", "正文缺二级标题，结构层次弱")

    en_words = _WORD.findall(text)
    cjk_chars = len(_CJK.findall(text))
    word_count = len(en_words) + cjk_chars
    if word_count < 300:
        flag("body_too_short", "正文少于 300 词/字，内容深度可能不足")

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text)
                  if p.strip() and not p.strip().startswith("#")]
    first_para = paragraphs[0].lower() if paragraphs else ""
    kw_reports = []
    for kw in (keywords or [])[:10]:
        phrase = str(kw or "").strip()
        if not phrase:
            continue
        count = text.lower().count(phrase.lower())
        density = round(count * max(len(_WORD.findall(phrase)), 1)
                        / word_count * 100, 2) if word_count else 0.0
        entry = {"keyword": phrase, "count": count,
                 "density_pct": density,
                 "in_title": phrase.lower() in title.lower(),
                 "in_first_paragraph": phrase.lower() in first_para}
        kw_reports.append(entry)
        if count == 0:
            flag("keyword_missing", f"关键词「{phrase}」正文未出现")
        elif density > 3.0:
            flag("keyword_stuffing", f"关键词「{phrase}」密度 {density}% 偏高")
        if not entry["in_title"]:
            flag("keyword_not_in_title", f"关键词「{phrase}」不在标题")

    sentences = [s for s in _SENT.split(text) if s.strip()]
    flesch = None
    if len(en_words) >= 20 and sentences:
        syll = sum(_syllables(w) for w in en_words)
        flesch = round(206.835 - 1.015 * (len(en_words) / len(sentences))
                       - 84.6 * (syll / len(en_words)), 1)
        if flesch < 30:
            flag("readability_hard", f"Flesch {flesch}，句子偏难读")
    avg_sentence = round(word_count / len(sentences), 1) if sentences else 0.0
    if avg_sentence > 40:
        flag("sentences_too_long", f"平均句长 {avg_sentence} 词/字偏长")

    score = max(0, 100 - 12 * len(issues))
    report = {
        "id": uuid4().hex[:12], "space_id": space, "engine": ENGINE,
        "title": title, "title_length": len(title),
        "meta_length": len(meta), "word_count": word_count,
        "en_words": len(en_words), "cjk_chars": cjk_chars,
        "headings": headings, "paragraphs": len(paragraphs),
        "keywords": kw_reports,
        "readability": {"flesch": flesch,
                        "avg_sentence_length": avg_sentence,
                        "sentences": len(sentences)},
        "issues": issues, "score": score,
    }
    with _lock:
        state = _load(path)
        state["reports"].append(
            {k: report[k] for k in ("id", "space_id", "engine", "title",
                                    "word_count", "score", "issues")})
        _save(state, path)
    return report


def list_reports(*, space_id: str,
                 path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    return [dict(r) for r in _load(path)["reports"]
            if r.get("space_id") == space]
