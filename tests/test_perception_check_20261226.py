"""perception-check guards: docs/PERCEPTION-CHECK-20261226.md"""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from src.ai import perception as P
from src.ai.perception import PerceptionObservation, TextPerceiver, WorldModel
from src.dual_engine import perception as dp


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    client = dp.resident_test_client()
    monkeypatch.setattr(dp, "default_client", lambda: client)


def test_world_model_entities_capped_events_copied_last_seen_monotonic():
    w = WorldModel()
    now = datetime.now(timezone.utc)
    for i in range(10050):
        w.apply(PerceptionObservation(id=str(i), source="text", timestamp=now,
                            entity=f"e{i}"))
    assert len(w.entities()) <= 10000
    assert w.state()["entity_count"] == len(w.entities())
    ev = w.events()
    ev[0].entity = "HACKED"
    ev[0].attributes["x"] = 1
    assert w.events()[0].entity != "HACKED"
    w2 = WorldModel()
    w2.apply(PerceptionObservation(id="1", source="text", timestamp=now,
                         entity="e", attributes={"a": 1}))
    w2.apply(PerceptionObservation(id="2", source="text",
                         timestamp=now - timedelta(days=1),
                         entity="e", attributes={"b": 2}))
    assert w2.entities()[0]["last_seen"] == now.isoformat()


def test_observation_timestamp_and_state_judged():
    naive = PerceptionObservation(id="x", source="text",
                        timestamp=datetime(2026, 1, 1), entity=None)
    assert naive.timestamp.tzinfo is not None
    assert naive.to_dict()["timestamp"].endswith("+00:00")
    future = PerceptionObservation(id="x", source="text",
                         timestamp=datetime(2999, 1, 1,
                                            tzinfo=timezone.utc),
                         entity=None)
    assert future.timestamp.year < 2999
    for raw, want in [("understood", "UNDERSTOOD"),
                      (" UNDERSTOOD ", "UNDERSTOOD"),
                      ("BOGUS", "NEW"), ("", "NEW")]:
        obs = PerceptionObservation(id="x", source="text",
                          timestamp=datetime.now(timezone.utc),
                          entity=None, state=raw)
        assert obs.state == want, raw


def test_verdict_garbage_fails_closed(monkeypatch):
    for verdict in (None, {}, [], {"entity_index": 0},
                    {"entity_index": True, "state": "UNDERSTOOD",
                     "confidence": 0.9},
                    {"entity_index": 0, "state": "BOGUS",
                     "confidence": 0.9},
                    {"entity_index": 0, "state": "UNDERSTOOD",
                     "confidence": "0.9"}):
        monkeypatch.setattr(P, "_judge",
                            lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as exc:
            TextPerceiver(keywords=["fox"]).perceive("fox")
        assert not isinstance(exc.value, (KeyError, TypeError)), verdict


def test_dual_contract_shape_judged():
    for resp in (None, [], "x", {"ok": True},
                 {"ok": True, "result": None},
                 {"ok": True, "result": []},
                 {"ok": False, "error": "boom"}):
        with pytest.raises(dp.PerceptionContractError):
            dp.unwrap_response(resp)
    with pytest.raises(dp.PerceptionContractError) as exc:
        dp.unwrap_response({"ok": False, "error": {
            "name": ["x"], "message": {"a": 1}}})
    assert "[" not in str(exc.value) and "{" not in str(exc.value)
    assert dp.envelope_space_id(["a"]) == dp.GLOBAL_SPACE
    assert dp.envelope_space_id(123) == dp.GLOBAL_SPACE
    assert dp.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(dp.PerceptionContractError):
        dp.build_request(["text"], "global_legacy", {})
    with pytest.raises(dp.PerceptionContractError):
        dp.build_request("text", "global_legacy", [("a", 1)])


def test_gateway_modality_normalised_note_bounded_echo_bounded():
    from fastapi import HTTPException
    from src.gateway.multimodal import multimodal_perceive

    class Up:
        filename = "../../etc/passwd"

        async def read(self, n=-1):
            return b"not an image"

    result = asyncio.run(multimodal_perceive(
        files=[Up()], modalities=[" IMAGE "], note="hello"))
    assert result["observations"][0]["source"] == "image"
    assert result["observations"][0]["state"] == "ENGINE_UNAVAILABLE"
    with pytest.raises(HTTPException) as exc:
        asyncio.run(multimodal_perceive(
            files=[Up()], modalities=["x" * 100000], note=""))
    assert len(str(exc.value.detail)) < 200
    with pytest.raises(HTTPException):
        asyncio.run(multimodal_perceive(
            files=[Up()], modalities=["image"], note="n" * 200000))
