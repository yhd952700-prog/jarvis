"""S3-2 desktop_control tests: serial / pause / verify / audit / record-hook / hard-rules / Windows-import.

Browser-backend shadow tests live in test_playwright_browser_backend.py
(replace-audit B #11: hand-rolled CDP client deleted, Playwright only).
"""
import sys, pytest
from src.ai.desktop_control.controller import DesktopController
from src.computer.backends.fake import FakeComputerBackend
from src.ai.desktop_control.models import (BlockedError, DesktopPausedError, LockBusyError,
                                       VerificationFailedError, RECORD_KINDS)
from src.computer.backends.windows import WindowsComputerBackend

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}},
         "https://captcha.test/": {"title": "reCAPTCHA check", "text": "verify you are human", "elements": {}}}

def make(**kw):
    kw.setdefault("approver", lambda k, p: True)
    return DesktopController(FakeComputerBackend(), FakeComputerBackend(pages=PAGES), **kw)

def test_serial_lock_refuses_second_task():
    c = make()
    with c.acquire("task-a"):
        with pytest.raises(LockBusyError): 
            with c.acquire("task-b"): pass
    with c.acquire("task-b"): pass  # free after release

def test_pause_blocks_and_never_auto_resumes():
    c = make(); c.pause("owner")
    with pytest.raises(DesktopPausedError): c.mouse_move(1, 1)
    import time; time.sleep(0.05)
    assert c.paused  # still paused: no auto-resume
    with pytest.raises(DesktopPausedError): c.mouse_move(1, 1)
    c.resume(); assert c.mouse_move(5, 5).verified

def test_verify_step_cursor_mismatch_stops_and_pauses():
    d = FakeComputerBackend(); d.fail_move = True
    c = DesktopController(d, FakeComputerBackend(pages=PAGES), approver=lambda k, p: True)
    with pytest.raises(VerificationFailedError): c.mouse_move(10, 10)
    assert c.paused  # fail-closed stop

def test_record_hook_contract_fields():
    events = []; c = make(record_hook=events.append)
    c.mouse_move(3, 4); c.key_press(["ctrl", "c"]); c.browser_navigate("https://example.test/")
    assert events and all(set(e) == {"kind", "params", "ts"} for e in events)
    assert [e["kind"] for e in events] == ["mouse_move", "key_press", "browser_navigate"]
    assert all(e["kind"] in RECORD_KINDS for e in events)

def test_audit_records_actions_and_verification():
    c = make()
    shot = c.capture_screenshot().detail  # verify-before-click observation
    token = {"epoch": shot["observation_epoch"], "sha256": shot["sha256"]}
    c.mouse_click(7, 8, expected_observation=token)
    c.browser_navigate("https://example.test/"); c.browser_type("#q", "hi")
    assert len(c.audit) == 4 and all(a.ok and a.verified for a in c.audit)

def test_approval_denied_blocks_and_audits():
    c = DesktopController(FakeComputerBackend(), FakeComputerBackend(pages=PAGES), approver=lambda k, p: False)
    with pytest.raises(BlockedError): c.browser_navigate("https://example.test/")
    assert c.audit and c.audit[-1].error == "approval_denied"
    c2 = DesktopController(FakeComputerBackend(), FakeComputerBackend(pages=PAGES))  # no approver -> deny by default
    with pytest.raises(BlockedError): c2.mouse_click(1, 1)

def test_captcha_stops_no_bypass():
    c = make()
    with pytest.raises(BlockedError): c.browser_navigate("https://captcha.test/")
    assert c.paused

def test_browser_verify_url_and_element_state():
    c = make(); r = c.browser_navigate("https://example.test/")
    assert r.detail["title"] == "Home"
    assert c.browser_click("#go").verified and c.browser_type("#q", "x").verified
    with pytest.raises(LookupError): c.browser_click("#missing")

def test_screenshot_hash():
    c = make(); a = c.capture_screenshot(); c.mouse_move(9, 9); b = c.capture_screenshot()
    assert a.detail["sha256"] != b.detail["sha256"] and a.detail["bytes"] > 0

def test_windows_backend_importable_and_guarded_on_linux():
    wb = WindowsComputerBackend()
    if sys.platform != "win32":
        with pytest.raises(RuntimeError): wb.mouse_move(1, 1)
        with pytest.raises(RuntimeError): wb.screenshot()

def test_no_captcha_bypass_code_exists():
    import pathlib
    src = "".join(p.read_text() for p in pathlib.Path("src/ai/desktop_control").glob("*.py")).lower()
    for bad in ("solve_captcha", "captcha_solver", "bypass_captcha", "2captcha", "anti-captcha"):
        assert bad not in src
