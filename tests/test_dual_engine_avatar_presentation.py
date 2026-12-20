"""Dual-engine avatar presentation core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.avatar_presentation import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.avatar_presentation as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_presentation_judges_through_ts_core(ts_core):
    from src.avatar_state import AvatarState, presentation_for

    idle = presentation_for("jarvis-family-01", AvatarState.IDLE)
    assert idle["badge"] == {
        "icon": "dot", "tone": "neutral", "label_zh": "待命"}
    assert idle["animation_class"] == "mascot-anim-idle"
    assert idle["activity_badge"] is None
    collab = presentation_for(
        "jarvis-family-03", AvatarState.WORKING,
        activity={"type": "collaborating"})
    assert collab["activity_badge"]["label_zh"] == "协作中"
    blocked = presentation_for(
        "unknown-x", AvatarState.BLOCKED,
        detail={"reason": "等接口", "waiting_on": "emp-2"})
    assert blocked["avatar_id"] == "unknown-x"
    assert blocked["blocked_reason"] == "等接口"
    assert blocked["blocked_waiting_on"] == "emp-2"
    waiting = presentation_for(
        "", AvatarState.WAITING_FOR_INPUT, detail={"prompt": "选哪个？"})
    assert waiting["waiting_prompt"] == "选哪个？"
    assert "blocked_reason" not in waiting


def test_matrix_is_one_batch(ts_core):
    from src.avatar_state import full_presentation_matrix

    matrix = full_presentation_matrix()
    assert len(matrix) == 14
    assert all(len(states) == 13 for states in matrix.values())
    assert matrix["jarvis-family-14"]["offline"]["static_badge"] == "离线"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.avatar_presentation as contract
    from src.avatar_state import AvatarState, presentation_for

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError, match="sidecar down"):
        presentation_for("jarvis-family-01", AvatarState.IDLE)


def test_space_envelope_guard(ts_core):
    from src.dual_engine.avatar_presentation import (
        AvatarPresentationRefusalError,
    )

    with pytest.raises(AvatarPresentationRefusalError) as exc:
        ts_core.call("present", "global_legacy", {
            "items": [],
            "avatar_presentation_space_id": "other-space",
        })
    assert exc.value.reason == "space_mismatch"
