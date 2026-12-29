"""open-skydive audit: dry-run preview (guide-only) for desktop actions.

Learned from Valen-Team/open-skydive (Apache-2.0): MCP act defaults to
dry-run and Guide-only annotates without clicking. Jarvis desktop
execute() had no preview path: every call either dispatched or created
an approval request. Dry-run must run every boundary check, dispatch
nothing, create/consume no approval, and a fake-value flag must never
read as either mode.
"""
import pytest

from src.ai.desktop_control.models import BlockedError
from src.ai.desktop_control.service import DesktopSessionService
from src.computer.backends.fake import FakeComputerBackend
from src.computer.lease import ComputerLeaseRegistry

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


def make_service(tmp_path):
    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    svc = DesktopSessionService(
        backend_factory=lambda: (FakeComputerBackend(),
                                 FakeComputerBackend(pages=PAGES)),
        lock_root=tmp_path, computer_registry=registry,
        whitelist_check=lambda bot, tool: True)
    sess = svc.start_session(bot_key="brief-bot", actor="owner",
                             space_id="space-test", company_id="co-test")
    return svc, sess["session_id"]


def test_dry_run_previews_without_dispatch_or_approval(tmp_path):
    svc, sid = make_service(tmp_path)
    try:
        out = svc.execute(sid, "mouse_click",
                          {"x": 10, "y": 20,
                           "expected_observation": {"epoch": 1,
                                                    "sha256": "ab"}},
                          dry_run=True)
        assert out["status"] == "dry_run"
        assert out["executed"] is False
        assert out["requires_approval"] is True
        assert svc.audit(sid) == []
        assert svc.session_status(sid)["status"] == "active"
    finally:
        svc.close_session(sid)


def test_dry_run_fake_value_flag_refused(tmp_path):
    svc, sid = make_service(tmp_path)
    try:
        with pytest.raises(BlockedError):
            svc.execute(sid, "mouse_move", {"x": 1, "y": 2},
                        dry_run="false")
        assert svc.audit(sid) == []
    finally:
        svc.close_session(sid)


def test_dry_run_still_blocked_for_always_ask(tmp_path):
    svc, sid = make_service(tmp_path)
    try:
        with pytest.raises(BlockedError):
            svc.execute(sid, "payment", {}, dry_run=True)
    finally:
        svc.close_session(sid)


def test_gateway_dry_run_field_exact_bool():
    from pydantic import ValidationError

    from src.gateway.desktop_control import DesktopActionRequest

    assert DesktopActionRequest(kind="mouse_move").dry_run is False
    assert DesktopActionRequest(
        kind="mouse_move", dry_run=True).dry_run is True
    with pytest.raises(ValidationError):
        DesktopActionRequest(kind="mouse_move", dry_run="false")
