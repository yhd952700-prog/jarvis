"""个性化推荐(规则冷启动) / 意图门 / 情绪分诊 / 多模态清单（智能20 之 9/10/11/12）。

存量权威保留：模型原生意图理解、opinion_monitor 词典层情感（VADER
MIT/SnowNLP MIT 升级触发在案）、gateway/multimodal+ai/perception。
成熟开源触发位：implicit MIT（推荐，数据量触发）、Rasa Apache-2.0
维护模式 F、spaCy MIT。语音情感无许可干净成品 H 观察。
本切片零新依赖：推荐只规则+理由不冒充模型、意图分类永不作权限判据、
情绪只作客服分诊且拒绝对机主本人建情感画像、多模态缺引擎如实标注。

判定唯一权威是 TS 核心
``sidecar/src/intel-recommend-intent-judgement.ts``
（双引擎 270A 真移植，判定形态 Paperclip MIT
validators，IPC ``intel.recommend_intent``）：
rule_recommend 理由选择/排名序/冷启动标记
（model_used 恒 False）、intent_gate 关键词
意图选择与高风险/审批标记（permission_granted
恒 False）、emotion_triage 优先带与队列序
（auto_replied 恒 False、机主情感画像拒绝）、
multimodal_manifest 模态/引擎状态接受、
understood 标记与 complete（fabricated 恒
False）。此前 Python 判定已删，本模块只做
旧序探针适配：探针按旧序执行并在首个潜在
拒绝/探针错误处停探，typed facts 进 IPC
（outcome 枚举、数值、比较/真值布尔、探针
错误源、码点、序号），space/item/message
原文、tags、refs 与异常原文不进 IPC 本地
回填，_common 强制转换、lower 折叠、算术与
等值比较留 Python 数据面。信封为调用方真
Space；无效 Space 主张走 global_legacy 信封
由 TS 核心裁定旧错误。核心不可用上抛
fail-closed，绝不本地编造判定。生产调用方
gateway/intelligence_api 推荐意图端点。

怪癖保：理由只列偏好严格为正的 tag、排名
分数降序后 id 码点升序；意图规则按旧序
扫描首个关键词命中胜、高风险必审批且分类
永不授权；情绪优先带 -0.6 及以下
human_first、0 以下 watch、其余 normal，
队列按带后分数升序稳定排；清单仅全部引擎
available 才 complete。收窄登记：evil 强制/
等值/hash/真值/lower 钩子留 Python 探针按
旧序执行，str 子类排序与集合成员钩子不
超出适配器精确字符串探针复现，lower 返回
非 str 不复现旧版容器成员语义；重复 evil
get 钩子按暂存事实探一次，不按旧版每次
重读复现。
"""
from __future__ import annotations

import math
from typing import Any

from ._common import IntelError

HIGH_RISK_INTENTS = {"payment", "send", "delete", "publish"}
MODALITIES = {"text", "image", "audio", "video", "screen", "document"}

_MISSING = object()


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException],
           refusals: dict[str, str]) -> dict[str, Any]:
    from src.dual_engine.intel_recommend_intent_judgement import judge

    verdict = judge(method, envelope, params)
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"intel recommend-intent probe {source} failed "
            "without a captured error")
    if isinstance(action, str) and action in refusals:
        raise IntelError(refusals[action])
    return verdict


def _space_gate(method: str, space_id: Any) -> str:
    """Probe require_space in legacy order; the TS
    core decides the refusal. An invalid claim
    travels under global_legacy."""
    from src.dual_engine.intel_recommend_intent_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict[str, BaseException] = {}
    if not isinstance(space_id, str):
        envelope, kind = GLOBAL_SPACE, "not_str"
    else:
        try:
            truthy = bool(space_id.strip())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            envelope, kind = GLOBAL_SPACE, "ok"
            errors["space_probe"] = exc
        else:
            if truthy:
                envelope, kind = str.__str__(space_id), "ok"
            else:
                envelope, kind = GLOBAL_SPACE, "blank"
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "stop": "error" if errors else None,
         "error_source": "space_probe" if errors else None},
        errors, {"refuse_space": "space_id required"})
    if verdict.get("action") != "continue":
        raise TypeError(
            "intel recommend-intent space verdict unexpected: "
            f"{verdict.get('action')!r}")
    return envelope


class _RecommendIntentProbe:
    """Legacy-order probe state: facts for the TS
    core, captured errors and refusal messages
    rendered locally. Probing stops at the first
    potential refusal or probe error, exactly
    where legacy would have raised."""

    def __init__(self, method_kind: str) -> None:
        self.facts: dict[str, Any] = {
            "phase": "body", "method_kind": method_kind,
            "stop": None, "error_source": None}
        self.errors: dict[str, BaseException] = {}
        self.refusals: dict[str, str] = {}

    @property
    def stopped(self) -> bool:
        return self.facts["stop"] is not None

    def refuse(self, action: str, message: str) -> None:
        self.facts["stop"] = action
        self.refusals[action] = message

    def error(self, source: str, exc: BaseException) -> None:
        self.facts["stop"] = "error"
        self.facts["error_source"] = source
        self.errors[source] = exc

    def judge(self, method: str, envelope: str) -> dict[str, Any]:
        return _judge(method, envelope, self.facts,
                      self.errors, self.refusals)


def _finite(probe: _RecommendIntentProbe, value: Any, name: str,
            action: str) -> float | None:
    """Probe finite_number in legacy order."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        probe.refuse(action, f"{name} must be a number")
        return None
    try:
        out = float(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("finite_probe", exc)
        return None
    if not math.isfinite(out):
        probe.refuse(action, f"{name} must be finite")
        return None
    return out


def _get(probe: _RecommendIntentProbe, obj: Any, key: str,
         default: Any = _MISSING) -> Any:
    try:
        if default is _MISSING:
            return obj.get(key)
        return obj.get(key, default)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("get_probe", exc)
        return None


def _same_space(probe: _RecommendIntentProbe, space: Any, items: Any,
                name: str) -> tuple[list[Any], int]:
    """Probe same_space_items in legacy order."""
    if not isinstance(items, list):
        probe.refuse("refuse_items_list", f"{name} must be a list")
        return [], 0
    kept: list[Any] = []
    dropped = 0
    try:
        iterator = iter(items)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("item_probe", exc)
        return [], 0
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("item_probe", exc)
            break
        if not isinstance(item, dict):
            probe.refuse("refuse_items_entry",
                         f"{name} entries must be objects")
            break
        tag = _get(probe, item, "space_id")
        if probe.stopped:
            break
        if tag is not None:
            try:
                neq = bool(tag != space)
            except BaseException as exc:  # noqa: BLE001
                probe.error("item_probe", exc)
                break
            if neq:
                dropped += 1
                continue
        kept.append(item)
    return kept, dropped


def _text_ok(probe: _RecommendIntentProbe, value: Any, source: str) -> bool:
    """Probe ``isinstance(value, str) and value.strip()``."""
    if not isinstance(value, str):
        return False
    try:
        return bool(value.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(source, exc)
        return False


def _codepoints(value: str) -> list[int]:
    return [ord(ch) for ch in str.__str__(value)]


def rule_recommend(space_id: str, *, items: Any,
                   preferences: Any) -> dict:
    envelope = _space_gate("rule_recommend", space_id)
    probe = _RecommendIntentProbe("recommend")
    prefs: dict[str, float] = {}
    if not isinstance(preferences, dict):
        probe.refuse("refuse_preferences",
                     "preferences must be object")
    else:
        try:
            pairs = iter(preferences.items())
        except BaseException as exc:  # noqa: BLE001
            probe.error("items_probe", exc)
            pairs = iter(())
        while not probe.stopped:
            try:
                key, value = next(pairs)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                probe.error("items_probe", exc)
                break
            if probe.stopped:
                break
            try:
                text_key = str(key)
                name = f"preference[{key}]"
            except BaseException as exc:  # noqa: BLE001
                probe.error("str_probe", exc)
                break
            number = _finite(probe, value, name,
                             "refuse_preference")
            if probe.stopped:
                break
            prefs[text_key] = number
    kept: list[Any] = []
    dropped = 0
    if not probe.stopped:
        kept, dropped = _same_space(probe, space_id, items, "items")
    rows: list[dict[str, Any]] = []
    ids: list[Any] = []
    reason_texts: list[list[Any]] = []
    if not probe.stopped:
        for item in kept:
            iid = _get(probe, item, "id")
            if probe.stopped:
                break
            if not _text_ok(probe, iid, "id_probe"):
                if not probe.stopped:
                    probe.refuse("refuse_item_id", "item id required")
                break
            tags = _get(probe, item, "tags")
            if probe.stopped:
                break
            try:
                tags = tags or []
            except BaseException as exc:  # noqa: BLE001
                probe.error("tags_probe", exc)
                break
            if not isinstance(tags, list):
                probe.refuse("refuse_tags", "tags must be list")
                break
            tag_values: list[float] = []
            texts: list[Any] = []
            score_values: list[float] = []
            for tag in tags:
                try:
                    value = prefs.get(str(tag), 0)
                    positive = bool(value > 0)
                except BaseException as exc:  # noqa: BLE001
                    probe.error("tag_probe", exc)
                    break
                tag_values.append(float(value))
                if positive:
                    try:
                        texts.append(f"tag:{tag}")
                    except BaseException as exc:  # noqa: BLE001
                        probe.error("tag_probe", exc)
                        break
                else:
                    texts.append(None)
            if probe.stopped:
                break
            for tag in tags:
                try:
                    score_values.append(prefs.get(str(tag), 0.0))
                except BaseException as exc:  # noqa: BLE001
                    probe.error("tag_probe", exc)
                    break
            if probe.stopped:
                break
            raw_quality = _get(probe, item, "quality", 0)
            if probe.stopped:
                break
            quality = _finite(probe, raw_quality, "quality",
                              "refuse_quality")
            if probe.stopped:
                break
            score = round(sum(score_values) + quality * 0.1, 6)
            ids.append(iid)
            reason_texts.append(texts)
            rows.append({
                "id_codepoints": _codepoints(iid),
                "score": score,
                "tag_values": tag_values,
            })
    probe.facts["dropped"] = dropped
    probe.facts["rows"] = rows
    verdict = probe.judge("rule_recommend", envelope)
    recommendations = []
    for entry in verdict.get("recommendations") or []:
        row = int(entry["row"])
        recommendations.append({
            "id": ids[row],
            "score": rows[row]["score"],
            "reasons": [reason_texts[row][int(j)]
                        for j in entry["reason_tags"]],
        })
    return {"space_id": space_id,
            "recommendations": recommendations,
            "model_used": verdict.get("model_used"),
            "mode": verdict.get("mode"),
            "dropped_cross_space":
                verdict.get("dropped_cross_space")}


def intent_gate(space_id: str, *, text: str) -> dict:
    envelope = _space_gate("intent_gate", space_id)
    probe = _RecommendIntentProbe("intent")
    lowered_points: list[int] = []
    if not _text_ok(probe, text, "text_probe"):
        if not probe.stopped:
            probe.refuse("refuse_text", "text required")
    else:
        try:
            lowered = text.lower()
        except BaseException as exc:  # noqa: BLE001
            probe.error("lower_probe", exc)
        else:
            if isinstance(lowered, str):
                lowered_points = _codepoints(lowered)
            else:
                probe.error(
                    "lower_probe",
                    TypeError("lower() must return str"))
    probe.facts["lowered_codepoints"] = lowered_points
    verdict = probe.judge("intent_gate", envelope)
    return {"space_id": space_id,
            "intent": verdict.get("intent"),
            "classifier": verdict.get("classifier"),
            "high_risk": verdict.get("high_risk"),
            "approval_required": verdict.get("approval_required"),
            "permission_granted": verdict.get("permission_granted")}


def emotion_triage(space_id: str, *, messages: Any) -> dict:
    envelope = _space_gate("emotion_triage", space_id)
    probe = _RecommendIntentProbe("emotion")
    kept, dropped = _same_space(probe, space_id, messages,
                                "messages")
    ids: list[Any] = []
    scores: list[float] = []
    if not probe.stopped:
        for msg in kept:
            subject = _get(probe, msg, "subject_kind")
            if probe.stopped:
                break
            try:
                # Emotion judgement authority (emotion-sweep
                # 2026-12-26): casing/whitespace must not
                # bypass the owner-profiling refusal.
                from src.common.emotion_value import is_owner_subject
                owner = is_owner_subject(subject)
            except BaseException as exc:  # noqa: BLE001
                probe.error("subject_probe", exc)
                break
            if owner:
                probe.refuse(
                    "refuse_owner",
                    "owner emotion profiling is not built")
                break
            mid = _get(probe, msg, "id")
            if probe.stopped:
                break
            if not _text_ok(probe, mid, "id_probe"):
                if not probe.stopped:
                    probe.refuse("refuse_message_id",
                                 "message id required")
                break
            if mid in ids:
                # One message, one queue entry: a duplicated
                # id would be triaged (and human-handled)
                # twice under two scores.
                probe.refuse("refuse_duplicate_id",
                             "duplicate message id")
                break
            raw = _get(probe, msg, "sentiment_score")
            if probe.stopped:
                break
            score = _finite(probe, raw, "sentiment_score",
                            "refuse_sentiment")
            if probe.stopped:
                break
            if not -1.0 <= score <= 1.0:
                probe.refuse("refuse_sentiment_range",
                             "sentiment_score out of range")
                break
            ids.append(mid)
            scores.append(score)
    probe.facts["dropped"] = dropped
    probe.facts["scores"] = scores
    verdict = probe.judge("emotion_triage", envelope)
    queue = []
    for entry in verdict.get("queue") or []:
        queue.append({
            "id": ids[int(entry["row"])],
            "sentiment_score": scores[int(entry["row"])],
            "priority": entry["priority"],
        })
    return {"space_id": space_id, "queue": queue,
            "dropped_cross_space":
                verdict.get("dropped_cross_space"),
            "auto_replied": verdict.get("auto_replied")}


def _member_fact(probe: _RecommendIntentProbe, value: Any,
                 allowed: Any) -> tuple[str, list[int], bool]:
    """Probe set/tuple membership; TS re-decides
    from codepoints for exact strings."""
    if isinstance(value, str):
        return "str", _codepoints(value), \
            str.__str__(value) in allowed
    try:
        member = bool(value in allowed)
    except BaseException as exc:  # noqa: BLE001
        probe.error("member_probe", exc)
        return "other", [], False
    return "other", [], member


def multimodal_manifest(space_id: str, *, items: Any) -> dict:
    envelope = _space_gate("multimodal_manifest", space_id)
    probe = _RecommendIntentProbe("manifest")
    kept, dropped = _same_space(probe, space_id, items, "items")
    rows: list[dict[str, Any]] = []
    modalities: list[Any] = []
    refs: list[Any] = []
    statuses: list[Any] = []
    if not probe.stopped and not kept:
        probe.refuse("refuse_items_required", "items required")
    if not probe.stopped:
        for item in kept:
            modality = _get(probe, item, "modality")
            if probe.stopped:
                break
            m_kind, m_points, m_member = _member_fact(
                probe, modality, MODALITIES)
            if probe.stopped:
                break
            if not m_member:
                try:
                    message = f"unknown modality {modality!r}"
                except BaseException as exc:  # noqa: BLE001
                    probe.error("repr_probe", exc)
                    break
                probe.refuse("refuse_modality", message)
                break
            ref = _get(probe, item, "ref")
            if probe.stopped:
                break
            if not _text_ok(probe, ref, "ref_probe"):
                if not probe.stopped:
                    probe.refuse("refuse_ref",
                                 "evidence ref required per item")
                break
            status = _get(probe, item, "engine_status",
                          "available")
            if probe.stopped:
                break
            s_kind, s_points, s_member = _member_fact(
                probe, status, ("available", "unavailable"))
            if probe.stopped:
                break
            if not s_member:
                probe.refuse(
                    "refuse_engine_status",
                    "engine_status must be available|unavailable")
                break
            try:
                available = bool(status == "available")
            except BaseException as exc:  # noqa: BLE001
                probe.error("status_probe", exc)
                break
            modalities.append(modality)
            refs.append(ref)
            statuses.append(status)
            rows.append({
                "modality_kind": m_kind,
                "modality_codepoints": m_points,
                "modality_member": m_member,
                "status_kind": s_kind,
                "status_codepoints": s_points,
                "status_member": s_member,
                "status_available": available,
            })
    probe.facts["dropped"] = dropped
    probe.facts["rows"] = rows
    verdict = probe.judge("multimodal_manifest", envelope)
    out = []
    for index, entry in enumerate(verdict.get("rows") or []):
        out.append({
            "modality": modalities[index],
            "ref": refs[index],
            "engine_status": statuses[index],
            "understood": entry["understood"],
        })
    return {"space_id": space_id, "items": out,
            "complete": verdict.get("complete"),
            "fabricated": verdict.get("fabricated"),
            "dropped_cross_space":
                verdict.get("dropped_cross_space")}
