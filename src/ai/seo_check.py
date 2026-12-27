"""SEO 文章结构检查一期（创作组候选审计 2026-12-21）。

纯本地确定性检查：标题/元描述长度、Markdown 标题层级、字数、
关键词密度与位置、可读性（英文 Flesch + 中文平均句长）。不联网、
不抓取、不冒充搜索引擎排名结论；分数只是结构完整度参考。

判定唯一权威（双引擎 141A）：Space/正文存在、长度带、标题层级、
词数带、关键词密度与位置、可读性、issue 序与评分全部在 TS 核
sidecar/src/seo-structure-judgement.ts（IPC seo.structure，
global_legacy 信封）；本模块只留薄适配——提取 typed 计数事实
（存在标志/长度/标题词段句计数/关键词出现计数与位置布尔/
音节组直方图），标题/正文/元描述/关键词原文不进 IPC，issue
detail 与落盘报告本地回填。Python 旧判定已删除，核心不可用
fail-closed：不产报告、不落盘、无 Python 回落判定。

成熟开源裁定：textstat（MIT，维护中）为可读性升级候选 B——其传递
依赖 pyphen 为 GPLv2+/LGPLv2+/MPL-1.1 三选一，引入前须目录级许可
核查并登记 SBOM；样本对照过线后替换并删旧，不双写。
Yoast SEO（GPL）/advertools 等整包不嵌入。
报告按 Space 隔离落盘（仿 opinion_monitor/finance_ledger 定式）。
"""
from __future__ import annotations

import json
import re
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

ENGINE = "seo-structure-v1"
_lock = threading.Lock()
_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")
_SENT = re.compile(r"[.!?。！？]+")


class SeoError(ValueError):
    """SEO 检查输入非法（fail-closed）。"""


def _store_path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "seo-reports.json", env_var="JARVIS_SEO_STORE"))


def _load(path: Path | None = None) -> dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    SeoError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"reports": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise SeoError(
            f"SEO 账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise SeoError(
            "SEO 账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise SeoError("SEO 账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("reports", []), list):
        raise SeoError("SEO 账本已损坏（reports 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="SEO 账本")


def _save(state: dict[str, Any], path: Path | None = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


class _SeoProbes:
    """Capture conversion/probe errors for TS-order replay."""

    def __init__(self) -> None:
        self.errors: list[Exception] = []

    def run(self, fn: Callable[[], Any],
            fallback: Any) -> tuple[Any, int | None]:
        try:
            return fn(), None
        except Exception as exc:  # replayed in old order by TS verdict
            self.errors.append(exc)
            return fallback, len(self.errors) - 1

    def raise_replay(self, verdict: dict[str, Any]) -> None:
        if verdict.get("outcome") == "replay":
            raise self.errors[int(verdict["ref"])]


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import seo_structure as contract

    return contract.judge(method, contract.GLOBAL_SPACE, params)


def _space_fact(space_id: Any,
                probes: _SeoProbes) -> tuple[str, dict[str, Any]]:
    space, ref = probes.run(
        lambda: str(space_id or "").strip(), "")
    fact: dict[str, Any] = {"space_present": bool(space)}
    if ref is not None:
        fact["space_ref"] = ref
    return space, fact


def _require_space(space_id: Any) -> str:
    probes = _SeoProbes()
    space, fact = _space_fact(space_id, probes)
    verdict = _judge("validate_space", fact)
    probes.raise_replay(verdict)
    if verdict.get("outcome") != "ok":
        raise SeoError("必须带 space_id（Space 隔离，fail-closed）")
    return space


_STATIC_DETAILS = {
    "title_too_short": "标题少于 10 字符",
    "title_too_long": "标题超过 60 字符，搜索结果可能截断",
    "meta_missing": "缺元描述",
    "meta_too_long": "元描述超过 160 字符",
    "meta_too_short": "元描述少于 50 字符",
    "no_h1": "正文缺一级标题",
    "multiple_h1": "一级标题多于一个",
    "no_h2": "正文缺二级标题，结构层次弱",
    "body_too_short": "正文少于 300 词/字，内容深度可能不足",
}


def analyze(*, space_id: str, title: str, body: str,
            keywords: list[str] | None = None,
            meta_description: str = "",
            path: Path | None = None) -> dict[str, Any]:
    probes = _SeoProbes()
    space, space_fact = _space_fact(space_id, probes)

    def _body() -> tuple[str, bool]:
        text = str(body or "")
        return text, bool(text.strip())

    (text, body_present), body_ref = probes.run(_body, ("", False))
    title_text, title_ref = probes.run(
        lambda: str(title or "").strip(), "")
    meta_text, meta_ref = probes.run(
        lambda: str(meta_description or "").strip(), "")

    def _extract() -> dict[str, Any]:
        headings = {"h1": 0, "h2": 0, "h3": 0}
        for line in text.splitlines():
            m = re.match(r"^(#{1,3})\s+\S", line.strip())
            if m:
                headings[f"h{len(m.group(1))}"] += 1
        en_words = _WORD.findall(text)
        hist: dict[tuple[int, bool], int] = {}
        for word in en_words:
            cleaned = re.sub(r"[^a-z]", "", word.lower())
            groups = len(re.findall(r"[aeiouy]+", cleaned))
            key = (groups, cleaned.endswith("e"))
            hist[key] = hist.get(key, 0) + 1
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text)
                      if p.strip() and not p.strip().startswith("#")]
        return {
            "headings": headings,
            "en_words": len(en_words),
            "cjk_chars": len(_CJK.findall(text)),
            "paragraphs": len(paragraphs),
            "first_para": paragraphs[0].lower() if paragraphs else "",
            "text_lower": text.lower(),
            "title_lower": title_text.lower(),
            "sentences": len([s for s in _SENT.split(text)
                              if s.strip()]),
            "syllable_hist": [[g, e, n]
                              for (g, e), n in hist.items()],
        }

    extracted, extract_ref = probes.run(_extract, {
        "headings": {"h1": 0, "h2": 0, "h3": 0}, "en_words": 0,
        "cjk_chars": 0, "paragraphs": 0, "first_para": "",
        "text_lower": "", "title_lower": "", "sentences": 0,
        "syllable_hist": [],
    })

    items, keywords_ref = probes.run(
        lambda: (keywords or [])[:10], [])
    phrases: list[str] = []
    keyword_facts: list[dict[str, Any]] = []

    def _keyword(kw: Any) -> tuple[str, dict[str, Any]]:
        phrase = str(kw or "").strip()
        if not phrase:
            return phrase, {"present": False}
        lowered = phrase.lower()
        return phrase, {
            "present": True,
            "count": extracted["text_lower"].count(lowered),
            "phrase_words": len(_WORD.findall(phrase)),
            "in_title": lowered in extracted["title_lower"],
            "in_first_paragraph": lowered in extracted["first_para"],
        }

    def _iterate() -> None:
        for kw in items:
            (phrase, fact), ref = probes.run(
                lambda kw=kw: _keyword(kw),
                ("", {"present": False}))
            if ref is not None:
                fact = {"present": False, "ref": ref}
            phrases.append(phrase)
            keyword_facts.append(fact)

    _, iterate_ref = probes.run(_iterate, None)
    if keywords_ref is None:
        keywords_ref = iterate_ref

    params: dict[str, Any] = {
        **space_fact,
        "body_present": body_present,
        "title_length": len(title_text),
        "meta_length": len(meta_text),
        "headings": extracted["headings"],
        "en_words": extracted["en_words"],
        "cjk_chars": extracted["cjk_chars"],
        "paragraphs": extracted["paragraphs"],
        "sentences": extracted["sentences"],
        "syllable_hist": extracted["syllable_hist"],
        "keywords": keyword_facts,
    }
    for key, ref in (("body_ref", body_ref),
                     ("title_ref", title_ref),
                     ("meta_ref", meta_ref),
                     ("extract_ref", extract_ref),
                     ("keywords_ref", keywords_ref)):
        if ref is not None:
            params[key] = ref

    verdict = _judge("analyze", params)
    probes.raise_replay(verdict)
    if verdict.get("outcome") != "ok":
        if verdict.get("code") == "space_missing":
            raise SeoError(
                "必须带 space_id（Space 隔离，fail-closed）")
        raise SeoError("正文不能为空")

    kw_reports = []
    density_by_index: dict[int, float] = {}
    for row in verdict["keywords"]:
        density = float(row["density_pct"])
        density_by_index[int(row["index"])] = density
        kw_reports.append({
            "keyword": phrases[int(row["index"])],
            "count": row["count"],
            "density_pct": density,
            "in_title": row["in_title"],
            "in_first_paragraph": row["in_first_paragraph"],
        })
    readability = verdict["readability"]
    flesch = (None if readability["flesch"] is None
              else float(readability["flesch"]))
    avg_sentence = float(readability["avg_sentence_length"])
    issues: list[dict[str, str]] = []
    for issue in verdict["issues"]:
        code = issue["code"]
        if code in _STATIC_DETAILS:
            detail = _STATIC_DETAILS[code]
        elif code == "keyword_missing":
            detail = f"关键词「{phrases[issue['kw_index']]}」正文未出现"
        elif code == "keyword_stuffing":
            detail = (f"关键词「{phrases[issue['kw_index']]}」密度 "
                      f"{density_by_index[issue['kw_index']]}% 偏高")
        elif code == "keyword_not_in_title":
            detail = f"关键词「{phrases[issue['kw_index']]}」不在标题"
        elif code == "readability_hard":
            detail = f"Flesch {flesch}，句子偏难读"
        else:  # sentences_too_long
            detail = f"平均句长 {avg_sentence} 词/字偏长"
        issues.append({"code": code, "detail": detail})

    report = {
        "id": uuid4().hex[:12], "space_id": space, "engine": ENGINE,
        "title": title_text, "title_length": verdict["title_length"],
        "meta_length": verdict["meta_length"],
        "word_count": verdict["word_count"],
        "en_words": verdict["en_words"],
        "cjk_chars": verdict["cjk_chars"],
        "headings": verdict["headings"],
        "paragraphs": verdict["paragraphs"],
        "keywords": kw_reports,
        "readability": {"flesch": flesch,
                        "avg_sentence_length": avg_sentence,
                        "sentences": readability["sentences"]},
        "issues": issues, "score": verdict["score"],
    }
    with _txn(path):
        state = _load(path)
        state["reports"].append(
            {k: report[k] for k in ("id", "space_id", "engine", "title",
                                    "word_count", "score", "issues")})
        _save(state, path)
    return report


def list_reports(*, space_id: str,
                 path: Path | None = None) -> list[dict[str, Any]]:
    space = _require_space(space_id)
    from src.common.report_value import clean_seo_report_row

    rows = []
    for row in _load(path)["reports"]:
        cleaned = clean_seo_report_row(row, space)
        if cleaned is not None:
            rows.append(cleaned)
    return rows
