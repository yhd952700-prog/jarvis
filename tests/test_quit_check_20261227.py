"""quit-check guards: residual quit shapes fail closed."""
import threading

from src.desktop.app import DesktopApp, _describe_stop
from src.desktop.native_window import NativeWindow
from src.desktop.tray import MENU_ITEMS, SystemTray


def _app(**over):
    a = DesktopApp.__new__(DesktopApp)
    a._closing = False
    a._stop_source = ""
    a._stop_event = threading.Event()
    a._boot_thread = None
    a._stop_thread = None
    a._stop_result = {"stopped": True, "graceful": True, "elapsed": 0.1}
    a._labels = {}
    a._root = None
    a._tray = None
    a._dpi_watcher = None
    a._native = None
    a._stopping = False
    a._stop_logged = True
    a._restart_after_stop = False
    a._tray_snapshot = None
    a.service = type("S", (), {"stop": lambda s: {"stopped": True}})()
    a._stop_state_poller = lambda: None
    a._clear_token = lambda: None
    a._refresh_status_text = lambda **k: None
    for k, v in over.items():
        setattr(a, k, v)
    return a


def test_false_string_closing_does_not_block_quit():
    a = _app(_closing="false")
    a._quit()
    assert a._stop_event.is_set() and a._closing is True
    b = _app(_closing=True)
    b._quit()
    assert not b._stop_event.is_set()


def test_garbage_stop_result_does_not_crash_quit_or_skip_tray():
    stopped = []
    tray = type("T", (), {"stop": lambda s: stopped.append(1)})()
    a = _app(_stop_result="garbage", _tray=tray)
    a._quit()
    assert stopped == [1]
    assert isinstance(a._stop_result, dict)


def test_garbage_threads_labels_source_do_not_crash_or_ride():
    a = _app(_boot_thread={"x": 1}, _stop_thread="junk",
             _labels={"stop": {"secret": 1}}, _stop_event="junk")
    a._quit(source={"secret": "s3cr3t"})
    assert a._stop_source == "button"
    assert "s3cr3t" not in repr(a._stop_source)


def test_describe_stop_garbage_never_echoes_or_fakes():
    assert _describe_stop("x") == "服务本来未运行"
    out = _describe_stop({"stopped": "false", "forced": "false",
                          "elapsed": {"secret": 1}})
    assert "secret" not in out and "强杀" not in out
    out = _describe_stop({"stopped": True, "graceful": "false",
                          "elapsed": float("inf")})
    assert "优雅停止" not in out and "inf" not in out


def test_native_quitting_only_true_allows_close():
    n = NativeWindow.__new__(NativeWindow)
    n._window = None
    n._on_visibility = None
    n._visible = True
    for bad in ("false", {"x": 1}, 1, None):
        n._quitting = bad
        assert n._on_closing() is False
    n._quitting = True
    assert n._on_closing() is True


def test_tray_float_or_garbage_menu_id_never_quits():
    acts = []
    t = SystemTray.__new__(SystemTray)
    t._menu_lock = threading.Lock()
    t._menu_items = MENU_ITEMS
    t._on_action = acts.append
    quit_id = [i for i, a, _l in MENU_ITEMS if a == "quit"][0]
    for bad in (float(quit_id), True, str(quit_id), None, {"x": 1}):
        t.handle_command(bad)
    assert acts == []
    t.handle_command(quit_id)
    assert acts == ["quit"]


def test_tray_tampered_items_and_stop_do_not_crash():
    acts = []
    t = SystemTray.__new__(SystemTray)
    t._menu_lock = threading.Lock()
    quit_id = [i for i, a, _l in MENU_ITEMS if a == "quit"][0]
    t._menu_items = [("bad",), (quit_id, {"secret": 1}, "x"),
                     (float(quit_id), "quit", "x")]
    t._on_action = acts.append
    t.handle_command(quit_id)
    assert acts == []
    t._running = "false"
    t._hwnd = {"secret": 1}
    t._w32 = "junk"
    t._thread = {"x": 1}
    t.stop()
    assert t._running is False and t._thread is None
