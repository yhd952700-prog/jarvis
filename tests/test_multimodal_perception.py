"""多模态深化线真测试（2026-12-20）：图/视频真引擎识别 + 多信息结合。

引擎未装的环境诚实 skip 真识别断言（状态面断言恒跑），不假绿。
"""
import io

import pytest

from src.ai.perception import (
    AudioPerceiver, ImagePerceiver, ScreenPerceiver, VideoPerceiver,
    get_perceiver, multimodal_status, perceive_many,
)


def _text_png(text, size=(900, 220)):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", size, "white")
    ImageDraw.Draw(img).text((40, 80), text, fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _text_video(texts, fps=5):
    """PyAV 真编码一段 mp4，每段文字停留 1 秒。"""
    av = pytest.importorskip("av")
    from PIL import Image, ImageDraw
    buf = io.BytesIO()
    container = av.open(buf, mode="w", format="mp4")
    stream = container.add_stream("mpeg4", rate=fps)
    stream.width, stream.height = 900, 220
    stream.pix_fmt = "yuv420p"
    for text in texts:
        img = Image.new("RGB", (900, 220), "white")
        ImageDraw.Draw(img).text((40, 80), text, fill="black")
        for _ in range(fps):
            frame = av.VideoFrame.from_image(img)
            for packet in stream.encode(frame):
                container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)
    container.close()
    return buf.getvalue()


def _ocr_ready():
    from src.ocr import ocr_available
    return ocr_available()


@pytest.mark.skipif(not _ocr_ready(), reason="rapidocr 未装，诚实跳过真识别")
def test_image_perceiver_reads_real_text():
    obs = ImagePerceiver().perceive(_text_png("JARVIS IMAGE OK 42"))
    assert obs.state == "UNDERSTOOD"
    assert "JARVIS" in obs.attributes["text"]
    assert obs.attributes["needs_review"] is True
    assert obs.confidence > 0.5


@pytest.mark.skipif(not _ocr_ready(), reason="rapidocr 未装，诚实跳过真识别")
def test_screen_perceiver_returns_element_boxes():
    obs = ScreenPerceiver().perceive(_text_png("SETTINGS SAVE BUTTON"))
    assert obs.state == "UNDERSTOOD"
    assert obs.attributes["lines"][0]["box"] is not None


@pytest.mark.skipif(not _ocr_ready(), reason="rapidocr 未装，诚实跳过真识别")
def test_video_perceiver_extracts_frame_text_timeline():
    data = _text_video(["FIRST SCENE ALPHA", "SECOND SCENE BETA"])
    obs = VideoPerceiver(max_frames=8).perceive(data)
    assert obs.state == "UNDERSTOOD", obs.attributes
    assert "ALPHA" in obs.attributes["text"]
    assert "BETA" in obs.attributes["text"]
    times = [t["first_seen_seconds"] for t in obs.attributes["timeline"]]
    assert times == sorted(times)


@pytest.mark.skipif(not _ocr_ready(), reason="rapidocr 未装，诚实跳过真识别")
def test_employee_combines_image_video_and_note():
    """员工真任务：图+视频+文字说明一次结合，结论含三源信息。"""
    result = perceive_many([
        {"modality": "image", "data": _text_png("INVOICE TOTAL 88")},
        {"modality": "video",
         "data": _text_video(["DELIVERY DATE JUNE"])},
        {"modality": "text", "data": "please verify both documents"},
    ])
    assert result["understood_count"] == 3
    assert result["state"] == "UNDERSTOOD"
    combined = result["combined_text"]
    assert "88" in combined and "JUNE" in combined
    assert "[text]" in combined


def test_status_reports_each_modality_honestly():
    status = multimodal_status()
    assert set(status["modalities"]) == {
        "image", "screen", "audio", "video", "text"}
    assert status["modalities"]["text"]["available"] is True
    assert 1 <= status["ready_count"] <= status["total_count"] == 5


def test_missing_engine_is_honest_not_fabricated(monkeypatch):
    import src.ocr as ocr_mod
    monkeypatch.setattr(ocr_mod, "ocr_available", lambda: False)
    obs = ImagePerceiver().perceive(_text_png("ANYTHING"))
    assert obs.state == "ENGINE_UNAVAILABLE"
    assert obs.confidence == 0.0
    assert not obs.attributes.get("text")


def test_audio_without_engine_or_bad_input_is_honest():
    obs = AudioPerceiver().perceive("not-bytes")
    assert obs.state == "ENGINE_UNAVAILABLE"
    assert obs.confidence == 0.0


def test_registry_real_perceivers_and_stub_only_for_unknown():
    assert isinstance(get_perceiver("image"), ImagePerceiver)
    assert isinstance(get_perceiver("video"), VideoPerceiver)
    assert get_perceiver("browser").perceive(b"x").state == "NOT_IMPLEMENTED"
