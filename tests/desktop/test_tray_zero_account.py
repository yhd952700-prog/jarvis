"""托盘零账号定版：本机会话自取令牌、无"未登录"文案、白蛋图标优先。

Hughes 实机反馈：关窗后托盘图标悬停"Jarvis 未登录，任务状态不可见"，
且任务栏顶着机器人旧图标。根因：托盘令牌只认旧免密/前端回传，ui2
零账号会话不回传且 access 令牌 15 分钟过期；图标解析数据目录优先于
包内白蛋，旧图标残留永远覆盖。
"""

from __future__ import annotations

import queue
import time
from pathlib import Path

from src.desktop import desktop_shortcut, tray, tray_icons, tray_state, window_icon
from src.desktop.app import WINDOW_NATIVE, DesktopApp


class _FakeService:
    def __init__(self, *, running: bool = True) -> None:
        self._running = running
        self.last_error = None
        self.base_url = "http://127.0.0.1:18080"

    def is_running(self) -> bool:
        return self._running


class _FakeTray:
    def __init__(self) -> None:
        self.states: list[str] = []
        self.tooltips: list[str] = []
        self.disabled: set[str] = set()
        self.labels: dict[str, str] = {}
        self.notes: list[tuple[str, str]] = []

    def set_state(self, state: str) -> None:
        self.states.append(state)

    def set_tooltip(self, text: str) -> None:
        self.tooltips.append(text)

    def set_disabled_actions(self, actions) -> None:
        self.disabled = set(actions or ())

    def set_action_label(self, action: str, label: str) -> None:
        self.labels[action] = label

    def notify(self, title: str, message: str, *, warning: bool = False) -> None:
        self.notes.append((title, message))


def _bare_app(**overrides) -> DesktopApp:
    app = DesktopApp.__new__(DesktopApp)
    app._tray = _FakeTray()
    app._closing = False
    app.service = _FakeService()
    app.window_mode = WINDOW_NATIVE
    app._boot_pending = False
    app._stopping = False
    app._stop_result = None
    app._last_health_ok = True
    app._paused = False
    app._auto_login = None
    app._auth_lock = None
    app._token = ""
    app._token_expires = 0.0
    app._local_token_retry_at = 0.0
    app._hide_notified = False
    app._tray_snapshot = None
    app._pause_thread = None
    app._native = None
    app._root = None
    app.events = queue.Queue()
    for key, value in overrides.items():
        setattr(app, key, value)
    return app


# ---------------------------------------------------------------------- #
# 本机会话令牌
# ---------------------------------------------------------------------- #
def test_fetch_local_session_token_parses_access_token(monkeypatch) -> None:
    seen = {}

    def fake_request(base, path, token, *, method="GET", timeout=2.0, payload=None):
        seen.update(base=base, path=path, method=method, payload=payload)
        return 200, {"access_token": "tok-1", "expires_at": 123456.0}

    monkeypatch.setattr(tray_state, "_request_json", fake_request)
    token, expires = tray_state.fetch_local_session_token("http://127.0.0.1:18080")
    assert (token, expires) == ("tok-1", 123456.0)
    assert seen["path"] == "/v1/auth/local-session"
    assert seen["method"] == "POST"
    assert seen["payload"] == {"client": "desktop"}


def test_fetch_local_session_token_failure_is_empty(monkeypatch) -> None:
    monkeypatch.setattr(
        tray_state, "_request_json", lambda *a, **k: (403, None)
    )
    assert tray_state.fetch_local_session_token("http://127.0.0.1:1") == ("", 0.0)


def test_tray_token_acquires_local_session_when_empty(monkeypatch) -> None:
    app = _bare_app()
    monkeypatch.setattr(
        tray_state,
        "fetch_local_session_token",
        lambda base: ("fresh", time.time() + 900),
    )
    assert app._tray_token() == "fresh"
    assert app._get_token() == "fresh"


def test_tray_token_reuses_valid_and_refreshes_expiring(monkeypatch) -> None:
    app = _bare_app(_token="old", _token_expires=time.time() + 900)
    calls = []
    monkeypatch.setattr(
        tray_state,
        "fetch_local_session_token",
        lambda base: calls.append(base) or ("new", time.time() + 900),
    )
    assert app._tray_token() == "old"
    assert calls == []
    app._token_expires = time.time() + 30  # 将过期：提前重取
    assert app._tray_token() == "new"
    assert len(calls) == 1


def test_tray_token_failure_throttles_retry(monkeypatch) -> None:
    app = _bare_app()
    calls = []
    monkeypatch.setattr(
        tray_state,
        "fetch_local_session_token",
        lambda base: calls.append(base) or ("", 0.0),
    )
    assert app._tray_token() == ""
    assert app._tray_token() == ""
    assert len(calls) == 1  # 30 秒节流内不重复打网关


# ---------------------------------------------------------------------- #
# 文案与菜单
# ---------------------------------------------------------------------- #
def test_tooltip_never_says_logged_out() -> None:
    app = _bare_app()
    app._tray_snapshot = {"authenticated": False, "error": None}
    text = app._tooltip_text()
    assert "未登录" not in text
    assert "任务状态读取中" in text
    app._tray_snapshot = {"authenticated": False, "error": "读取任务状态失败"}
    text = app._tooltip_text()
    assert "未登录" not in text
    assert "任务状态暂时不可见" in text


def test_tray_menu_has_no_login_items_but_has_quit() -> None:
    for include_browser in (False, True):
        actions = [a for _id, a, _label in tray.menu_items_for(include_browser=include_browser)]
        assert tray.ACTION_LOGOUT not in actions
        assert tray.ACTION_CLEAR_AUTO_LOGIN not in actions
        assert tray.ACTION_QUIT in actions
        assert tray.ACTION_STOP_SERVICE in actions
        assert tray.ACTION_OPEN_CONSOLE in actions
        assert tray.ACTION_TOGGLE_PAUSE_EMPLOYEES in actions
    labels = [label for _id, _a, label in tray.MENU_ITEMS]
    assert not any("登录" in label or "免密" in label for label in labels)


def test_hide_to_tray_notifies_once() -> None:
    app = _bare_app()
    app._notify_hidden_to_tray()
    app._notify_hidden_to_tray()
    assert len(app._tray.notes) == 1
    title, body = app._tray.notes[0]
    assert "最小化到托盘" in title
    assert "退出" in body


def test_hide_notify_suppressed_during_boot() -> None:
    app = _bare_app(_boot_pending=True)
    app._notify_hidden_to_tray()
    assert app._tray.notes == []


# ---------------------------------------------------------------------- #
# 图标：白蛋优先，旧残留不覆盖
# ---------------------------------------------------------------------- #
def test_tray_icon_packaged_beats_stale_data_dir(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv(tray_icons.ICON_DIR_ENV, raising=False)
    stale = tmp_path / "desktop" / "tray-icons"
    stale.mkdir(parents=True)
    (stale / "idle.ico").write_bytes(b"old-robot")
    resolved = tray_icons.asset_for("idle", tmp_path)
    assert resolved is not None
    assert resolved.parent.name == "tray"  # 包内 assets/tray
    assert resolved.read_bytes() != b"old-robot"


def test_window_icon_fallback_finds_packaged_mascot(tmp_path: Path) -> None:
    # 安装根缺 assets/jarvis.ico 时退到随包白蛋，不露 pythonw 机器人图标。
    icon_dir = tmp_path / "src" / "desktop" / "assets"
    icon_dir.mkdir(parents=True)
    # ci40: corrupt ICO bytes are skipped by the fallback
    # chain (icon-check-c); fixture must be a valid ICO.
    valid_ico = (Path(window_icon.__file__).resolve().parent
                 / "assets" / "xiaotie.ico").read_bytes()
    (icon_dir / "xiaotie.ico").write_bytes(valid_ico)
    assert window_icon.mascot_icon_path(tmp_path) == icon_dir / "xiaotie.ico"
    # assets/jarvis.ico 在位时仍优先它。
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "jarvis.ico").write_bytes(valid_ico)
    assert window_icon.mascot_icon_path(tmp_path) == tmp_path / "assets" / "jarvis.ico"


def test_packaged_tray_icons_exist_for_all_states() -> None:
    base = Path(tray_icons.__file__).resolve().parent / "assets" / "tray"
    for state in tray_icons.STATES:
        assert (base / f"{state}.ico").is_file(), state


# ---------------------------------------------------------------------- #
# 桌面快捷方式刷新旧图标
# ---------------------------------------------------------------------- #
def test_shortcut_refresh_updates_existing_ours(tmp_path: Path, monkeypatch) -> None:
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    (desktop / desktop_shortcut.SHORTCUT_FILENAME).write_bytes(b"old-lnk")
    root = tmp_path / "app"
    root.mkdir()
    (root / desktop_shortcut.TARGET_BAT).write_text("@echo off", encoding="utf-8")
    monkeypatch.setattr(desktop_shortcut, "_is_windows", lambda: True)
    seen = {}

    def runner(script, target, shortcut, icon, working_dir):
        seen.update(script=script, target=target, icon=icon)
        return "saved", None

    result = desktop_shortcut.ensure_desktop_shortcut(
        root, desktop=desktop, runner=runner
    )
    assert result["status"] == "updated"
    assert "IconLocation" in seen["script"]


def test_shortcut_foreign_same_name_untouched(tmp_path: Path, monkeypatch) -> None:
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    (desktop / desktop_shortcut.SHORTCUT_FILENAME).write_bytes(b"foreign-lnk")
    root = tmp_path / "app"
    root.mkdir()
    (root / desktop_shortcut.TARGET_BAT).write_text("@echo off", encoding="utf-8")
    monkeypatch.setattr(desktop_shortcut, "_is_windows", lambda: True)
    result = desktop_shortcut.ensure_desktop_shortcut(
        root, desktop=desktop, runner=lambda *a: ("foreign", None)
    )
    assert result["status"] == "already_exists"
