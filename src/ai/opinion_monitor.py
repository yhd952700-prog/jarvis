"""舆情监控层一期（九能力审计 2026-12-21，组3裁定）。

底座唯一权威是 ``rss_monitor``（feedparser 解析、Space 隔离、SSRF
守卫、巡检调度）；本模块只加 watch 规则 + 情感标注 + 聚合突增，
不造第二抓取/第二调度，只用公开 feed，登录抓取禁用。

情感引擎诚实分档：当前为透明词典规则 ``rule-lexicon-v1``
（英/中常用词，逐条标注来源版本）；审计裁定 VADER（MIT，英文）
B/C、SnowNLP（MIT，中文）E→C 为升级触发——样本准确率过线后
替换本词典并删旧，不双写。结果只作监测参考，不冒充模型结论；
每条命中保留 title/link 证据回溯。
"""
from __future__ import annotations

import json
import re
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


class OpinionError(ValueError):
    """舆情规则非法（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise OpinionError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _store_path(path: Optional[Path] = None) -> Path:
    if path is not None:
        return Path(path)
    from src.common.data_paths import workspace_store_path

    return Path(workspace_store_path(
        "opinion-watch.json", env_var="JARVIS_OPINION_STORE"))


def _load(path: Optional[Path] = None) -> Dict[str, Any]:
    """读账本：不存在=空账本；损坏/形状非法 fail-closed。

    旧实现吞一切异常回空账本，下一次写入即整份覆盖损坏文件、
    历史静默全丢（2026-12-25 账本锁残留核查）。现在抛
    OpinionError 且原文件保留待人工恢复，绝不冒充空账本。
    """
    from src.common.atomic_write import read_text_with_retry

    target = _store_path(path)
    try:
        text = read_text_with_retry(target)
    except FileNotFoundError:
        return {"rules": []}
    except (OSError, UnicodeDecodeError) as exc:
        raise OpinionError(
            f"舆情账本不可读（{type(exc).__name__}），已停止操作，"
            "原文件保留。") from exc
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise OpinionError(
            "舆情账本已损坏（JSON 无法解析），已停止操作，"
            "原文件保留待恢复。") from exc
    if not isinstance(raw, dict):
        raise OpinionError("舆情账本已损坏（根节点不是对象），原文件保留。")
    if not isinstance(raw.setdefault("rules", []), list):
        raise OpinionError("舆情账本已损坏（rules 形状非法），原文件保留。")
    return raw


def _txn(path=None):
    """账本写事务：进程内锁 + 跨进程文件锁，_load/_save 须在内。"""
    from src.common.atomic_write import json_ledger_write_txn

    return json_ledger_write_txn(
        _store_path(path), lock=_lock, description="舆情账本")


def _save(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(_store_path(path), state)


def add_rule(*, space_id: str, name: str, keywords: List[str],
             path: Optional[Path] = None) -> Dict[str, Any]:
    space = _require_space(space_id)
    words = [str(k).strip() for k in (keywords or []) if str(k).strip()]
    if not words:
        raise OpinionError("watch 规则至少一个关键词")
    rule = {"id": uuid4().hex[:12], "space_id": space,
            "name": str(name or words[0])[:80], "keywords": words[:20]}
    with _txn(path):
        state = _load(path)
        state["rules"].append(rule)
        _save(state, path)
    return dict(rule)


def list_rules(*, space_id: str,
               path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = _require_space(space_id)
    return [dict(r) for r in _load(path)["rules"]
            if r.get("space_id") == space]


def delete_rule(rule_id: str, *, space_id: str,
                path: Optional[Path] = None) -> bool:
    space = _require_space(space_id)
    with _txn(path):
        state = _load(path)
        before = len(state["rules"])
        state["rules"] = [r for r in state["rules"]
                          if not (r.get("id") == rule_id
                                  and r.get("space_id") == space)]
        if len(state["rules"]) == before:
            return False
        _save(state, path)
    return True


def sentiment(text: str) -> Dict[str, Any]:
    """透明词典情感：返回 score(-1..1)/label/engine，逐词可解释。"""
    raw = str(text or "")
    tokens = set(re.findall(r"[a-z]+", raw.lower()))
    pos = len(tokens & _POS_EN) + sum(1 for w in _POS_ZH if w in raw)
    neg = len(tokens & _NEG_EN) + sum(1 for w in _NEG_ZH if w in raw)
    total = pos + neg
    score = round((pos - neg) / total, 3) if total else 0.0
    label = "positive" if score > 0.15 else (
        "negative" if score < -0.15 else "neutral")
    return {"score": score, "label": label, "engine": ENGINE,
            "pos_hits": pos, "neg_hits": neg}


def analyze_entries(entries: List[Dict[str, Any]], *,
                    keywords: List[str]) -> Dict[str, Any]:
    """对 rss 条目（title/summary/link/fetched_at）做命中+情感聚合。"""
    words = [str(k).strip().lower() for k in keywords if str(k).strip()]
    hits: List[Dict[str, Any]] = []
    for entry in entries or []:
        text = f"{entry.get('title', '')} {entry.get('summary', '')}"
        matched = [w for w in words if w in text.lower()]
        if not matched:
            continue
        hits.append({
            "title": entry.get("title"), "link": entry.get("link"),
            "fetched_at": entry.get("fetched_at"),
            "matched": matched, "sentiment": sentiment(text)})
    counts = {"positive": 0, "negative": 0, "neutral": 0}
    for hit in hits:
        counts[hit["sentiment"]["label"]] += 1
    return {"engine": ENGINE, "keywords": words, "hit_count": len(hits),
            "sentiment_counts": counts, "hits": hits}


def surge(current: int, previous: int, *, factor: float = 2.0,
          minimum: int = 5) -> Dict[str, Any]:
    """突增判定：当前窗命中 >= minimum 且 >= 上一窗 factor 倍。"""
    is_surge = current >= minimum and current >= max(previous, 1) * factor
    return {"surge": bool(is_surge), "current": int(current),
            "previous": int(previous), "factor": factor}


def report(*, space_id: str, rule_id: str, limit: int = 200,
           rss_path: Optional[Path] = None,
           path: Optional[Path] = None) -> Dict[str, Any]:
    """按规则对本 Space RSS 条目出舆情报告（跨 Space 规则不可见）。"""
    space = _require_space(space_id)
    rule = next((r for r in list_rules(space_id=space, path=path)
                 if r.get("id") == rule_id), None)
    if rule is None:
        raise OpinionError("规则不存在或不属于本 Space")
    from src.ai import rss_monitor

    entries = rss_monitor.list_entries(
        space_id=space, limit=limit, path=rss_path)
    result = analyze_entries(entries, keywords=rule["keywords"])
    result.update({"rule_id": rule_id, "space_id": space,
                   "entries_scanned": len(entries)})
    return result
