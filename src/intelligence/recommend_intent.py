"""个性化推荐(规则冷启动) / 意图门 / 情绪分诊 / 多模态清单（智能20 之 9/10/11/12）。

存量权威保留：模型原生意图理解、opinion_monitor 词典层情感（VADER
MIT/SnowNLP MIT 升级触发在案）、gateway/multimodal+ai/perception。
成熟开源触发位：implicit MIT（推荐，数据量触发）、Rasa Apache-2.0
维护模式 F、spaCy MIT。语音情感无许可干净成品 H 观察。
本切片零新依赖：推荐只规则+理由不冒充模型、意图分类永不作权限判据、
情绪只作客服分诊且拒绝对机主本人建情感画像、多模态缺引擎如实标注。
"""
from __future__ import annotations

from typing import Any

from ._common import IntelError, finite_number, require_space, same_space_items

_INTENT_RULES = [
    ("payment", ("付款", "支付", "pay", "payment", "transfer money")),
    ("send", ("发送", "发给", "send", "email to", "message to")),
    ("delete", ("删除", "删掉", "delete", "remove file")),
    ("publish", ("发布", "publish", "post to")),
    ("create", ("创建", "新建", "create", "make a")),
    ("read", ("查看", "查询", "show", "list", "read")),
]
HIGH_RISK_INTENTS = {"payment", "send", "delete", "publish"}
MODALITIES = {"text", "image", "audio", "video", "screen", "document"}


def rule_recommend(space_id: str, *, items: Any, preferences: Any) -> dict:
    space = require_space(space_id)
    if not isinstance(preferences, dict):
        raise IntelError("preferences must be object")
    prefs = {str(k): finite_number(v, f"preference[{k}]")
             for k, v in preferences.items()}
    kept, dropped = same_space_items(space, items, "items")
    out = []
    for item in kept:
        iid = item.get("id")
        if not isinstance(iid, str) or not iid.strip():
            raise IntelError("item id required")
        tags = item.get("tags") or []
        if not isinstance(tags, list):
            raise IntelError("tags must be list")
        reasons = [f"tag:{t}" for t in tags if prefs.get(str(t), 0) > 0]
        score = sum(prefs.get(str(t), 0.0) for t in tags)
        quality = finite_number(item.get("quality", 0), "quality")
        out.append({"id": iid, "score": round(score + quality * 0.1, 6),
                    "reasons": reasons})
    out.sort(key=lambda r: (-r["score"], r["id"]))
    return {"space_id": space, "recommendations": out,
            "model_used": False, "mode": "rule_cold_start",
            "dropped_cross_space": dropped}


def intent_gate(space_id: str, *, text: str) -> dict:
    space = require_space(space_id)
    if not isinstance(text, str) or not text.strip():
        raise IntelError("text required")
    lowered = text.lower()
    intent = "unknown"
    for name, keywords in _INTENT_RULES:
        if any(k in lowered for k in keywords):
            intent = name
            break
    return {"space_id": space, "intent": intent,
            "classifier": "deterministic_keyword_narrow",
            "high_risk": intent in HIGH_RISK_INTENTS,
            "approval_required": intent in HIGH_RISK_INTENTS,
            "permission_granted": False}


def emotion_triage(space_id: str, *, messages: Any) -> dict:
    """Customer-service triage from caller sentiment scores.

    Refuses owner profiling: subject_kind owner/hughes is rejected.
    """
    space = require_space(space_id)
    kept, dropped = same_space_items(space, messages, "messages")
    out = []
    for msg in kept:
        if msg.get("subject_kind") in ("owner", "hughes", "self"):
            raise IntelError("owner emotion profiling is not built")
        mid = msg.get("id")
        if not isinstance(mid, str) or not mid.strip():
            raise IntelError("message id required")
        score = finite_number(msg.get("sentiment_score"), "sentiment_score")
        if not -1.0 <= score <= 1.0:
            raise IntelError("sentiment_score out of range")
        priority = ("human_first" if score <= -0.6
                    else "watch" if score < 0 else "normal")
        out.append({"id": mid, "sentiment_score": score, "priority": priority})
    order = {"human_first": 0, "watch": 1, "normal": 2}
    out.sort(key=lambda r: (order[r["priority"]], r["sentiment_score"]))
    return {"space_id": space, "queue": out,
            "dropped_cross_space": dropped, "auto_replied": False}


def multimodal_manifest(space_id: str, *, items: Any) -> dict:
    space = require_space(space_id)
    kept, dropped = same_space_items(space, items, "items")
    if not kept:
        raise IntelError("items required")
    out = []
    for item in kept:
        modality = item.get("modality")
        if modality not in MODALITIES:
            raise IntelError(f"unknown modality {modality!r}")
        ref = item.get("ref")
        if not isinstance(ref, str) or not ref.strip():
            raise IntelError("evidence ref required per item")
        status = item.get("engine_status", "available")
        if status not in ("available", "unavailable"):
            raise IntelError("engine_status must be available|unavailable")
        out.append({"modality": modality, "ref": ref,
                    "engine_status": status,
                    "understood": status == "available"})
    return {"space_id": space, "items": out,
            "complete": all(i["understood"] for i in out),
            "fabricated": False, "dropped_cross_space": dropped}
