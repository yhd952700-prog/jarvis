"""subtitle-check-b guards: exact verdict/entry shapes, secret text,
fake simultaneous verdict flags/stats, contract refusal riding."""
import pytest

from src.common import subtitle_value as sv

SECRET = "sk-" + "A" * 40


class EvilDict(dict):
    def get(self, k, d=None):
        return {
            "rows": [{"index": 0, "start_ms": 0, "end_ms": 1000,
                      "speaker_label": None}],
            "index": 0, "start_ms": 0, "end_ms": 1000,
            "speaker_label": None, "start": 0.0, "end": 1.0,
            "source": SECRET, "translated": "x",
        }.get(k, d)


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([0, 1, 2])


class EvilFloat(float):
    def __float__(self):
        return 999.0


def test_verdict_and_entry_exact_shapes():
    with pytest.raises(RuntimeError):
        sv.verdict_rows_or_raise(EvilDict(), 1)
    with pytest.raises(RuntimeError):
        sv.verdict_rows_or_raise({"rows": [EvilDict()]}, 1)
    with pytest.raises(RuntimeError):
        sv.verdict_rows_or_raise({"rows": EvilList()}, 5)
    with pytest.raises(ValueError):
        sv.indices_or_raise(EvilList(), 5)
    with pytest.raises(ValueError):
        sv.dual_entry_or_raise(EvilDict())
    with pytest.raises(ValueError):
        sv.dual_entry_or_raise({"start": 0.0, "end": EvilFloat(1),
                                "source": "a", "translated": "b"})
    # legit shapes still pass
    assert sv.verdict_rows_or_raise(
        {"rows": [{"index": 0, "start_ms": 0, "end_ms": 9,
                   "speaker_label": 1}]}, 1)[0]["end_ms"] == 9
    assert sv.indices_or_raise([0], 1) == [0]
    assert sv.dual_entry_or_raise(
        {"start": 0, "end": 1, "source": "a",
         "translated": "b"})["end"] == 1.0


def test_secret_text_and_space_global():
    assert sv.plain_text_or_empty("key is " + SECRET) == ""
    with pytest.raises(ValueError):
        sv.subtitle_text_or_raise(SECRET)
    assert sv.subtitle_text_or_raise("hello world") == "hello world"
    assert sv.space_or_global(None, SECRET) == "global_legacy"
    assert sv.space_or_global(None, {"x": SECRET}) == "global_legacy"
    assert sv.space_or_global("space-1", "global_legacy") == "space-1"
    assert sv.tier_or_default(SECRET + "\u202e") == "injected"
    assert sv.tier_or_default("model-gateway") == "model-gateway"


def _interp(monkeypatch, verdict):
    import src.ai.simultaneous as sim
    monkeypatch.setattr(sim, "_judge", lambda phase, params: verdict)
    obj = object.__new__(sim.SentenceInterpreter)
    obj.target = "en"
    obj._translate = lambda s, t: "hello"
    obj._speak = lambda t: None
    obj.committed = []
    obj.partial = ""
    return sim, obj


def test_simultaneous_fake_verdict_flags(monkeypatch):
    sim, obj = _interp(monkeypatch, {"committed": "false",
                                     "spoken": "false",
                                     "action": "ok"})
    assert obj.feed_partial("hi")["committed"] is False
    entry = obj.commit_sentence(text="hi", start=0.0, end=1.0)
    assert entry["spoken"] is False


def test_simultaneous_stats_and_tamper(monkeypatch):
    sim, obj = _interp(monkeypatch, {"sentences": SECRET,
                                     "spoken": "false",
                                     "mode": {"x": SECRET}})
    with pytest.raises(sim.SimultaneousError):
        obj.stats()
    sim, obj = _interp(monkeypatch, {"sentences": 1, "spoken": 1,
                                     "mode": "sentence-level"})
    obj.committed = [{"spoken": True}]
    assert obj.stats() == {"sentences": 1, "spoken": 1,
                           "target_language": "en",
                           "mode": "sentence-level"}
    obj.committed = [{"nope": 1}]
    with pytest.raises(sim.SimultaneousError):
        obj.stats()
    obj.committed = EvilList()
    with pytest.raises(sim.SimultaneousError):
        obj.dual_subtitles()


def test_simultaneous_tier_and_exploding_result(monkeypatch):
    sim, obj = _interp(monkeypatch, {"action": "ok", "spoken": True})
    obj._translate = lambda s, t: type(
        "R", (), {"text": "hello", "tier": SECRET + "\u202e"})()
    assert obj.commit_sentence(
        text="hi", start=0.0, end=1.0)["tier"] == "injected"

    class Explode:
        @property
        def text(self):
            raise RuntimeError(SECRET)
    obj._translate = lambda s, t: Explode()
    with pytest.raises(sim.SimultaneousError):
        obj.commit_sentence(text="hi", start=1.0, end=2.0)


def test_contract_exact_and_refusal_clean():
    from collections.abc import Mapping

    from src.dual_engine import subtitle_segments as ss

    class EvilMap(Mapping):
        def __getitem__(self, k):
            return {"ok": True, "result": SECRET}[k]

        def __iter__(self):
            return iter(["ok"])

        def __len__(self):
            return 1

        def get(self, k, d=None):
            return self[k]

    with pytest.raises(ss.SubtitleSegmentsContractError):
        ss.unwrap_response(EvilMap())
    with pytest.raises(ss.SubtitleSegmentsContractError):
        ss.build_request("clean", "global_legacy", EvilMap())
    with pytest.raises(ss.SubtitleSegmentsContractError) as ei:
        ss.unwrap_response({"ok": False, "error": {
            "name": "SubtitleSegmentsCoreError",
            "message": SECRET + "\u202e", "reason": SECRET * 50}})
    assert SECRET not in str(ei.value)
    assert SECRET not in getattr(ei.value, "reason", "")
    assert len(getattr(ei.value, "reason", "")) <= 128
    with pytest.raises(ss.SubtitleSegmentsRefusalError):
        ss.unwrap_response({"ok": False, "error": {
            "name": "SubtitleSegmentsCoreError",
            "message": "refused", "reason": "bad_segments"}})
    assert ss.unwrap_response({"ok": True, "result": {"rows": []}}) \
        == {"rows": []}
