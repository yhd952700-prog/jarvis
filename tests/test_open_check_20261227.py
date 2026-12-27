"""Open-check guards: residual open surfaces fail closed."""
from types import SimpleNamespace

from src.desktop import repair


def test_model_settings_target_judges_base_and_model():
    for base in ({"x": "SECRET"}, 123, "javascript:alert(1)",
                 "https://evil.example", "http://127.0.0.1:99999",
                 "http://user:pass@127.0.0.1:8080", "http://127.0.0.1:8080/?x=1"):
        target = repair.model_settings_target(
            SimpleNamespace(base_url=base), {"k": "SECRET"})
        assert target["url"] == "", base
        assert target["model"] == ""
        assert "SECRET" not in str(target)
    ok = repair.model_settings_target(
        SimpleNamespace(base_url="http://127.0.0.1:8123/"), "deepseek-chat")
    assert ok["url"] == "http://127.0.0.1:8123/?p=settings"
    assert ok["model"] == "deepseek-chat"


def test_open_model_settings_no_fake_open():
    calls = []
    result = repair.open_model_settings(
        SimpleNamespace(base_url=""), "m", opener=calls.append)
    assert result["ok"] is False and calls == []
    for ret in (False, "false", 0, {"s": "SECRET"}):
        result = repair.open_model_settings(
            SimpleNamespace(base_url="http://127.0.0.1:8080"), "m",
            opener=lambda url, r=ret: r)
        assert result["ok"] is False, ret
        assert "SECRET" not in str(result)
    result = repair.open_model_settings(
        SimpleNamespace(base_url="http://127.0.0.1:8080"),
        {"s": "SECRET"}, opener="false", clipboard="x")
    assert result["ok"] is False
    assert "SECRET" not in str(result)


def test_chat_nav_open_view_judges_text_and_pages(monkeypatch):
    from src.gateway import chat_nav
    assert chat_nav.resolve_open_view({"x": "打开操作台 SECRET"}) is None
    assert chat_nav.resolve_open_view(123) is None
    monkeypatch.setitem(chat_nav.PAGES, "ops",
                        {"title": {"s": "SECRET"}, "phrases": "操作台"})
    found = chat_nav.resolve_open_view("打开操")
    assert found is None or "SECRET" not in str(found)


def test_repair_ui_open_url_and_dialog_judge_garbage(monkeypatch):
    from src.desktop import repair_ui
    opened = []
    dialog = object.__new__(repair_ui.RepairDialog)
    dialog._app = SimpleNamespace(_open_url=opened.append)
    dialog._open_url("javascript:alert(1)")
    dialog._open_url({"s": "SECRET"})
    dialog._open_url("https://evil.example/")
    assert opened == []
    dialog._open_url("http://127.0.0.1:8080/?p=settings")
    assert opened == ["http://127.0.0.1:8080/?p=settings"]
    # garbage existing dialog is not returned / does not crash creation
    class FakeDialog:
        def __init__(self, app):
            self.window = SimpleNamespace()
    monkeypatch.setattr(repair_ui, "RepairDialog", FakeDialog)
    app = SimpleNamespace(_repair_dialog="SECRET-string")
    made = repair_ui.open_repair_dialog(app)
    assert isinstance(made, FakeDialog)
    assert app._repair_dialog is made


def test_desktop_app_open_url_judges_garbage(monkeypatch):
    from src.desktop import app as desktop_app
    assert desktop_app._with_web_mode({"s": "SECRET"}) == ""
    assert desktop_app._with_web_mode("javascript:alert(1)") == ""
    assert desktop_app._with_web_mode(
        "http://127.0.0.1:8080/") == "http://127.0.0.1:8080/?mode=web"
    shell = object.__new__(desktop_app.DesktopApp)
    shell._published_holder = lambda: {"url": {"s": "SECRET"}}
    assert shell._published_console_url() == ""
    shell._published_holder = lambda: {"url": "https://evil.example"}
    assert shell._published_console_url() == ""


def test_desktop_open_in_browser_false_is_not_success(monkeypatch):
    from src.desktop import app as desktop_app
    shell = object.__new__(desktop_app.DesktopApp)
    shell._gateway_status = lambda: (True, "")
    shell._browser_url = lambda: "http://127.0.0.1:8080/?mode=web"
    notes = []
    shell._notify_unavailable = lambda action, reason: notes.append(action)
    monkeypatch.setattr(desktop_app.webbrowser, "open", lambda url: False)
    shell._open_in_browser()
    assert notes, "webbrowser.open False must surface unavailable"
