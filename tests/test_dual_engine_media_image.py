"""media/providers judgement sole authority is the TS core (166A)."""
from __future__ import annotations

import pytest

from src.dual_engine import media_image_judgement as contract
from src.media.providers import generate_image, list_providers


def test_generate_judged_by_ts_core(tmp_path):
    img = generate_image("sunset over the sea", engine="procedural",
                         width=10, height=99999, out_dir=tmp_path)
    assert img.engine == "procedural"
    assert img.width == 256
    assert img.height == 1024
    with pytest.raises(ValueError, match="提示词为空"):
        generate_image("   ", engine="procedural", out_dir=tmp_path)
    with pytest.raises(ValueError, match="未知引擎"):
        generate_image("x", engine="bogus", out_dir=tmp_path)


def test_providers_judged_by_ts_core():
    rows = list_providers()
    assert [r["name"] for r in rows] == [
        "pollinations", "procedural", "kenburns"]
    assert all(r["status"] == "available" for r in rows)


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        generate_image("x", engine="procedural", out_dir=tmp_path)
    with pytest.raises(contract.SidecarUnavailableError):
        list_providers()
