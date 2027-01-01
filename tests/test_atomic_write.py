"""Atomic whole-file replacement.

Regression: a store ``_save``
reopened the live file with mode ``"w"``, which truncates it before a single
new byte is written. An interruption mid-write therefore destroyed the previous
(valid) store rather than leaving it intact. These tests force the failure
point and prove the old bytes are still there.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.common.atomic_write import atomic_write_bytes, atomic_write_text


def _fail_replace(*_args, **_kwargs):
    raise OSError("simulated power loss during os.replace")


def test_atomic_write_replaces_content_without_leaving_temp_files(tmp_path: Path) -> None:
    target = tmp_path / "payload.json"
    target.write_text("old", encoding="utf-8")

    atomic_write_text(target, '{"new": true}')

    assert json.loads(target.read_text(encoding="utf-8")) == {"new": True}
    leftovers = [p for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def test_atomic_write_failure_keeps_the_previous_file(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "payload.bin"
    target.write_bytes(b"original")

    monkeypatch.setattr("src.common.atomic_write.os.replace", _fail_replace)
    with pytest.raises(OSError, match="simulated power loss"):
        atomic_write_bytes(target, b"replacement-that-must-not-land")

    assert target.read_bytes() == b"original"
    leftovers = [p for p in tmp_path.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


