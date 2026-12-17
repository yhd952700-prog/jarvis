"""14 吉祥物 × 13 状态表现映射（E 线 13 状态增量）。

纯数据映射：每款吉祥物（jarvis-family-01..14）在每个员工状态下的
状态徽标（label/icon/tone）、动画类（animation_class）与
reduced-motion 静态降级（reduced_motion_class + static_badge）。
前端左列表/中聊天/右电脑区/手机共用同一份映射（API 下发
presentation 字段，前端模块 console-src/src/avatar-state 镜像类型）。
素材开关默认关时不下发素材 URL，本映射只含表现类名与徽标文案。
"""

from __future__ import annotations

from collections.abc import Mapping

from .engine import STATE_LABELS_ZH, AvatarState

MASCOT_IDS = tuple(f"jarvis-family-{index:02d}" for index in range(1, 15))

# 状态 -> (徽标图标名, 色调, 动画类, 静态降级徽标)
_STATE_PRESENTATION: dict[AvatarState, tuple] = {
    AvatarState.IDLE: ("dot", "neutral", "mascot-anim-idle", "待命"),
    AvatarState.LISTENING: ("ear", "info", "mascot-anim-listening", "聆听"),
    AvatarState.THINKING: ("thought", "info", "mascot-anim-thinking", "思考"),
    AvatarState.PLANNING: ("list", "info", "mascot-anim-planning", "规划"),
    AvatarState.WORKING: ("gear", "active", "mascot-anim-working", "工作中"),
    AvatarState.TOOL_RUNNING: (
        "wrench", "active", "mascot-anim-tool", "工具运行",
    ),
    AvatarState.AWAITING_APPROVAL: (
        "shield", "attention", "mascot-anim-awaiting", "等待审批",
    ),
    AvatarState.WAITING_FOR_INPUT: (
        "question", "attention", "mascot-anim-waiting-input", "等待输入",
    ),
    AvatarState.BLOCKED: (
        "barrier", "warning", "mascot-anim-blocked", "受阻",
    ),
    AvatarState.COMPLETED: ("check", "success", "mascot-anim-completed", "已完成"),
    AvatarState.ERROR: ("alert", "danger", "mascot-anim-error", "异常"),
    AvatarState.PAUSED: ("pause", "muted", "mascot-anim-paused", "已暂停"),
    AvatarState.OFFLINE: ("offline", "muted", "mascot-anim-offline", "离线"),
}

# Collaborating 是 Working 的活动徽标，不是第 14 状态。
COLLABORATING_BADGE = {
    "activity": "collaborating",
    "label_zh": "协作中",
    "icon": "people",
    "tone": "active",
    "animation_class": "mascot-anim-collaborating",
    "reduced_motion_class": "mascot-static",
    "static_badge": "协作中",
}


def presentation_for(
    avatar_id: str,
    state: AvatarState,
    activity: Mapping | None = None,
    detail: Mapping | None = None,
) -> dict:
    """单吉祥物单状态表现；未知 avatar_id 按通用占位仍给状态表现。"""
    icon, tone, animation_class, static_badge = _STATE_PRESENTATION[state]
    result = {
        "avatar_id": avatar_id or "",
        "state": state.value,
        "label_zh": STATE_LABELS_ZH[state],
        "badge": {
            "icon": icon,
            "tone": tone,
            "label_zh": STATE_LABELS_ZH[state],
        },
        "animation_class": animation_class,
        "reduced_motion_class": "mascot-static",
        "static_badge": static_badge,
        "activity_badge": (
            dict(COLLABORATING_BADGE)
            if activity and activity.get("type") == "collaborating"
            else None
        ),
    }
    detail = detail or {}
    if state is AvatarState.WAITING_FOR_INPUT:
        result["waiting_prompt"] = str(detail.get("prompt") or "")
    if state is AvatarState.BLOCKED:
        result["blocked_reason"] = str(detail.get("reason") or "")
        result["blocked_waiting_on"] = str(detail.get("waiting_on") or "")
    return result


def full_presentation_matrix() -> dict[str, dict[str, dict]]:
    """14 吉祥物 × 13 状态全矩阵（配置下发/测试核对用）。"""
    return {
        avatar_id: {
            state.value: presentation_for(avatar_id, state)
            for state in AvatarState
        }
        for avatar_id in MASCOT_IDS
    }
