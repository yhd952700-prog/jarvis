"""B09 restic 随包面守卫（旧 console 观察/证据面已随删树移除）。"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_restic_surfaces_cover_payload_content_and_smoke():
    payload_doc = (ROOT / "packaging" / "PAYLOAD-CONTENT.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "runtime-restic" in payload_doc
    assert "restic" in payload_doc.lower()
    smoke = (ROOT / "packaging" / "smoke_payload.py").read_text(
        encoding="utf-8", errors="ignore")
    assert "_restic_check" in smoke
    assert "runtime-restic" in smoke
