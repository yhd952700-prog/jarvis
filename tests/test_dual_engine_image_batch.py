"""Dual-engine 229A: image batch judgement TS sole authority."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from src.ai.image_batch import ImageBatchError, convert_batch
from src.dual_engine.image_batch_judgement import build_request


def _png(width=4, height=3, mode="RGBA"):
    buf = io.BytesIO()
    Image.new(mode, (width, height), (10, 20, 30, 128)
              if mode == "RGBA" else (10, 20, 30)).save(buf, "PNG")
    return buf.getvalue()


def test_contract_shape():
    request = build_request("image_batch", "space-a",
                            {"phase": "preflight"})
    assert request["method"] == "image_batch"
    assert request["space_id"] == "space-a"


def test_convert_jpg_alias_thumbnail_quality():
    out = convert_batch(
        space_id="s", target_format=" jpg ", max_width=2,
        quality=250,
        images=[{"name": "a.png", "data": _png()}])
    assert out["ok"] == 1
    assert out["failed"] == 0
    row = out["results"][0]
    assert row["name"] == "a.png"
    assert row["format"] == "JPEG"
    assert row["width"] == 2
    assert row["height"] <= 3
    assert row["data"]
    assert row["error"] is None


def test_bad_item_fails_alone_and_counts():
    out = convert_batch(
        space_id="s", target_format="PNG",
        images=[{"name": "bad", "data": b"not an image"},
                {"data": _png(2, 2, "RGB")}])
    assert out["ok"] == 1
    assert out["failed"] == 1
    assert out["results"][0]["format"] is None
    assert out["results"][0]["error"]
    assert out["results"][1]["name"] == "image"


def test_gates_fail_closed():
    with pytest.raises(ImageBatchError):
        convert_batch(space_id=" ", target_format="PNG", images=[])
    with pytest.raises(ImageBatchError):
        convert_batch(space_id="s", target_format="TIFF", images=[])
    with pytest.raises(ImageBatchError):
        convert_batch(space_id="s", target_format="PNG",
                      images=[{}] * 101)
    with pytest.raises(ImageBatchError):
        convert_batch(space_id="s", target_format="PNG", images=[],
                      max_height=0)


def test_empty_batch_and_bound_forms():
    out = convert_batch(space_id=123, target_format="webp",
                        images=None, max_width="3", quality=0)
    assert out == {"results": [], "ok": 0, "failed": 0}


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.image_batch_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        convert_batch(space_id="s", target_format="PNG", images=[])
