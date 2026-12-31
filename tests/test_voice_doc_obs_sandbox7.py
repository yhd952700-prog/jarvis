"""LiveKit status entry guard, Hughes 2026-12-30 batch 7."""
import sys

from src.common.livekit_status import livekit_status


def test_livekit_status_shape_no_import_no_secret():
    out = livekit_status()
    assert out["provider"] == "LiveKit"
    assert isinstance(out["installed"], bool)
    assert isinstance(out["configured"], bool)
    assert "livekit.api" not in sys.modules or out["installed"]
    if out["installed"]:
        assert out["sdk_version"]
    else:
        assert out["sdk_version"] is None
    blob = repr(out).lower()
    assert "secret" not in blob or "no secret" in blob


def test_livekit_status_note_honest_agents_not_bundled():
    out = livekit_status()
    assert "agents" in out["note"]
    assert "approval" in out["note"]
