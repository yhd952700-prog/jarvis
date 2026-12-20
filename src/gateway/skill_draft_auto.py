"""技能草稿自动产出触发：真实完成事件 → Hermes 草稿 → 校验 → 审批卡。

接线点（真实漏斗，事件在主任务已落终态之后才发）::

    队员任务完成  src/ai/collaboration.py（store.complete_task 后；
                  模型未配置走 block_task，不触发）
    目标完成      src/gateway/ai_management.py（final_state=completed，
                  落盘 + 台账投影后）
    复盘完成      src/gateway/skill_draft_review.py（目标终态
                  evaluation/子任务成败、队员任务失败终态、工作流
                  运行终态 completed/failed 的步骤成败组装复盘
                  记录后发 retrospective_completed；status 是复盘
                  结局 succeeded/partial/failed，失败不冒充成功；
                  workflow_run_completed 预留事件不直喂，旧草稿
                  经同源同族去重不重复）

安全口径（flag 默认安全）：

* ``JARVIS_SKILL_DRAFT_AUTO_ENABLED`` 默认关，仅 ``1/true/yes/on``
  开。自动产出是新行为，默认不刷待审队列，Hughes 显式开才跑。
* 草稿链 flag（``JARVIS_SKILL_DRAFT_CHAIN_ENABLED``）关时自动触发
  同样跳过：绝不绕过 Hermes 校验/审批卡、回旧直批队列自动塞草稿。
* 去重三道：同一来源事件（event_type+source_id）任一状态不重提；
  同 slug/同名已拒绝或已批准不重提（Hughes 拒过的不自动塞回）；
  待审同名/slug 返回已有草稿。模块锁串行 check+produce 防并发双卡。
* 跨源合并（agent 节点流程：目标复盘与工作流复盘同一份工作）：
  不同来源种类（goal/team_task/workflow_run）之间，关联源 id
  相交（工作流步骤 outputs 的 goal_id）或证据指纹共享达到较小
  集合一半时，只保留一份草稿，第二来源并入既有草稿
  review_merged_sources（指纹/关联 id 取并集），绝不改其
  status/enabled/approval——blocked 仍不可批、已拒绝不复活、
  未批准不生效。合并写失败 fail-open，不占限频额度。同源同
  证据沿用既有去重/限频口径，不在此合并。
* 改写同证据 linking（无 goal_id 关联、证据被改写措辞时精确
  指纹必然不同）：证据另算字符 3-gram shingle 指纹集落盘
  （review_evidence_shingles，只存哈希不存原文，调用方伪造的
  shingle 一律丢弃）；新证据与既有草稿 shingle 共享 ≥10 且
  较小集合包含率 ≥0.55 且 Jaccard ≥0.22 时判同证据合并一份
  （跨源与同源不同来源 id 均适用）。阈值从严：只共享一条
  泛化错误、同题不同事（周/季、抽查/逐笔）实测包含率
  ≤0.44 不误合并；同义词大改的深度改写仍可能漏合并，由
  限频封顶兜底，不为凑合并放宽阈值。旧草稿（有指纹、无
  shingle）由 backfill_evidence_shingles 存量回填：候选原文
  只从正文步骤行按已知证据模板剥前缀/后缀提取，且候选指纹
  必须命中已存指纹才采信（命中即与原始证据归一化逐字相同，
  正文套话/伪造验不过）——绝不无锚反推。无指纹或验不过的
  旧草稿诚实跳过，linking 对其仍不生效。
* 限频按落盘 metadata ``auto_produced_at`` 计数（重启不丢）：
  每提交者默认 3/小时、全局默认 10/小时，env 可调并钳制。
* blocked（D 级/风险命中）照进待审队列标 blocked、不建审批卡
  （链既有保证）；草稿绝不自动生效，只有 Hughes 审批决定才注册。
* 失败不影响主任务：本入口永不抛异常，校验拒收/库故障/建卡故障
  只记日志与审计，返回 outcome 给调用方（调用方不依赖它）。
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional

from src.common.windowing import sliding_windows

logger = logging.getLogger(__name__)

AUTO_ENABLED_ENV = "JARVIS_SKILL_DRAFT_AUTO_ENABLED"
#: 存量 shingle 回填运维逃生口（默认开，身份回填同口径）；
#: 与自动产出 flag 无关——回填只补指纹数据，不产草稿不建卡。
SHINGLE_BACKFILL_ENV = "JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL"
MAX_PER_HOUR_ENV = "JARVIS_SKILL_DRAFT_AUTO_MAX_PER_HOUR"
GLOBAL_MAX_PER_HOUR_ENV = "JARVIS_SKILL_DRAFT_AUTO_GLOBAL_MAX_PER_HOUR"

_ON_VALUES = {"1", "true", "yes", "on"}
#: 可触发自动产出的真实完成事件（点式别名归一后比对）。
ELIGIBLE_EVENTS = {
    "task_completed",
    "team_task_completed",
    "goal_completed",
    "retrospective_completed",
    "review_completed",
    "workflow_run_completed",
}
_COMPLETED_STATUSES = {"completed", "done", "success", "succeeded", ""}
#: 复盘事件的 status 是被复盘工作的结局（复盘本身已完成）：
#: 失败/部分完成的复盘同样可提炼教训，但结局必须如实标注，
#: cancelled 等无结局证据的状态不进漏斗。
REVIEW_EVENTS = {"retrospective_completed", "review_completed"}
# completed/done 是预留事件的旧口径（复盘本身完成、未标结局）；
# 复盘漏斗一律传如实结局 succeeded/partial/failed。
_REVIEW_OUTCOMES = {"succeeded", "success", "partial", "failed",
                    "off_track", "needs_human", "completed", "done"}
#: 同一来源已由同族事件产出过草稿时不重复产出（如旧版
#: goal_completed 草稿已在队列，复盘接线后同一目标不再出第二份）。
_SOURCE_KIND_BY_EVENT = {
    "goal_completed": "goal",
    "team_task_completed": "team_task",
    "workflow_run_completed": "workflow_run",
}
#: 结果文本太薄不编草稿：可提炼行 <2 且总长 <120 字直接跳过。
_MIN_LINES = 2
_MIN_SINGLE_LINE_CHARS = 120
_RATE_WINDOW_SECONDS = 3600
#: 证据指纹：归一化后短于此的载荷不入指纹（防泛化短句误合并）。
_MIN_EVIDENCE_CHARS = 12
_MAX_FINGERPRINTS = 40
_MAX_MERGED_SOURCES = 10
#: 改写 linking：字符 3-gram shingle（中英通用，语序调整/标点
#: 变化只损失边界 shingle）；阈值见模块 docstring 实测口径。
_SHINGLE_N = 3
_MAX_SHINGLES = 240
_SHINGLE_MIN_SHARED = 10
_SHINGLE_MIN_CONTAINMENT = 0.55
_SHINGLE_MIN_JACCARD = 0.22
_NON_WORD_RE = re.compile(r"[^\w]+", re.UNICODE)

_LOCK = threading.Lock()


def auto_enabled() -> bool:
    return (os.environ.get(AUTO_ENABLED_ENV) or "").strip().lower() in _ON_VALUES


def _limit(env_name: str, default: int) -> int:
    try:
        value = int((os.environ.get(env_name) or "").strip())
    except (TypeError, ValueError):
        return default
    return max(1, min(100, value))


def _audit(event: Dict[str, Any]) -> None:
    try:
        from .skill_runtime import append_audit

        append_audit(event)
    except Exception:  # noqa: BLE001 - 留痕失败只记日志
        logger.warning("skill_draft_auto audit failed: %s", event.get("event"),
                       exc_info=True)


def _normalize_event(event_type: str) -> str:
    return (event_type or "").strip().lower().replace(".", "_").replace("-", "_")


def _source_key(event_type: str, source_id: str) -> str:
    if not source_id:
        return ""
    return hashlib.sha256(
        f"{event_type}|{source_id}".encode("utf-8")
    ).hexdigest()[:24]


def _normalize_evidence(text: Any) -> str:
    normalized = _NON_WORD_RE.sub("", str(text or "").casefold())
    return normalized.replace("_", "")


def evidence_fingerprints(texts: Any) -> List[str]:
    """原始证据载荷 → 归一化指纹列表（去重保序，短泛化文本不入）。

    归一化：casefold + 去全部空白/标点——同一证据在目标复盘
    （评估摘要/子任务 result）与工作流复盘（步骤 summary）里
    标点/空格差异不影响命中；改写过的文本指纹不同，靠关联源
    id（goal_id）或 shingle linking（evidence_shingles）兜底。
    """
    fingerprints: List[str] = []
    if not isinstance(texts, (list, tuple)):
        return fingerprints
    for text in texts:
        normalized = _normalize_evidence(text)
        if len(normalized) < _MIN_EVIDENCE_CHARS:
            continue
        fingerprint = hashlib.sha256(
            normalized.encode("utf-8")).hexdigest()[:24]
        if fingerprint not in fingerprints:
            fingerprints.append(fingerprint)
        if len(fingerprints) >= _MAX_FINGERPRINTS:
            break
    return fingerprints


def evidence_shingles(texts: Any) -> List[str]:
    """原始证据载荷 → 字符 3-gram shingle 哈希集（改写 linking）。

    与精确指纹同一归一化、同一短文本门槛；只存哈希不存原文。
    改写（语序调整/增删虚词/标点变化）保留大部分 shingle，
    同义词大改则保留率低——阈值从严，宁漏合并靠限频兜底，
    不误合并不同工作。
    """
    shingles: List[str] = []
    seen = set()
    if not isinstance(texts, (list, tuple)):
        return shingles
    for text in texts:
        normalized = _normalize_evidence(text)
        if len(normalized) < _MIN_EVIDENCE_CHARS:
            continue
        # 字符窗口唯一权威 src.common.windowing（more-itertools
        # windowed），只产完整 3-gram。
        for gram_chars in sliding_windows(normalized, _SHINGLE_N):
            gram = "".join(gram_chars)
            hashed = hashlib.sha256(
                gram.encode("utf-8")).hexdigest()[:16]
            if hashed not in seen:
                seen.add(hashed)
                shingles.append(hashed)
                if len(shingles) >= _MAX_SHINGLES:
                    return shingles
    return shingles


def _shingle_similarity(
    mine: List[str], prior: List[str],
) -> Any:
    """(shared, containment, jaccard)；任一为空返回 (0, 0.0, 0.0)。"""
    mine_set, prior_set = set(mine), set(prior)
    if not mine_set or not prior_set:
        return 0, 0.0, 0.0
    shared = len(mine_set & prior_set)
    containment = shared / min(len(mine_set), len(prior_set))
    jaccard = shared / len(mine_set | prior_set)
    return shared, containment, jaccard


def _is_rewrite_match(shared: int, containment: float,
                      jaccard: float) -> bool:
    return (shared >= _SHINGLE_MIN_SHARED
            and containment >= _SHINGLE_MIN_CONTAINMENT
            and jaccard >= _SHINGLE_MIN_JACCARD)


def _evidence_key(fingerprints: List[str]) -> str:
    if not fingerprints:
        return ""
    return hashlib.sha256(
        "|".join(sorted(fingerprints)).encode("utf-8")).hexdigest()[:24]


def _clean_id_list(values: Any) -> List[str]:
    cleaned: List[str] = []
    if isinstance(values, (list, tuple)):
        for value in values:
            text = str(value or "").strip()
            if text and text not in cleaned:
                cleaned.append(text)
    return cleaned[:20]


def _prior_kind(metadata: Dict[str, Any]) -> str:
    return (str(metadata.get("review_source_kind") or "")
            or _SOURCE_KIND_BY_EVENT.get(
                str(metadata.get("auto_event") or ""), ""))


def _clean_shingle_list(values: Any) -> List[str]:
    cleaned: List[str] = []
    if isinstance(values, (list, tuple)):
        for value in values:
            text = str(value or "").strip()
            if text and text not in cleaned:
                cleaned.append(text)
    return cleaned[:_MAX_SHINGLES]


#: 正文步骤行里的证据模板（skill_draft_review 组装器口径）：
#: 候选原文 = 剥掉模板前缀/后缀后剩下的部分。提取只是提名，
#: 采信与否由已存指纹验证（见 verified_evidence_texts），
#: 模板漂移/套话/伪造一律验不过，不会误回填。
_EVIDENCE_LINE_RES = (
    re.compile(r"^评估摘要：(.+)$"),
    re.compile(r"^成功做法（(?:子任务|步骤)「[^」]*」）：(.+)$"),
    re.compile(r"^成功做法：(.+)$"),
    re.compile(r"^失败教训（(?:子任务|步骤)「[^」]*」）：(.+)$"),
    re.compile(r"^失败教训（运行终态）：(.+)$"),
    re.compile(r"^失败教训：(.+)$"),
)
#: 失败教训行尾的固定提醒后缀（组装器拼接）；候选同时保留
#: 剥与不剥两版，交给指纹验证裁决，原文自带同句也不误剥。
_EVIDENCE_SUFFIXES = (
    "——下次同类任务先避开这个失败点，再动手。",
    "——下次同类流程先避开这个失败点，再动手。",
)
_STEP_LINE_RE = re.compile(r"^\d+\.\s+(.+)$")


def _candidate_evidence_texts(content: Any) -> List[str]:
    """草稿正文 → 候选证据原文列表（未验证，保序去重）。"""
    candidates: List[str] = []
    for raw in str(content or "").splitlines():
        step = _STEP_LINE_RE.match(raw.strip())
        if not step:
            continue
        line = step.group(1).strip()
        for pattern in _EVIDENCE_LINE_RES:
            match = pattern.match(line)
            if not match:
                continue
            text = match.group(1).strip()
            variants = [text]
            for suffix in _EVIDENCE_SUFFIXES:
                if text.endswith(suffix):
                    variants.append(text[: -len(suffix)].strip())
            for variant in variants:
                if variant and variant not in candidates:
                    candidates.append(variant)
            break
    return candidates


def verified_evidence_texts(record: Dict[str, Any]) -> Any:
    """(验过的证据原文, 验过指纹数, 已存指纹总数)。

    候选原文的指纹命中已存 review_evidence_fingerprints 才算
    验过——命中即证明候选与产出时的原始证据归一化后逐字
    相同。无已存指纹返回 ([], 0, 0)：没有锚，绝不反推。
    """
    metadata = record.get("metadata") or {}
    stored = _clean_id_list(
        metadata.get("review_evidence_fingerprints"))
    if not stored:
        return [], 0, 0
    stored_set = set(stored)
    verified: List[str] = []
    matched = set()
    for candidate in _candidate_evidence_texts(record.get("content")):
        fingerprints = evidence_fingerprints([candidate])
        if fingerprints and fingerprints[0] in stored_set:
            verified.append(candidate)
            matched.add(fingerprints[0])
    return verified, len(matched), len(stored)


def shingle_backfill_enabled() -> bool:
    raw = (os.environ.get(SHINGLE_BACKFILL_ENV) or "").strip().lower()
    return raw not in ("0", "off", "false", "no")


def backfill_evidence_shingles(
    store: Any = None, *, dry_run: bool = False,
) -> Dict[str, Any]:
    """旧草稿 shingle 存量回填：备份 + 幂等 + 可回滚。

    只处理 origin=skill_learn、有已存指纹、无 shingle 的草稿；
    验过的证据原文算 shingle 落盘（与新产草稿同口径），部分
    验过只回填验过部分并在 marker 记 verified/total。只写
    metadata 两键，绝不碰 status/enabled/approval——blocked
    仍不可批、未批准不生效。有变更才整文件备份；写入中途
    失败自动整文件回滚。已有 shingle 的不碰（幂等，重复跑
    updated=0 且不产生新备份）。dry_run 只报数不写不备。
    """
    started = time.monotonic()
    result: Dict[str, Any] = {
        "enabled": shingle_backfill_enabled(),
        "dry_run": bool(dry_run),
        "scanned": 0,
        "updated": 0,
        "partial": 0,
        "skipped_has_shingles": 0,
        "skipped_no_fingerprint": 0,
        "skipped_unverified": 0,
        "backup_path": None,
    }
    if not result["enabled"]:
        return result
    if store is None:
        from .skill_store import SkillStore

        store = SkillStore()
    with _LOCK:
        updates: List[Any] = []
        for record in store.list_records():
            metadata = record.get("metadata") or {}
            if metadata.get("origin") != "skill_learn":
                continue
            result["scanned"] += 1
            if _clean_shingle_list(
                    metadata.get("review_evidence_shingles")):
                result["skipped_has_shingles"] += 1
                continue
            verified, matched, total = verified_evidence_texts(record)
            if not total:
                result["skipped_no_fingerprint"] += 1
                continue
            shingles = evidence_shingles(verified)
            if not verified or not shingles:
                result["skipped_unverified"] += 1
                continue
            if matched < total:
                result["partial"] += 1
            updates.append((str(record.get("id") or ""), {
                "review_evidence_shingles": shingles,
                "review_shingle_backfill": {
                    "at": time.time(),
                    "verified_fingerprints": matched,
                    "total_fingerprints": total,
                    "source": "fingerprint_verified_body",
                },
            }))
        if dry_run or not updates:
            result["updated"] = len(updates) if dry_run else 0
            return result
        from src.workbench.agent_identity import backup_file, rollback_file

        store_path = str(getattr(store, "path", "") or "")
        result["backup_path"] = (
            backup_file(store_path, tag="shingle-backfill")
            if store_path else None)
        try:
            for skill_id, metadata_updates in updates:
                store.set_metadata(skill_id, metadata_updates)
        except Exception as exc:  # noqa: BLE001 - 回滚后如实上报
            logger.warning(
                "skill_draft shingle backfill write failed, "
                "rolling back", exc_info=True)
            result["error"] = f"{type(exc).__name__}: {exc}"
            result["rolled_back"] = False
            if result["backup_path"] and store_path:
                try:
                    rollback_file(store_path, result["backup_path"])
                    result["rolled_back"] = True
                except Exception:  # noqa: BLE001 - 回滚失败也要上报
                    logger.warning(
                        "skill_draft shingle backfill rollback "
                        "failed", exc_info=True)
            return result
        result["updated"] = len(updates)
    # 可观测（o-observ）：函数内单点 INFO，任何调用方成功回填
    # 都可见；只记计数/跳过类别/耗时，不记草稿内容/id/备份路径。
    # 零更新（含 dry_run/幂等重跑）不打，避免启动噪声。
    logger.info(
        "skill_draft shingle backfill updated=%d partial=%d "
        "scanned=%d skipped_has_shingles=%d "
        "skipped_no_fingerprint=%d skipped_unverified=%d "
        "duration_ms=%d",
        result["updated"], result["partial"], result["scanned"],
        result["skipped_has_shingles"],
        result["skipped_no_fingerprint"],
        result["skipped_unverified"],
        int((time.monotonic() - started) * 1000))
    _audit({
        "event": "skill_draft_shingle_backfill",
        "updated": result["updated"],
        "partial": result["partial"],
        "skipped_unverified": result["skipped_unverified"],
        "skipped_no_fingerprint": result["skipped_no_fingerprint"],
        "backup_path": result["backup_path"] or "",
    })
    return result


def rollback_shingle_backfill(store: Any, backup_path: str) -> None:
    """手动回滚 shingle 回填：整文件恢复备份（备份保留不删）。"""
    from src.workbench.agent_identity import rollback_file

    rollback_file(str(getattr(store, "path", "") or ""), backup_path)


def _merge_cross_source(
    store: Any,
    record: Dict[str, Any],
    *,
    this_kind: str,
    source_id: str,
    outcome: str,
    occurred_at: str,
    fingerprints: List[str],
    linked_ids: List[str],
    shingles: Optional[List[str]] = None,
    match: str = "",
    similarity: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """把第二来源并入既有草稿 metadata；fail-open，绝不改审核态。

    只写 review_merged_sources / 指纹并集 / 关联 id 并集，不碰
    status/enabled/approval_id/validation_status——blocked 仍
    不可批、已拒绝不复活、未批准不生效。写失败只记日志，
    返回原 record（去重结论不变，主任务不受影响）。
    """
    metadata = dict(record.get("metadata") or {})
    merged = [m for m in (metadata.get("review_merged_sources") or [])
              if isinstance(m, dict)]
    entry = {
        "kind": this_kind,
        "source_id": source_id,
        "outcome": outcome,
        "occurred_at": occurred_at,
        "evidence_key": _evidence_key(fingerprints),
        "match": match,
    }
    if similarity:
        entry["similarity"] = similarity
    if not any(m.get("kind") == this_kind
               and m.get("source_id") == source_id for m in merged):
        merged.append(entry)
    merged = merged[-_MAX_MERGED_SOURCES:]
    prior_fps = _clean_id_list(metadata.get("review_evidence_fingerprints"))
    union_fps = list(dict.fromkeys([*prior_fps, *fingerprints]))
    union_fps = union_fps[:_MAX_FINGERPRINTS]
    prior_linked = _clean_id_list(metadata.get("review_linked_source_ids"))
    union_linked = _clean_id_list([*prior_linked, *linked_ids,
                                   *([source_id] if source_id else [])])
    prior_shingles = _clean_shingle_list(
        metadata.get("review_evidence_shingles"))
    union_shingles = _clean_shingle_list(
        [*prior_shingles, *(shingles or [])])
    updates = {
        "review_merged_sources": merged,
        "review_evidence_fingerprints": union_fps,
        "review_evidence_key": _evidence_key(union_fps),
        "review_linked_source_ids": union_linked,
        "review_evidence_shingles": union_shingles,
    }
    try:
        updated = store.set_metadata(str(record.get("id") or ""), updates)
        if isinstance(updated, dict) and updated.get("id"):
            return updated
    except Exception:  # noqa: BLE001 - 合并留痕失败不影响主任务
        logger.warning(
            "skill_draft_auto cross-source merge write failed "
            "(skill=%s kind=%s source=%s)",
            record.get("id"), this_kind, source_id, exc_info=True)
    return record


def _outcome(status: str, reason: str = "", record: Any = None) -> Dict[str, Any]:
    result: Dict[str, Any] = {"status": status, "reason": reason}
    if isinstance(record, dict):
        result["skill_id"] = str(record.get("id") or "")
        metadata = record.get("metadata") or {}
        result["approval_id"] = str(metadata.get("approval_id") or "")
        result["validation_status"] = str(metadata.get("validation_status") or "")
    return result


def on_skill_draft_event(
    event_type: str,
    *,
    task_title: str,
    result_text: str,
    status: str = "",
    source_id: str = "",
    role: str = "",
    plan_id: str = "",
    submitted_by: str = "",
    owner_account_id: str = "",
    employee_id: str = "",
    store: Any = None,
    approval_store: Any = None,
    now: Optional[float] = None,
    extra_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """真实完成事件入口：永不抛异常，返回 outcome dict。

    outcome.status: disabled / skipped / deduped / rate_limited /
    produced / blocked / failed。produced 表示草稿已进待审队列且
    审批卡已建（或建卡 fail-open 留痕）；blocked 表示草稿进队列
    标 blocked、无卡、永不可批。两者草稿都未生效。
    """
    event = _normalize_event(event_type)
    try:
        if not auto_enabled():
            return _outcome("disabled", "auto flag off")
        from .skill_draft_chain import chain_enabled

        if not chain_enabled():
            return _outcome("skipped", "draft chain off")
        if event not in ELIGIBLE_EVENTS:
            return _outcome("skipped", f"event not eligible: {event or '?'}")
        normalized_status = (status or "").strip().lower()
        if event in REVIEW_EVENTS:
            if normalized_status not in _REVIEW_OUTCOMES:
                return _outcome(
                    "skipped", f"review outcome not eligible: {status}")
        elif normalized_status not in _COMPLETED_STATUSES:
            return _outcome("skipped", f"status not completed: {status}")

        from src.ai.skill_learn import build_skill_draft, scrub_lines

        lines = scrub_lines(result_text)
        if len(lines) < _MIN_LINES and sum(len(x) for x in lines) < _MIN_SINGLE_LINE_CHARS:
            return _outcome("skipped", "result too thin to learn from")

        if store is None:
            from .skill_store import SkillStore

            store = SkillStore()
        draft = build_skill_draft(
            task_title=task_title,
            result_text=result_text,
            role=role,
            plan_id=plan_id,
            task_id=source_id,
        )
        if employee_id:
            draft["employee_id"] = employee_id
        source_key = _source_key(event, source_id)
        current = float(now if now is not None else time.time())
        # 跨源合并准备：证据原文只在内存里转指纹，落盘只有指纹/键；
        # 调用方伪造的指纹/合并记录一律丢弃，只认本漏斗计算与写入。
        extra = dict(extra_metadata or {})
        evidence_texts = extra.pop("review_evidence_texts", None)
        extra.pop("review_evidence_fingerprints", None)
        extra.pop("review_evidence_key", None)
        extra.pop("review_evidence_shingles", None)
        extra.pop("review_shingle_backfill", None)
        extra.pop("review_merged_sources", None)
        fingerprints = evidence_fingerprints(evidence_texts)
        shingles = evidence_shingles(evidence_texts)
        linked_ids = _clean_id_list(extra.get("review_linked_source_ids"))
        if linked_ids:
            extra["review_linked_source_ids"] = linked_ids
        else:
            extra.pop("review_linked_source_ids", None)
        if fingerprints:
            extra["review_evidence_fingerprints"] = fingerprints
            extra["review_evidence_key"] = _evidence_key(fingerprints)
        if shingles:
            extra["review_evidence_shingles"] = shingles
        this_kind = (str(extra.get("review_source_kind") or "")
                     or _SOURCE_KIND_BY_EVENT.get(event, ""))

        with _LOCK:
            records = store.list_records()
            # 去重一：同一来源事件任一状态不重提（事件重放/重试）。
            # 去重二：同 slug/同名已拒绝/已批准不重提；待审返回已有。
            for record in records:
                metadata = record.get("metadata") or {}
                if metadata.get("origin") != "skill_learn":
                    continue
                if source_key and metadata.get("auto_source_key") == source_key:
                    return _outcome("deduped", "same source event", record)
                # 去重一之二：同一来源同族事件已产出（如 goal_completed
                # 旧草稿 vs 复盘接线后的 retrospective_completed）。
                prior_kind = _prior_kind(metadata)
                if source_id and metadata.get("auto_source_id") == source_id:
                    if prior_kind and prior_kind == this_kind:
                        return _outcome(
                            "deduped",
                            "same source already drafted via "
                            f"{metadata.get('auto_event')}",
                            record,
                        )
                # 同证据合并：关联源 id 相交、证据精确指纹共享过半，
                # 或改写 shingle 相似达阈值（无 goal_id、措辞改写
                # 时靠这一路）= 同一份工作的两份复盘，只留一份，
                # 第二来源并入既有草稿（不改审核态、不占限频）。
                # 跨源与同源不同来源 id 均适用；同一来源已在上面
                # 去重。无证据载荷的事件三路皆空，不会误合并。
                if (metadata.get("status")
                        in ("draft", "rejected", "approved", "blocked")
                        and (linked_ids or source_id
                             or fingerprints or shingles)):
                    prior_ids = {
                        str(metadata.get("auto_source_id") or ""),
                        str(metadata.get("review_source_id") or ""),
                    } - {""}
                    prior_linked = set(_clean_id_list(
                        metadata.get("review_linked_source_ids")))
                    prior_linked |= {
                        str(m.get("source_id") or "")
                        for m in (metadata.get("review_merged_sources")
                                  or [])
                        if isinstance(m, dict)
                    } - {""}
                    # 关联 id 一路只认已知来源种类（防不同 id 命名
                    # 空间偶然撞值）；指纹/shingle 一路靠证据本身。
                    linked_hit = bool(
                        this_kind and prior_kind and (
                            (set(linked_ids) & (prior_ids | prior_linked))
                            or (({source_id} - {""}) & prior_linked)))
                    prior_fps = set(_clean_id_list(
                        metadata.get("review_evidence_fingerprints")))
                    shared = len(set(fingerprints) & prior_fps)
                    # 指纹门槛从严：共享 ≥2 条，或较小集合被全包含
                    # （agent 节点单 summary ⊆ 目标证据集）。只共享
                    # 一条泛化错误、两边各有其他证据时不误合并。
                    fingerprint_hit = bool(
                        shared and fingerprints and prior_fps
                        and (shared >= 2
                             or shared == min(len(fingerprints),
                                              len(prior_fps))))
                    # 改写 linking：精确指纹不同、无关联 id 时，
                    # shingle 相似达从严阈值判同证据（见 docstring）。
                    prior_shingles = _clean_shingle_list(
                        metadata.get("review_evidence_shingles"))
                    (shingle_shared, containment,
                     jaccard) = _shingle_similarity(
                         shingles, prior_shingles)
                    shingle_hit = _is_rewrite_match(
                        shingle_shared, containment, jaccard)
                    if linked_hit or fingerprint_hit or shingle_hit:
                        match = ("linked_source" if linked_hit else
                                 "evidence_fingerprint"
                                 if fingerprint_hit else
                                 "evidence_rewrite_shingle")
                        similarity = {
                            "shared_shingles": shingle_shared,
                            "containment": round(containment, 3),
                            "jaccard": round(jaccard, 3),
                        }
                        merged_record = _merge_cross_source(
                            store, record,
                            this_kind=this_kind,
                            source_id=source_id,
                            outcome=str(extra.get("review_outcome")
                                        or normalized_status),
                            occurred_at=str(
                                extra.get("review_occurred_at") or ""),
                            fingerprints=fingerprints,
                            linked_ids=linked_ids,
                            shingles=shingles,
                            match=match,
                            similarity=similarity,
                        )
                        _audit({
                            "event":
                                "skill_draft_auto_merged_cross_source",
                            "skill_id": record.get("id"),
                            "actor": submitted_by,
                            "trigger_event": event,
                            "source_id": source_id,
                            "review_source_kind": this_kind,
                            "merged_into_kind": prior_kind,
                            "match": match,
                            "shared_fingerprints": shared,
                            **similarity,
                        })
                        result = _outcome(
                            "deduped",
                            "same evidence merged into "
                            f"{prior_kind or 'existing'} draft "
                            f"via {match}",
                            merged_record,
                        )
                        result["merged"] = True
                        result["merged_into_kind"] = prior_kind
                        result["match"] = match
                        result["similarity"] = similarity
                        return result
                same = (
                    str(metadata.get("slug") or "") == draft["slug"]
                    or str(record.get("name") or "").casefold()
                    == draft["name"].casefold()
                )
                if same and metadata.get("status") in ("draft", "rejected", "approved"):
                    return _outcome(
                        "deduped",
                        f"existing draft status={metadata.get('status')}",
                        record,
                    )
            # 限频：落盘 auto_produced_at 计数，重启不丢。
            per_limit = _limit(MAX_PER_HOUR_ENV, 3)
            global_limit = _limit(GLOBAL_MAX_PER_HOUR_ENV, 10)
            recent_global = 0
            recent_mine = 0
            for record in records:
                metadata = record.get("metadata") or {}
                if not metadata.get("auto_trigger"):
                    continue
                produced_at = metadata.get("auto_produced_at")
                if not isinstance(produced_at, (int, float)):
                    continue
                if current - float(produced_at) >= _RATE_WINDOW_SECONDS:
                    continue
                recent_global += 1
                if str(metadata.get("submitted_by") or "") == (submitted_by or ""):
                    recent_mine += 1
            if recent_mine >= per_limit or recent_global >= global_limit:
                _audit({
                    "event": "skill_draft_auto_rate_limited",
                    "skill_id": "",
                    "actor": submitted_by,
                    "trigger_event": event,
                    "source_id": source_id,
                    "recent_mine": recent_mine,
                    "recent_global": recent_global,
                })
                return _outcome(
                    "rate_limited",
                    f"mine {recent_mine}/{per_limit} global "
                    f"{recent_global}/{global_limit} per hour",
                )

            from .skill_draft_chain import submit_chain_draft

            record = submit_chain_draft(
                store,
                draft,
                submitted_by=submitted_by,
                owner_account_id=owner_account_id,
                approval_store=approval_store,
                extra_metadata={
                    **extra,
                    "auto_trigger": True,
                    "auto_event": event,
                    "auto_source_id": source_id,
                    "auto_source_key": source_key,
                    "auto_produced_at": current,
                },
            )
        metadata = record.get("metadata") or {}
        blocked = metadata.get("validation_status") == "blocked"
        _audit({
            "event": "skill_draft_auto_produced",
            "skill_id": record.get("id"),
            "actor": submitted_by,
            "trigger_event": event,
            "source_id": source_id,
            "validation_status": metadata.get("validation_status"),
            "approval_id": metadata.get("approval_id") or "",
            "review_outcome": metadata.get("review_outcome") or "",
            "review_source_kind": metadata.get("review_source_kind") or "",
        })
        return _outcome("blocked" if blocked else "produced", "", record)
    except Exception as exc:  # noqa: BLE001 - 自动产出失败不影响主任务
        logger.warning(
            "skill_draft_auto failed (event=%s source=%s): %s",
            event, source_id, exc,
        )
        _audit({
            "event": "skill_draft_auto_failed",
            "skill_id": "",
            "actor": submitted_by,
            "trigger_event": event,
            "source_id": source_id,
            "error": f"{type(exc).__name__}: {exc}",
        })
        return _outcome("failed", f"{type(exc).__name__}: {exc}")


__all__ = [
    "AUTO_ENABLED_ENV",
    "ELIGIBLE_EVENTS",
    "REVIEW_EVENTS",
    "GLOBAL_MAX_PER_HOUR_ENV",
    "MAX_PER_HOUR_ENV",
    "SHINGLE_BACKFILL_ENV",
    "auto_enabled",
    "backfill_evidence_shingles",
    "evidence_fingerprints",
    "evidence_shingles",
    "on_skill_draft_event",
    "rollback_shingle_backfill",
    "shingle_backfill_enabled",
    "verified_evidence_texts",
]
