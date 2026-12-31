"""vision-check guards: docs/VISION-CHECK-20261226.md"""
import math
from datetime import datetime, timezone

import pytest

from src.ai.perception import (
    AudioPerceiver, ImagePerceiver, PerceptionObservation, ScreenPerceiver,
    StubPerceiver, TextPerceiver, VideoPerceiver, WorldModel,
    get_perceiver, perceive_many,
)


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    from src.dual_engine import perception as contract
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_keywords_and_text_shape_judged():
    assert TextPerceiver(keywords="fox").keywords == ["fox"]
    assert TextPerceiver(
        keywords=[123, None, "", " Fox ", "fox", ["dog"]]).keywords == ["fox"]
    assert TextPerceiver(keywords=[""]).perceive("hello").entity == "text"
    for data in (None, ["password", "hunter2"], {"a": 1}, 123):
        obs = TextPerceiver().perceive(data)
        assert obs.state == "EMPTY" and obs.confidence == 0.0, data
    obs = TextPerceiver().perceive(b"hello world")
    assert obs.attributes["word_count"] == 2


def test_bad_image_is_honest_not_crash():
    for cls in (ImagePerceiver, ScreenPerceiver):
        for data in (b"not an image", b"", "path.png", None, 123):
            obs = cls().perceive(data)
            assert obs.state == "ENGINE_UNAVAILABLE", (cls, data)
            assert obs.confidence == 0.0
            assert not obs.attributes.get("text")
    # memoryview 与 bytes 同口径（坏图仍诚实不可用，不崩）
    assert ImagePerceiver().perceive(
        memoryview(b"junk")).state == "ENGINE_UNAVAILABLE"


def test_modality_normalised_and_garbage_judged():
    assert isinstance(get_perceiver(" IMAGE "), ImagePerceiver)
    assert isinstance(get_perceiver("Screen"), ScreenPerceiver)
    for bad in (["image"], None, 123, "", "im age", "image\nx"):
        obs = get_perceiver(bad).perceive(b"x")
        assert obs.state == "NOT_IMPLEMENTED", bad
        assert isinstance(obs.source, str) and obs.source, bad
        assert "[" not in obs.source
    obs = StubPerceiver(["x"]).perceive(1)
    assert isinstance(obs.source, str) and "[" not in obs.source
    assert obs.provenance["modality"] == obs.source


def test_perceive_many_shape_judged():
    with pytest.raises(ValueError):
        perceive_many("hello")
    with pytest.raises(ValueError):
        perceive_many([{"modality": "text", "data": "hi"}] * 33)
    result = perceive_many([
        "junk", 123, None,
        {"modality": ["image"], "data": b"x"},
        {"modality": "IMAGE", "data": b"not an image"},
        {"modality": "text", "data": b"hello world"},
    ])
    assert result["total_count"] == 6
    states = [o["state"] for o in result["observations"]]
    assert states[3] == "NOT_IMPLEMENTED"
    assert states[4] == "ENGINE_UNAVAILABLE"
    assert "[text] hello world" in result["combined_text"]
    assert "b'" not in result["combined_text"]


def test_observation_direct_shape_judged():
    obs = PerceptionObservation(
        id=["x"], source=["image"], timestamp="2026", entity=["e"],
        attributes=[1], relations="rel", state=["UNDERSTOOD"],
        confidence=math.nan, provenance=[1])
    row = obs.to_dict()
    assert isinstance(row["id"], str) and row["id"]
    assert isinstance(row["source"], str) and "[" not in row["source"]
    assert row["entity"] is None
    assert row["attributes"] == {} and row["relations"] == []
    assert row["confidence"] == 0.0 and row["provenance"] == {}
    assert "T" in row["timestamp"]
    for conf, want in ((5, 1.0), (-1, 0.0), (True, 0.0), ("0.9", 0.0)):
        got = PerceptionObservation(
            id="1", source="image",
            timestamp=datetime.now(timezone.utc), entity=None,
            confidence=conf).confidence
        assert got == want, conf
    # to_dict 深拷贝：改返回不毒化本体
    obs = PerceptionObservation(
        id="1", source="text", timestamp=datetime.now(timezone.utc),
        entity="e", attributes={"nested": {"x": 1}},
        relations=[{"subject": "e", "predicate": "p", "object": "o",
                        "a": {"y": 1}}], provenance={"p": {"z": 1}})
    row = obs.to_dict()
    row["attributes"]["nested"]["x"] = 99
    row["relations"][0]["a"]["y"] = 99
    row["provenance"]["p"]["z"] = 99
    assert obs.attributes["nested"]["x"] == 1
    assert obs.relations[0]["a"]["y"] == 1
    assert obs.provenance["p"]["z"] == 1


def test_world_model_shape_and_alias_judged():
    wm = WorldModel()
    wm.apply(PerceptionObservation(
        id="1", source="text", timestamp=datetime.now(timezone.utc),
        entity=["e"], attributes=[("a", 1)], relations="abc"))
    assert wm.state()["entity_count"] == 0
    assert wm.state()["relationship_count"] == 0
    wm.apply(PerceptionObservation(
        id="2", source="text", timestamp=datetime.now(timezone.utc),
        entity="e", attributes={"nested": {"x": 1}},
        relations=[{"subject": "e", "predicate": "p", "object": "o",
                        "a": {"y": 1}}, "junk", 123]))
    assert wm.state()["relationship_count"] == 1
    wm.entities()[0]["attributes"]["nested"]["x"] = 99
    wm.relationships()[0]["a"]["y"] = 99
    assert wm.entities()[0]["attributes"]["nested"]["x"] == 1
    assert wm.relationships()[0]["a"]["y"] == 1
    with pytest.raises(ValueError):
        wm.apply("not an observation")


def test_video_audio_config_shape_judged():
    for bad in (True, 2.9, "12", None, math.nan, [12]):
        with pytest.raises(ValueError):
            VideoPerceiver(max_frames=bad)
    assert VideoPerceiver(max_frames=0).max_frames == 1
    assert VideoPerceiver(max_frames=999).max_frames == 60
    assert VideoPerceiver(filename=["x"]).filename == "video.mp4"
    assert VideoPerceiver(filename="../../etc/passwd").filename == "passwd"
    assert AudioPerceiver(language=["zh"]).language == "zh"
    assert AudioPerceiver(language="EN-us").language == "en-US"  # locale authority canonical (language-check)
    assert AudioPerceiver(filename=["x"]).filename == "audio.webm"
    # 坏视频/坏音频字节诚实不可用，不崩整单
    assert VideoPerceiver().perceive(
        b"not video").state == "ENGINE_UNAVAILABLE"
    assert AudioPerceiver().perceive(
        b"not audio").state == "ENGINE_UNAVAILABLE"
