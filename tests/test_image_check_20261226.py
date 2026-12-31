"""image-check guards: shape judgement for image generation surfaces."""
from __future__ import annotations

import pytest

from src.ai.tools.media_tools import image_generate
from src.media.providers import MediaImage, generate_image, media_out_dir


def test_media_out_dir_kind_judged(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    assert media_out_dir("images").name == "images"
    for bad in ("../../tmp/evil", "/tmp/evil", ["x"], "", "a/b", "..", None, True):
        with pytest.raises(ValueError):
            media_out_dir(bad)


def test_generate_image_shapes_judged(tmp_path):
    ok = generate_image("sea", engine="procedural", width="256",
                        height=256, out_dir=tmp_path)
    assert ok.width == 256
    for kw in ({"width": True}, {"width": 256.9}, {"height": float("nan")},
               {"seed": 1.9}, {"seed": True}, {"engine": ["procedural"]},
               {"out_dir": ["x"]}, {"out_dir": __file__}):
        with pytest.raises(ValueError):
            args = {"engine": "procedural", "width": 256, "height": 256,
                    "out_dir": tmp_path}
            args.update(kw)
            generate_image("sea", **args)
    for prompt in (["sea"], "sea\ud800", 123, "x" * 10001):
        with pytest.raises(ValueError):
            generate_image(prompt, engine="procedural", width=256,
                           height=256, out_dir=tmp_path)


def test_image_tool_shapes_fail_clean(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    for kw in ({"width": True}, {"width": 256.9}, {"seed": 1.9},
               {"engine": ["procedural"]}, {"out_path": ["x"]},
               {"prompt": ["sea"]}):
        args = {"engine": "procedural", "width": 256, "height": 256}
        args.update(kw)
        out = image_generate(args.pop("prompt", "sea"), **args)
        assert out["success"] is False, kw


def test_media_image_direct_judged(tmp_path):
    good = MediaImage(path=tmp_path / "a.png", engine="procedural",
                      width=256, height=256, format="PNG", prompt="sea")
    assert good.width == 256
    for kw in ({"path": ["x"]}, {"engine": ["e"]}, {"width": "banana"},
               {"width": True}, {"height": 0}, {"format": {}},
               {"prompt": 123}, {"fallback_from": ["x"]}, {"note": ["x"]}):
        base = dict(path=tmp_path / "a.png", engine="procedural", width=256,
                    height=256, format="PNG", prompt="sea")
        base.update(kw)
        with pytest.raises(ValueError):
            MediaImage(**base)
