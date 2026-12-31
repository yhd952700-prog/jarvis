"""第四批分片C 负测：唯一 Computer 后端权威，fake 仅测试注入。"""
import importlib.util
import sys

import pytest


def test_old_dual_backend_modules_are_gone():
    for mod in (
        "src.ai.desktop_control.fake_backend",
        "src.ai.desktop_control.windows_backend",
        "src.ai.desktop_control.playwright_backend",
        "src.automation.backends",
        "src.ai.lcore",
        "src.ai.domain_templates",
        "src.ai.e2e_demo",
        "src.ai.vhl_benchmark",
    ):
        assert importlib.util.find_spec(mod) is None, mod


def test_fake_requires_explicit_test_injection():
    from src.computer.backends import ComputerBackendUnavailable, create_computer_backend

    with pytest.raises(ComputerBackendUnavailable):
        create_computer_backend("fake")
    with pytest.raises(ComputerBackendUnavailable):
        create_computer_backend(None)
    fake = create_computer_backend("fake", allow_fake=True)
    assert fake.is_real_backend is False
    assert fake.kind.value == "fake"


def test_default_desktop_backends_never_fake_off_windows(monkeypatch):
    from src.computer.backends import ComputerBackendUnavailable, default_desktop_backends

    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(ComputerBackendUnavailable):
        default_desktop_backends()


def test_one_fake_implements_desktop_browser_automation():
    from src.automation.contracts import ActionRequest
    from src.computer.backends.fake import FakeComputerBackend

    fake = FakeComputerBackend(pages={"https://example.test/": {
        "title": "T", "text": "hi", "elements": {"#a": {}}}})
    fake.mouse_move(3, 4)
    assert fake.mouse_position() == (3, 4)
    assert fake.screenshot().startswith(b"FAKEFRAME")
    fake.navigate("https://example.test/")
    fake.click("#a")
    assert fake.state()["title"] == "T"
    req = ActionRequest(session_id="s", step_no=1, action="focus",
                        target_ref="notepad")
    result = fake.execute(req)
    assert result.ok and fake.observe().focus == "notepad"
    assert fake.rollback(request=req, result=result).ok


def test_one_windows_backend_both_protocols_fail_closed_off_windows():
    from src.automation.contracts import ActionRequest, AutomationError
    from src.computer.backends.windows import WindowsComputerBackend

    backend = WindowsComputerBackend()
    assert backend.is_real_backend is True
    assert backend.kind.value == "native"
    if sys.platform != "win32":
        with pytest.raises(AutomationError):
            backend.observe()
        with pytest.raises(AutomationError):
            backend.execute(ActionRequest(
                session_id="s", step_no=1, action="open",
                params={"app": "notepad"}))
        with pytest.raises(RuntimeError):
            backend.mouse_move(1, 1)


def test_browser_adapter_single_engine_rejects_non_http_before_launch():
    from src.ai.tools.browser_tools import BrowserError
    from src.computer.backends.browser import BrowserComputerBackend

    backend = BrowserComputerBackend(headless=True)
    assert backend.is_real_backend is True
    assert backend.state() == {"url": "about:blank", "title": "",
                                "text": "", "elements": {}}
    with pytest.raises(BrowserError):
        backend.navigate("file:///etc/passwd")
    with pytest.raises(BrowserError):
        backend.navigate("https://169.254.169.254/latest/meta-data/")


def test_gate_rejects_fake_env_native_only():
    from src.automation.gate import AutomationGate

    env = {"JARVIS_AUTOMATION_ENABLED": "1",
           "JARVIS_AUTOMATION_BACKEND": "fake"}
    gate = AutomationGate(env=env, space_desktop_checker=lambda s: True,
                          space_member_checker=lambda p, s: True)
    decision = gate.evaluate("owner", metadata={"kind": "human"},
                             space_id="space-1")
    assert decision.allowed is False
    assert decision.backend_open is False
    env["JARVIS_AUTOMATION_BACKEND"] = "native"
    decision = gate.evaluate("owner", metadata={"kind": "human"},
                             space_id="space-1")
    assert decision.allowed is True
    # Space 默认关不变：未逐 Space 开启即关闭。
    gate_off = AutomationGate(env=env, space_desktop_checker=lambda s: False)
    assert gate_off.evaluate(
        "owner", metadata={"kind": "human"}, space_id="space-1").allowed is False


def test_controller_real_identity_is_attribute_not_class_name():
    from src.ai.desktop_control.controller import DesktopController
    from src.computer.backends.fake import FakeComputerBackend

    class WindowsDesktopBackend(FakeComputerBackend):
        pass

    ctl = DesktopController(WindowsDesktopBackend(), FakeComputerBackend())
    assert ctl.desktop_backend_real is False
    assert ctl.browser_backend_real is False


def test_local_tool_registry_without_lcore():
    from src.ai.tool_registry import executable_capabilities
    from src.ai.tools_local import build_local_tool_registry

    registry = build_local_tool_registry()
    caps = executable_capabilities(registry)()
    assert "python_compute" in caps
