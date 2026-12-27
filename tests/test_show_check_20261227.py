"""Show-check guards: residual show/display surfaces fail closed."""
from src.desktop import tray
from src.desktop.native_window import NativeWindow, conflict_page, error_page
from src.gateway import display as d

SECRET = {"api_key": "SECRET123"}


def test_display_labels_never_echo_containers():
    assert d.provider_label(SECRET) == "未指定服务商"
    assert d.provider_label("x" * 5000) == "未指定服务商"
    assert d.model_display_name({"name": SECRET}) == "未命名模型"
    assert d.model_display_name(["x"]) == "未命名模型"
    assert d.model_display_name({"name": "deepseek-chat"}) == "deepseek-chat"
    assert "SECRET123" not in d.event_display_title(
        {"action": "task.created", "target": SECRET, "outcome": "success"})
    assert d.event_display_title("garbage") == "系统事件"
    assert d.event_display_title(
        {"action": "weird.secret_action_xyz"}) == "系统事件"
    assert "SECRET123" not in d.alert_user_message(
        {"name": SECRET, "severity": "high", "state": "firing"})
    assert d.machine_fragments(SECRET) == []


def test_enabled_false_string_never_reads_enabled():
    assert d.model_display_status(
        {"provider": "ollama", "enabled": "false"}) == "本地 Ollama · 未知"
    assert d.model_display_status(
        {"provider": "ollama", "enabled": True}) == "本地 Ollama · 已启用"
    assert d.model_display_status(
        {"provider": "ollama", "enabled": False}) == "本地 Ollama · 未启用"
    assert d.model_display_status(
        {"provider": "ollama"}) == "本地 Ollama · 可用"
    assert d.model_display_status("garbage") == "未指定服务商 · 可用"


def test_health_and_technical_detail_redaction():
    assert d.health_check_user_message(["x"], {"status": "healthy"}) == "检查项正常"
    assert "未知状态" in d.health_check_user_message("ai_provider", "garbage")
    detail = d.technical_detail(
        {"api_key": "SECRET123", "nested": {"token": "abc"},
         "message": "cpu_usage=93%"})
    assert "SECRET123" not in detail and "abc" not in detail
    assert "cpu_usage=93%" in detail
    alert = d.decorate_alert({"name": "a", "api_key": "SECRET123"})
    assert "SECRET123" not in alert["technical_detail"]
    body = d.internal_error_body(SECRET)
    assert "trace_id" not in body and "SECRET123" not in str(body)
    assert d.internal_error_body("trace-123")["trace_id"] == "trace-123"


def test_native_pages_escape_and_judge():
    page = error_page("<script>alert(1)</script>", SECRET)
    assert "<script>alert(1)</script>" not in page
    assert "SECRET123" not in page
    assert "服务没有在预期时间内就绪" in page
    for port in ("9999", True, 99999, 0, SECRET):
        page = conflict_page(port, SECRET)
        assert "SECRET123" not in page
        assert "网关端口 未知 已被占用" in page
    assert "网关端口 8000 已被占用" in conflict_page(8000, "owner")


class _Window:
    def __init__(self):
        self.shown = 0
        self.loaded = []

    def show(self):
        self.shown += 1

    def restore(self):
        pass

    def hide(self):
        pass

    def load_html(self, html):
        self.loaded.append(html)

    def load_url(self, url):
        self.loaded.append(url)


def _native():
    nw = NativeWindow.__new__(NativeWindow)
    nw._window = _Window()
    nw._visible = False
    nw._show_after_load = False
    nw._pending_session = None
    nw._load_state = "done"
    nw._loaded_url = None
    nw._on_visibility = None
    return nw


def test_show_false_string_never_shows():
    nw = _native()
    nw.show_error("t", "r", show="false")
    assert nw._window.shown == 0 and nw._visible is False
    nw.show_error("t", "r", show=True)
    assert nw._window.shown == 1 and nw._visible is True
    nw2 = _native()
    nw2.load_console(SECRET)
    assert nw2._window.loaded == []
    nw2.load_console("http://127.0.0.1:8000", session=["garbage"], show="false")
    assert nw2._window.loaded == ["http://127.0.0.1:8000"]
    assert nw2._window.shown == 0


def test_tray_show_key_and_menu_tamper():
    assert tray.request_show(SECRET, timeout=0) is False
    assert tray.request_show("", timeout=0) is False
    assert tray.tray_class_name(r"D:\data\a") == tray.tray_class_name(r"D:\DATA\A")
    widget = tray.SystemTray.__new__(tray.SystemTray)
    import threading
    widget._menu_lock = threading.Lock()
    widget._menu_items = "garbage"
    widget._disabled_actions = SECRET
    assert widget.action_labels() == {}
    widget.set_action_label(tray.ACTION_QUIT, "退出")
    assert widget.action_labels() == {}
    widget._menu_items = ((1, tray.ACTION_QUIT, "退出"), ("x", "y", SECRET))
    widget.set_action_label(SECRET, "新文案")
    assert widget.action_labels() == {tray.ACTION_QUIT: "退出"}
