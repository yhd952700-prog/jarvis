"""14 吉祥物 × 13 状态表现适配（双引擎第四十四批 A）。

表现判定（状态徽标 icon/tone、动画类、reduced-motion 静态
降级、协作活动徽标、每状态浮现的详情键）唯一权威是 TS 核心
``sidecar/src/avatar-presentation.ts``（IPC
``avatar.presentation``，批量一调用）；本模块旧判定表已删，
只做适配：avatar 身份、状态引擎、``STATE_LABELS_ZH``（标签
唯一权威，本地回填）与详情值留 Python 单真相。进 IPC 的只有
mascot_index（0=未知占位、1..14 家族）/ state 枚举 /
collaborating 布尔；avatar_id、bot id、等待提示/受阻原因/
等待对象等用户内容绝不进 IPC，详情值按 TS 返回的
detail_keys 本地回填。核心不可用抛错 fail-closed，绝不编造
表现。素材开关默认关时不下发素材 URL，本映射只含表现类名
与徽标文案。
"""

from __future__ import annotations

from collections.abc import Mapping

from src.common.mascot_value import (
    detail_text,
    mascot_id_or_none,
    presentation_verdict_or_none,
)

from .engine import STATE_LABELS_ZH, AvatarState

MASCOT_IDS = tuple(f"jarvis-family-{index:02d}" for index in range(1, 15))

# 详情键 -> detail 源键（值本地回填，不进 IPC）。
_DETAIL_SOURCES = {
    "waiting_prompt": "prompt",
    "blocked_reason": "reason",
    "blocked_waiting_on": "waiting_on",
}


def _mascot_index(avatar_id: str) -> int:
    if isinstance(avatar_id, str) and avatar_id in MASCOT_IDS:
        return MASCOT_IDS.index(avatar_id) + 1
    return 0


def _present_batch(items: list[dict]) -> list[dict]:
    from src.dual_engine.avatar_presentation import (
        GLOBAL_SPACE,
        default_client,
    )

    result = default_client().call(
        "present", GLOBAL_SPACE, {"items": items})
    presentations = result.get("presentations") if type(result) is dict else None
    if type(presentations) is not list or len(presentations) != len(items):
        raise ValueError("avatar presentation core refused")
    return presentations


def _assemble(avatar_id, state, raw_verdict, detail,
              collaborating=False) -> dict:
    verdict = presentation_verdict_or_none(
        raw_verdict, state.value, collaborating=collaborating)
    label = STATE_LABELS_ZH[state]
    if verdict is None or verdict["static_badge"] != label:
        raise ValueError("avatar presentation core refused")
    result = {
        "avatar_id": avatar_id or "",
        "state": state.value,
        "label_zh": label,
        "badge": {
            "icon": verdict["badge"]["icon"],
            "tone": verdict["badge"]["tone"],
            "label_zh": label,
        },
        "animation_class": verdict["animation_class"],
        "reduced_motion_class": verdict["reduced_motion_class"],
        "static_badge": verdict["static_badge"],
        "activity_badge": verdict["activity_badge"],
    }
    if type(detail) is not dict:
        detail = {}
    for key in verdict["detail_keys"]:
        result[key] = detail_text(detail.get(_DETAIL_SOURCES[key]))
    return result


def presentation_for(
    avatar_id: str,
    state: AvatarState,
    activity: Mapping | None = None,
    detail: Mapping | None = None,
) -> dict:
    """单吉祥物单状态表现；未知 avatar_id 按通用占位仍给状态表现。"""
    if type(state) is not AvatarState:
        raise ValueError("state must be an AvatarState")
    clean_avatar = mascot_id_or_none(avatar_id) or ""
    collaborating = bool(
        type(activity) is dict
        and activity.get("type") == "collaborating")
    verdict = _present_batch([{
        "mascot_index": _mascot_index(clean_avatar),
        "state": state.value,
        "activity_collaborating": collaborating,
    }])[0]
    return _assemble(clean_avatar, state, verdict, detail,
                     collaborating=collaborating)


def full_presentation_matrix() -> dict[str, dict[str, dict]]:
    """14 吉祥物 × 13 状态全矩阵（配置下发/测试核对用，批量一调用）。"""
    states = list(AvatarState)
    verdicts = _present_batch([
        {
            "mascot_index": index + 1,
            "state": state.value,
            "activity_collaborating": False,
        }
        for index in range(len(MASCOT_IDS))
        for state in states
    ])
    matrix: dict[str, dict[str, dict]] = {}
    pos = 0
    for avatar_id in MASCOT_IDS:
        row = {}
        for state in states:
            row[state.value] = _assemble(
                avatar_id, state, verdicts[pos], None)
            pos += 1
        matrix[avatar_id] = row
    return matrix
