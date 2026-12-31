"""subtitle-check guards: subtitle residual shapes fail closed."""
from types import SimpleNamespace

import pytest

import src.ai.simultaneous as sim
import src.dual_engine.subtitle_segments as core
from src.voice import subtitles as sub
from src.voice.stt import TranscriptSegment

SEGS = [TranscriptSegment(0.0, 1.0, "hello", 0),
        TranscriptSegment(1.0, 2.0, "world", 1)]


def _verdict(monkeypatch, verdict):
    monkeypatch.setattr(
        core, "default_client",
        lambda: SimpleNamespace(call=lambda *a, **k: verdict))


def test_verdict_rows_garbage_fail_closed(monkeypatch):
    _verdict(monkeypatch, {"rows": [
        {"index": 0, "start_ms": 0, "end_ms": 1000,
         "speaker_label": 1}]})
    assert sub._clean_rows(SEGS)[0]["speaker_label"] == 1
    for rows in (
        [{"index": 99, "start_ms": 0, "end_ms": 1}],
        [{"index": -1, "start_ms": 0, "end_ms": 1}],
        [{"index": True, "start_ms": 0, "end_ms": 1}],
        [{"index": "0", "start_ms": 0, "end_ms": 1}],
        ["x"], "abc", {"index": 0},
        [{"index": 0, "start_ms": True, "end_ms": 1000.9,
          "speaker_label": {"token": "SECRET"}}],
        [{"index": 0, "start_ms": -500, "end_ms": -100}],
        [{"index": 0, "start_ms": 1000, "end_ms": 1000}],
        [{"index": 0, "start_ms": 0, "end_ms": 10 ** 18}],
        [{"index": 0, "start_ms": 0, "end_ms": 1,
          "speaker_label": "<script>"}],
        [{"index": 0, "start_ms": 0, "end_ms": 1},
         {"index": 0, "start_ms": 0, "end_ms": 1}],
    ):
        _verdict(monkeypatch, {"rows": rows})
        with pytest.raises(RuntimeError) as caught:
            sub._clean_rows(SEGS)
        assert "SECRET" not in str(caught.value)


def test_verdict_code_garbage_fail_closed(monkeypatch):
    for verdict in (
        {"code": "invalid_time", "index": 99},
        {"code": "invalid_time", "index": -1},
        {"code": "field_error", "index": 0, "field": {"x": 1}},
        {"code": "field_error", "index": 0, "field": "text"},
        {"code": {"token": "SECRET"}, "index": 0},
        {"code": "unknown_code", "index": 0},
    ):
        _verdict(monkeypatch, verdict)
        with pytest.raises(RuntimeError) as caught:
            sub._clean_rows(SEGS)
        assert "SECRET" not in str(caught.value)


def test_contract_garbage_fail_closed():
    assert core.envelope_space_id({"token": "SECRET"}) == "global_legacy"
    assert core.envelope_space_id(["a"]) == "global_legacy"
    assert core.envelope_space_id(" space-1 ") == "space-1"
    for fn in (
        lambda: core.build_request("clean", "s", "abc"),
        lambda: core.build_request({"x": 1}, "s", {}),
        lambda: core.build_request("clean", "s", {1: "x"}),
        lambda: core.unwrap_response("x"),
        lambda: core.unwrap_response({"ok": False, "error": "boom"}),
        lambda: core.SubtitleSegmentsClient(
            lambda r: "x").call("clean", "s", {}),
    ):
        with pytest.raises(core.SubtitleSegmentsContractError):
            fn()
    with pytest.raises(core.SubtitleSegmentsContractError) as caught:
        core.unwrap_response({"ok": False, "error": {
            "name": {"t": 1}, "message": {"token": "SECRET"}}})
    assert "SECRET" not in str(caught.value)
    for outcome in (None, [], {}, "x"):
        fake = SimpleNamespace(call=lambda *a, **k: outcome)
        with pytest.raises(core.SidecarUnavailableError):
            core.sidecar_transport(fake)(
                {"method": "clean", "space_id": "s", "params": {}})


def test_subtitle_text_shapes(monkeypatch):
    _verdict(monkeypatch, {"rows": [
        {"index": 0, "start_ms": 0, "end_ms": 1000}]})

    class Boom:
        start, end, speaker = 0.0, 1.0, None

        @property
        def text(self):
            raise RuntimeError("SECRET boom")

    with pytest.raises(ValueError) as caught:
        sub._clean_rows([Boom()])
    assert "SECRET" not in str(caught.value)
    with pytest.raises(ValueError):
        sub._clean_rows([TranscriptSegment(0, 1, "bad\ud800text")])
    with pytest.raises(ValueError):
        sub._clean_rows([TranscriptSegment(0, 1, "x" * 100_001)])
    with pytest.raises(ValueError):
        sub._clean_rows(
            [TranscriptSegment(i, i + 0.5, "x") for i in range(100_001)])
    rows = sub._clean_rows([TranscriptSegment(
        0, 1, "hi\r\n\r\n2\n00:00:02,000 --> 00:00:03,000\ninjected")])
    assert "\n\n" not in rows[0]["text"]
    assert rows[0]["text"].splitlines()[0] == "hi"


def test_simultaneous_subtitle_shapes(monkeypatch):
    interp = object.__new__(sim.SentenceInterpreter)
    interp.committed = [{"start": 0, "end": 1, "source": "a",
                         "translated": "b"}]
    interp.partial, interp.target = "", "en"
    for indices in ([-1], [99], [True], ["0"], "0", {"a": 1},
                    [0, 0], None):
        monkeypatch.setattr(
            sim, "_judge",
            lambda phase, params, idx=indices: {"indices": idx})
        with pytest.raises(sim.SimultaneousError):
            interp.dual_subtitles()
    monkeypatch.setattr(
        sim, "_judge", lambda phase, params: {"indices": [0]})
    interp.committed = [{"start": {"token": "SECRET"}}]
    with pytest.raises(sim.SimultaneousError):
        interp.dual_subtitles()
    interp.committed = "abc"
    with pytest.raises(sim.SimultaneousError):
        interp.dual_subtitles()

    def _judge(phase, params):
        if phase == "commit_gate" and not params.get("src_len"):
            return {"action": "raise_empty_sentence"}
        if phase == "translated" and not params.get("translated_len"):
            return {"action": "raise_empty_translation"}
        return {"committed": False, "action": None, "spoken": False}

    monkeypatch.setattr(sim, "_judge", _judge)
    interp.committed, interp._speak = [], None
    interp._translate = lambda src, tgt: {"token": "SECRET"}
    assert interp.feed_partial({"token": "SECRET"})["display"] == ""
    with pytest.raises(sim.SimultaneousError):
        interp.commit_sentence(
            text={"token": "SECRET"}, start=0, end=1)
    with pytest.raises(sim.SimultaneousError):
        interp.commit_sentence(text="hello", start=0, end=1)
