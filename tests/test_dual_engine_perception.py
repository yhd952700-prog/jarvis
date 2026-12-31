"""Perception judgement: TS sole authority (dual134 A)."""
from __future__ import annotations

import pytest

from src.ai.perception import (
    ImagePerceiver,
    TextPerceiver,
    VideoPerceiver,
    get_perceiver,
    perceive_many,
)
from src.dual_engine import perception as contract


def test_contract_methods_and_envelope():
    assert frozenset({
        "text", "ocr", "audio", "video", "combine", "status",
        "perceiver", "stub", "video_clamp",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_text_perceiver_entity_and_state():
    obs = TextPerceiver(keywords=["fox", "dog"]).perceive("The Dog and fox")
    assert obs.entity == "fox"
    assert obs.state == "UNDERSTOOD"
    assert obs.confidence == 1.0
    empty = TextPerceiver().perceive("   ")
    assert empty.entity == "text"
    assert empty.state == "EMPTY"
    assert empty.confidence == 0.0


def test_perceiver_kind_and_stub():
    assert isinstance(get_perceiver("image"), ImagePerceiver)
    stub = get_perceiver("browser").perceive(b"x")
    assert stub.state == "NOT_IMPLEMENTED"
    assert stub.confidence == 0.0
    assert stub.entity is None


def test_video_clamp():
    assert VideoPerceiver(max_frames=0).max_frames == 1
    assert VideoPerceiver(max_frames=999).max_frames == 60
    assert VideoPerceiver(max_frames=8).max_frames == 8


def test_perceive_many_combine_state():
    result = perceive_many([
        {"modality": "text", "data": "hello world"},
        {"modality": "browser", "data": b"x"},
    ])
    assert result["understood_count"] == 1
    assert result["total_count"] == 2
    assert result["state"] == "PARTIAL"
    assert result["combined_text"] == "[text] hello world"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        TextPerceiver().perceive("hello")
