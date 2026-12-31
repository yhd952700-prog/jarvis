"""舆情监控层一期（九能力审计 2026-12-21，组3裁定）。

底座唯一权威是 ``rss_monitor``（feedparser 解析、Space 隔离、SSRF
守卫、巡检调度）；本模块只加 watch 规则 + 情感标注 + 聚合突增，
不造第二抓取/第二调度，只用公开 feed，登录抓取禁用。

情感引擎诚实分档：当前为透明词典规则 ``rule-lexicon-v1``
（英/中常用词，逐条标注来源版本）；审计裁定 VADER（MIT，英文）
B/C、SnowNLP（MIT，中文）E→C 为升级触发——样本准确率过线后
替换本词典并删旧，不双写。结果只作监测参考，不冒充模型结论；
每条命中保留 title/link 证据回溯。

判定唯一权威是 TS core
sidecar/src/opinion-monitor-judgement.ts（IPC
opinion.monitor，dual-engine 307批A）：Space 门、账本损坏
分类、watch 规则归一（空关键词门、名称/关键词截断）、
list/delete/report 选取、词典情感评分与分档、关键词命中
聚合与情感计数、突增判定，旧序不变。本模块只按旧序探针
typed facts（strip 后长度、账本形状码、逐行匹配布尔、
关键词命中标志与词典命中计数、突增数值）并本地回填
Space/规则名/关键词/条目标题链接，原文不进 IPC，核心
不可用 fail-closed。词典表是 Python 探针表（原文搜索不进
IPC）；评分/分档/选取判定在 TS core。
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

ENGINE = "rule-lexicon-v1"
_POS_EN = {"good", "great", "excellent", "growth", "win", "success",
           "praise", "love", "best", "profit", "surge", "record"}
_NEG_EN = {"bad", "terrible", "fail", "failure", "loss", "crisis",
           "scandal", "fraud", "lawsuit", "decline", "crash", "risk"}
_POS_ZH = ("好评", "增长", "成功", "领先", "盈利", "突破", "推荐", "满意")
_NEG_ZH = ("差评", "亏损", "危机", "丑闻", "欺诈", "诉讼", "下滑", "投诉", "暴雷")
_lock = threading.Lock()
_NEG_EN_WORDS = {"not", "no", "never", "cannot", "can't", "isn't",
                 "aren't", "wasn't", "weren't", "don't", "doesn't",
                 "didn't", "won't", "without"}
# Chinese negation directly governing a lexicon word:
# 不满意/未盈利/没有增长/并非成功. A marker must end exactly
# where the lexicon word starts, so 不断增长 stays positive.
_NEG_ZH_PREFIXES = ("没有", "并非", "不是", "不再", "毫无",
                    "不", "没", "未", "无", "非")
_MAX_TEXT_CHARS = 50000
_MAX_ENTRIES = 5000
_MAX_KEYWORDS = 100


class OpinionError(ValueError):
    """舆情规则非法（fail-closed）。"""


def _judge(space: str, phase: str, params: dict) -> dict:
    from src.dual_engine import opinion_monitor_judgement as contract

    return contract.judge(
        "opinion_monitor",
        contract.envelope_space_id(space),
        {"phase": phase, **params})


def _require_space(space_id: Any) -> str:
    from src.common import monitor_value as _mv

    # Container space is garbage, never its repr as identity
    # (monitor-check): only real text reaches the TS space gate.
    space = _mv.opinion_identity_or_none(space_id) or ""
    verdict = _judge(space, "space_gate",
                     {"stripped_len": len(space)})
    if verdict.get("action") == "raise_space":
        raise OpinionError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise OpinionError("舆情账本路径须为真实路径（fail-closed）")
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "opinion-watch.json", env_var="JARVIS_OPINION_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    OpinionError 且原文件保留待人工恢复，绝不冒充空账本。
    损坏分类判定在 TS core，本函数只探针形状码。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    shape_code = 5
    unreadable: Optional[BaseException] = None
    raw: Any = None
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        shape_code = 0
    except (OSError, UnicodeDecodeError) as exc:
        shape_code = 1
        unreadable = exc
    if shape_code == 5:
        def _no_dup_keys(pairs):
            obj = {}
            for key, value in pairs:
                if key in obj:
                    # Duplicate keys last-wins silently swapped
                    # the whole rule ledger (opinion-check).
                    raise ValueError("duplicate ledger key")
                obj[key] = value
            return obj

        try:
            raw = json.loads(text, object_pairs_hook=_no_dup_keys)
        except ValueError:
            shape_code = 2
    if shape_code == 5 and not isinstance(raw, dict):
        shape_code = 3
    if shape_code == 5 and not isinstance(
            raw.setdefault("rules", []), list):
        shape_code = 4
    verdict = _judge("", "ledger", {"shape_code": shape_code})
    action = verdict.get("action")
    if action == "empty":
        return {"rules": []}
    if action == "raise_unreadable":
        raise OpinionError(
            f"舆情账本不可读（{type(unreadable).__name__}），已停止操作，"
            "原文件保留。") from unreadable
    if action == "raise_json":
        raise OpinionError(
            "舆情账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。")
    if action == "raise_root":
        raise OpinionError("舆情账本已损坏（根节点不是对象），原文件保留。")
    if action == "raise_rules":
        raise OpinionError("舆情账本已损坏（rules 形状非法），原文件保留。")
    # Only the judged ledger shape rides a rewrite; extra
    # top-level keys (a stored secret token rode every save)
    # are dropped, never preserved (opinion-check).
    return {"rules": raw["rules"]}


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="舆情账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import save_ledger_state

    save_ledger_state(_store_path, state, path)


def _judged_rules(rows: Any) -> List[tuple]:
    """(original_index, clean_rule) for stored rows with real
    shapes; bad rows are skipped on read, never crash, never
    ride, and stay untouched in the file (monitor-check)."""
    from src.common import monitor_value as _mv

    out = []
    if type(rows) is not list:
        return out
    seen = set()
    for index, row in enumerate(rows[:5000]):
        if type(row) is not dict:
            continue
        rule_id = _mv.opinion_identity_or_none(
            dict.get(row, "id"))
        space = _mv.opinion_identity_or_none(
            dict.get(row, "space_id"))
        name = _mv.clean_text_or_none(dict.get(row, "name"), 80)
        raw_words = dict.get(row, "keywords")
        if not rule_id or not space or type(raw_words) not in (
                list, tuple):
            continue
        # Duplicate stored ids listed three times and one
        # delete removed every copy (opinion-check): first
        # judged row wins, later copies stay untouched.
        if (space, rule_id) in seen:
            continue
        words = _mv.judged_keywords(list(raw_words)[:20])
        if not words:
            continue
        seen.add((space, rule_id))
        out.append((index, {"id": rule_id, "space_id": space,
                            "name": name or words[0],
                            "keywords": words}))
    return out


def add_rule(*, space_id: str, name: str, keywords: List[str],
             path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    if keywords is not None and type(keywords) not in (list, tuple):
        raise OpinionError("watch 规则关键词须为列表")
    if any(type(k) is not str for k in (keywords or [])):
        raise OpinionError("watch 规则关键词须为字符串")
    if name is not None and type(name) is not str:
        raise OpinionError("watch 规则名称须为字符串")
    from src.common import monitor_value as _mv

    if name is not None and name != "" and \
            _mv.clean_text_or_none(name) is None:
        raise OpinionError("watch 规则名称须为真实文本")
    words = _mv.judged_keywords(keywords or [])
    if keywords and not words:
        raise OpinionError("watch 规则至少一个关键词")
    name_text = ((name or "").strip() or words[0]) if words else ""
    verdict = _judge(space, "add_rule", {
        "word_count": len(words),
        "name_len": len(name_text),
    })
    if verdict.get("action") == "raise_no_keywords":
        raise OpinionError("watch 规则至少一个关键词")
    rule = {"id": uuid4().hex[:12], "space_id": space,
            "name": name_text[:verdict["name_len"]],
            "keywords": words[:verdict["keyword_count"]]}
    with _txn(path):
        state = _load(path)
        state["rules"].append(rule)
        _save(state, path)
    return dict(rule)


def list_rules(*, space_id: str,
               path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    judged = _judged_rules(_load(path)["rules"])
    verdict = _judge(space, "list_rules", {
        "matches": [r["space_id"] == space for _, r in judged],
    })
    return [dict(judged[index][1]) for index in verdict["include"]]


def delete_rule(rule_id: str, *, space_id: str,
                path: Optional[Path] = None) -> bool:
    space = _require_space(space_id)
    from src.common import monitor_value as _mv

    judged_id = _mv.opinion_identity_or_none(rule_id)
    if judged_id is None:
        return False
    with _txn(path):
        state = _load(path)
        rows = state["rules"]
        judged = _judged_rules(rows)
        verdict = _judge(space, "delete_rule", {
            "rows": [{"id_eq": r["id"] == judged_id,
                      "space_eq": r["space_id"] == space}
                     for _, r in judged],
        })
        if not verdict["found"]:
            return False
        kept = {judged[index][0] for index in verdict["keep"]}
        judged_idx = {index for index, _ in judged}
        # Preserve unjudged stored rows untouched; remove only
        # the matched judged row.
        state["rules"] = [
            row for index, row in enumerate(rows)
            if index not in judged_idx or index in kept]
        _save(state, path)
    return True


def _stem_candidates(token: str):
    """Inflected forms of a lexicon word: profits->profit,
    losses->loss, failed/failing->fail. Whole token only, so
    goodness/badge never stem into a hit."""
    yield token
    for suffix in ("ing", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) > len(suffix) + 2:
            yield token[:-len(suffix)]


def _lexicon_facts(raw: str) -> Dict[str, int]:
    """Probe lexicon hits for the TS judgement core.

    Sentiment judgement authority (sentiment-sweep
    2026-12-26): negation flips a hit in both languages
    (not good / 不满意 count negative, not bad / 没有亏损
    positive), inflected forms count, substrings never do.
    Distinct lexicon words count once per polarity (the
    registered token-set quirk).
    """
    from src.common.dictionary_value import lexicon_tokens
    from src.common.sentiment_value import (
        negation_parity, shadow_stripped_text)

    words = lexicon_tokens(raw)
    pos_en, neg_en = set(), set()
    for i, token in enumerate(words):
        stem = next((c for c in _stem_candidates(token)
                     if c in _POS_EN or c in _NEG_EN), None)
        if stem is None:
            continue
        negated = negation_parity(words, i, _NEG_EN_WORDS)
        if negated and i >= 2 and words[i - 2] in _NEG_EN_WORDS \
                and words[i - 1] == "only":
            negated = False  # "not only good but great"
        if (stem in _POS_EN) != negated:
            pos_en.add(stem)
        else:
            neg_en.add(stem)
    # An invisible/PUA glyph between a Chinese negation
    # marker and the word must not hide the negation
    # (sentiment-check-b); judgement scan only.
    raw = shadow_stripped_text(raw)
    pos_zh, neg_zh = set(), set()
    # Double negation governs positively (不得不/没有不满意),
    # degree negation is absence (不太/未必满意) -- both read
    # backwards before (opinion-check).
    _double_zh = ("不得不", "没有不", "不是不", "并非不",
                  "无不", "没不")
    _degree_zh = ("不太", "未必", "不怎么", "不是很",
                  "没那么", "不一定")
    for lexicon, plain, flipped in (
            (_POS_ZH, pos_zh, neg_zh), (_NEG_ZH, neg_zh, pos_zh)):
        for word in lexicon:
            start = 0
            while True:
                at = raw.find(word, start)
                if at < 0:
                    break
                prefix = raw[:at].rstrip()
                if any(prefix.endswith(m) for m in _double_zh):
                    plain.add(word)
                elif any(prefix.endswith(m)
                         for m in _degree_zh + _NEG_ZH_PREFIXES):
                    flipped.add(word)
                else:
                    plain.add(word)
                start = at + len(word)
    return {
        "pos_en": len(pos_en),
        "pos_zh": len(pos_zh),
        "neg_en": len(neg_en),
        "neg_zh": len(neg_zh),
    }


def sentiment(text: str) -> Dict[str, Any]:
    """透明词典情感：返回 score(-1..1)/label/engine，逐词可解释。"""
    if text is None:
        raw = ""
    elif type(text) is not str or len(text) > _MAX_TEXT_CHARS \
            or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise OpinionError("情感文本须为有界字符串（fail-closed）")
    else:
        raw = text
    verdict = _judge("", "sentiment", _lexicon_facts(raw))
    return {"score": float(verdict["score"]),
            "label": verdict["label"],
            "engine": ENGINE, "pos_hits": verdict["pos_hits"],
            "neg_hits": verdict["neg_hits"]}


def analyze_entries(entries: List[Dict[str, Any]], *,
                    keywords: List[str]) -> Dict[str, Any]:
    """对 rss 条目（title/summary/link/fetched_at）做命中+情感聚合。"""
    if type(entries) not in (list, tuple) \
            or len(entries) > _MAX_ENTRIES:
        raise OpinionError("舆情条目须为有界列表（fail-closed）")
    if type(keywords) not in (list, tuple) \
            or len(keywords) > _MAX_KEYWORDS \
            or any(type(k) is not str for k in keywords):
        raise OpinionError("舆情关键词须为有界字符串列表（fail-closed）")
    from src.common import monitor_value as _mv

    words = [_mv.keyword_match_text(w)
             for w in (_mv.keyword(k) for k in keywords) if w]
    probed = []
    facts = []
    for entry in entries:
        if type(entry) is not dict:
            raise OpinionError("舆情条目须为对象（fail-closed）")
        title = dict.get(entry, "title", "")
        summary = dict.get(entry, "summary", "")
        if title is None:
            title = ""
        if summary is None:
            summary = ""
        if type(title) is not str or type(summary) is not str \
                or len(title) + len(summary) > _MAX_TEXT_CHARS \
                or any(0xD800 <= ord(c) <= 0xDFFF
                       for c in title + summary):
            raise OpinionError("舆情条目标题/摘要须为有界字符串")
        text = f"{title} {summary}"
        lowered = _mv.keyword_match_text(text)
        probed.append(entry)
        facts.append({
            "matched": [w in lowered for w in words],
            **_lexicon_facts(text),
        })
    verdict = _judge("", "analyze", {
        "word_count": len(words),
        "entries": facts,
    })
    hits: List[Dict[str, Any]] = []
    for hit in verdict["hits"]:
        entry = probed[hit["entry_index"]]
        sent = hit["sentiment"]
        hits.append({
            "title": _mv.clean_text_or_none(
                dict.get(entry, "title"), _MAX_TEXT_CHARS),
            "link": _mv.evidence_link_or_none(
                dict.get(entry, "link")),
            "fetched_at": _mv.evidence_fetched_or_none(
                dict.get(entry, "fetched_at")),
            "matched": [words[index]
                        for index in hit["matched_indices"]],
            "sentiment": {"score": float(sent["score"]),
                          "label": sent["label"],
                          "engine": ENGINE,
                          "pos_hits": sent["pos_hits"],
                          "neg_hits": sent["neg_hits"]}})
    return {"engine": ENGINE, "keywords": words,
            "hit_count": verdict["hit_count"],
            "sentiment_counts": verdict["sentiment_counts"],
            "hits": hits}


def surge(current: int, previous: int, *, factor: float = 2.0,
          minimum: int = 5) -> Dict[str, Any]:
    """突增判定：当前窗命中 >= minimum 且 >= 上一窗 factor 倍。"""
    from src.common import monitor_value as _mv

    judged_current = _mv.surge_count_or_none(current)
    judged_previous = _mv.surge_count_or_none(previous)
    judged_factor = _mv.surge_factor_or_none(factor)
    judged_minimum = _mv.surge_count_or_none(minimum)
    if judged_current is None or judged_previous is None \
            or judged_factor is None or judged_minimum is None \
            or judged_minimum < 1:
        raise OpinionError("突增计数/倍数须为真实有界数值（fail-closed）")
    verdict = _judge("", "surge", {
        "current": judged_current,
        "previous": judged_previous,
        "factor": judged_factor,
        "minimum": judged_minimum,
    })
    return {"surge": bool(verdict["surge"]),
            "current": judged_current,
            "previous": judged_previous, "factor": judged_factor}


def report(*, space_id: str, rule_id: str, limit: int = 200,
           rss_path: Optional[Path] = None,
           path: Optional[Path] = None) -> Dict[str, Any]:
    """按规则对本 Space RSS 条目出舆情报告（跨 Space 规则不可见）。"""
    space = _require_space(space_id)
    rules = list_rules(space_id=space, path=path)
    from src.common import monitor_value as _mv

    judged_id = _mv.opinion_identity_or_none(rule_id)
    verdict = _judge(space, "report_rule", {
        "matches": [r.get("id") == judged_id for r in rules],
    })
    if verdict.get("action") == "raise_no_rule":
        raise OpinionError("规则不存在或不属于本 Space")
    rule = rules[verdict["rule_index"]]
    from src.ai import rss_monitor

    entries = rss_monitor.list_entries(
        space_id=space, limit=limit, path=rss_path)
    result = analyze_entries(entries, keywords=rule["keywords"])
    result.update({"rule_id": judged_id, "space_id": space,
                   "entries_scanned": len(entries)})
    return result
