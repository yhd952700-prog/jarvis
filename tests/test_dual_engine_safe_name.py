"""Dual-engine safe name core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.safe_name as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_sanitize_through_ts_core(ts_core):
    from src.common.safe_name import safe_file_name

    assert safe_file_name("a/b:c") == "a-b-c"
    assert safe_file_name("", "fb") == "fb"
    assert safe_file_name("中文 名") == "中文-名"
    assert safe_file_name("  -.报告.-  ") == "报告"
    assert safe_file_name("CON.txt", guard_windows_reserved=True) == "_CON.txt"
    assert safe_file_name("CON.txt") == "CON.txt"
    assert safe_file_name("com10", guard_windows_reserved=True) == "com10"
    assert safe_file_name("x" * 200) == "x" * 120
    assert safe_file_name(None, "item") == "item"
    assert safe_file_name(123) == "123"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.safe_name as contract
    from src.common.safe_name import safe_file_name
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        safe_file_name("report")
