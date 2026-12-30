"""Dual-engine breach window core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
import time

import pytest


def _oneshot():
    from src.dual_engine.breach_window import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.breach_window as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client








def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.breach_window import GLOBAL_SPACE, BreachWindowRefusalError

    with pytest.raises(BreachWindowRefusalError) as caught:
        ts_core.call("window", GLOBAL_SPACE, {
            "breach_window_space_id": "other-space",
            "found": False,
            "now": {"value": 0},
            "notification_deadline": {"value": 0},
        })
    assert caught.value.reason == "space_mismatch"
