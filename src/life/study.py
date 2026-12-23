"""学习辅导薄切片（生活组 B33，140cov 裁定 F）。

Anki AGPL-3.0 外部工具、Moodle GPL-3.0、Kolibri MIT 均不嵌入、
不建第二 LMS；只借间隔重复算法思想（SM-2 公开算法，确定性
本地实现）：卡片/牌组、到期队列、0-5 评分推进间隔与难度
因子。辅导内容生成归模型+证据链，本模块只管复习调度。
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.life._common import LifeError, _lock, load, parse_day, require_space, require_text, save

_NAME, _ENV = "life-study.json", "JARVIS_LIFE_STUDY_STORE"


def add_card(*, space_id: str, deck: str, front: str, back: str,
             today: str, path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    card = {"id": uuid4().hex[:12], "space_id": space,
            "deck": require_text(deck, "牌组", 100),
            "front": require_text(front, "正面", 1000),
            "back": require_text(back, "背面", 1000),
            "ease": 2.5, "interval_days": 0, "reps": 0,
            "due": parse_day(today, "今天").isoformat()}
    with _lock:
        state = load(_NAME, _ENV, "cards", path)
        state["cards"].append(card)
        save(_NAME, _ENV, state, path)
    return dict(card)


def due_queue(*, space_id: str, today: str,
              path: Optional[Path] = None) -> List[Dict[str, Any]]:
    space = require_space(space_id)
    now = parse_day(today, "今天").isoformat()
    rows = [dict(c) for c in load(_NAME, _ENV, "cards", path)["cards"]
            if c.get("space_id") == space and c.get("due", "") <= now]
    return sorted(rows, key=lambda c: (c["due"], c["deck"]))


def grade(*, space_id: str, card_id: str, quality: int, today: str,
          path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    if not isinstance(quality, int) or not 0 <= quality <= 5:
        raise LifeError("评分须 0-5 整数")
    now = parse_day(today, "今天")
    with _lock:
        state = load(_NAME, _ENV, "cards", path)
        card = next((c for c in state["cards"]
                     if c.get("id") == card_id
                     and c.get("space_id") == space), None)
        if card is None:
            raise LifeError("卡片不存在于本 Space")
        if quality < 3:
            card["reps"] = 0
            card["interval_days"] = 1
        else:
            card["reps"] += 1
            if card["reps"] == 1:
                card["interval_days"] = 1
            elif card["reps"] == 2:
                card["interval_days"] = 6
            else:
                card["interval_days"] = max(
                    1, round(card["interval_days"] * card["ease"]))
        card["ease"] = max(1.3, card["ease"] + 0.1
                           - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        card["due"] = (now + timedelta(days=card["interval_days"])).isoformat()
        save(_NAME, _ENV, state, path)
    return dict(card)
