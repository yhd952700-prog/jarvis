"""Go engine file.sha256: differential vs hashlib + guards."""

from __future__ import annotations

import hashlib
import os
import random

import pytest

from src.common.go_engine import GoEngineUnavailable, call, status
from src.common.file_hash import sha256_file

pytestmark = pytest.mark.skipif(
    not status()["available"], reason="go engine binary not built in this env"
)


def test_differential_random_files(tmp_path):
    rng = random.Random(20261219)
    for size in (0, 1, 8192, 300_000):
        data = bytes(rng.randrange(256) for _ in range(size))
        p = tmp_path / f"f{size}.bin"
        p.write_bytes(data)
        assert sha256_file(p) == hashlib.sha256(data).hexdigest()


def test_hello_and_status():
    hello = call("engine.hello", {})
    assert hello["engine"] == "go"
    assert "file.sha256" in hello["methods"]
    assert status()["available"] is True


def test_guards_fail_closed(tmp_path):
    p = tmp_path / "x.bin"
    p.write_bytes(b"x")
    with pytest.raises(GoEngineUnavailable):
        call("file.sha256", {"path": str(p), "space_id": "other"}, space_id="mine")
    with pytest.raises(GoEngineUnavailable):
        call("file.sha256", {"path": str(p), "api_key": "plain"})
    with pytest.raises(GoEngineUnavailable):
        call("state.write", {})


def test_missing_binary_fail_closed(monkeypatch):
    import src.common.go_engine as ge

    monkeypatch.setenv("JARVIS_GO_ENGINE_BIN", "/nonexistent/jarvis-go-engine")
    monkeypatch.setattr(ge, "_proc", None)
    with pytest.raises(GoEngineUnavailable):
        ge.call("engine.hello", {})
