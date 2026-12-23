"""Media-tool judgement sole authority is the TS core
(dual197 A): image/video tool gates judge through
sidecar/src/media-tool-judgement.ts via the resident
test transport injected in conftest; prompt/path/engine
text never crosses IPC and a core outage fails closed.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import src.ai.tools.media_tools as media_tools


def _fake_image(tmp_path, **kw):
    path = tmp_path / "img.jpg"
    path.write_bytes(b"jpg")
    return SimpleNamespace(
        path=path, engine=kw.get("engine"), width=kw.get("width"),
        height=kw.get("height"), format="jpg", prompt=kw.get("prompt"),
        fallback_from=kw.get("fallback_from", ""), note="n")


def test_image_gates_and_engine_auto(monkeypatch, tmp_path):
    seen = {}

    def gen(prompt, engine=None, width=None, height=None, seed=None,
            out_dir=None):
        seen.update(prompt=prompt, engine=engine, width=width,
                    height=height, seed=seed)
        return _fake_image(tmp_path, engine=engine, width=width,
                           height=height, prompt=prompt)

    monkeypatch.setattr(media_tools, "_gen_image", gen)
    monkeypatch.setattr(media_tools, "media_out_dir", lambda kind: tmp_path)
    assert media_tools.image_generate("  ") == {
        "success": False, "status": "failed",
        "error": "提示词为空，出不了图。"}
    bad = media_tools.image_generate("cat", width="x")
    assert bad["success"] is False
    assert "尺寸须是数字" in bad["error"]
    bad_seed = media_tools.image_generate("cat", seed="x")
    assert bad_seed["success"] is False
    assert "seed 须是整数" in bad_seed["error"]
    ok = media_tools.image_generate(" cat ", engine="", seed="7")
    assert ok["success"] is True
    assert ok["status"] == "ok"
    assert seen == {"prompt": "cat", "engine": "auto", "width": 1024,
                    "height": 1024, "seed": 7}
    assert "fallback_from" not in ok


def test_image_fallback_included(monkeypatch, tmp_path):
    def gen(prompt, engine=None, width=None, height=None, seed=None,
            out_dir=None):
        return _fake_image(tmp_path, engine=engine, width=width,
                           height=height, prompt=prompt,
                           fallback_from="pollinations")

    monkeypatch.setattr(media_tools, "_gen_image", gen)
    monkeypatch.setattr(media_tools, "media_out_dir", lambda kind: tmp_path)
    ok = media_tools.image_generate("cat")
    assert ok["fallback_from"] == "pollinations"
    assert ok["note"] == "n"


def test_video_gates_and_source_selection(monkeypatch, tmp_path):
    monkeypatch.setattr(media_tools, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(media_tools, "media_out_dir", lambda kind: tmp_path)
    assert "时长须是数字" in media_tools.video_generate(
        prompt="x", duration="abc")["error"]
    for bad in (0.5, 30.1, float("nan"), float("inf")):
        out = media_tools.video_generate(prompt="x", duration=bad)
        assert out["success"] is False
        assert "1–30" in out["error"]
    empty = media_tools.video_generate()
    assert empty["success"] is False
    assert "都空了" in empty["error"]

    made = _fake_image(tmp_path, engine="auto", width=1, height=1,
                       prompt="cat")
    monkeypatch.setattr(
        media_tools, "_gen_image",
        lambda prompt, engine=None, out_dir=None: made)
    monkeypatch.setattr(
        media_tools, "_image_to_video",
        lambda src, target, duration=None: SimpleNamespace(
            path=Path(target), engine="ffmpeg", width=1, height=1,
            duration=duration, fps=24, source_image=src))
    ok = media_tools.video_generate(prompt="cat", duration=5)
    assert ok["success"] is True
    assert ok["generated_image"] == str(made.path)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.media_tool_judgement as contract

    def boom(*args, **kwargs):
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        media_tools.image_generate("cat")
