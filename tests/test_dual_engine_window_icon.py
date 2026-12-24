"""Window-icon judgement sole authority is the TS core
(dual258 A): src/desktop/window_icon.py judges through
sidecar/src/window-icon-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import base64
from pathlib import Path

import pytest

import src.dual_engine.window_icon_judgement as contract
from src.desktop import window_icon


def test_icon_root_and_fallback_priority(tmp_path, monkeypatch):
    monkeypatch.setattr(window_icon, "app_root", lambda: tmp_path / "app")
    fallback = tmp_path / "src/desktop/assets/xiaotie.ico"
    fallback.parent.mkdir(parents=True)
    fallback.write_bytes(b"x")
    assert window_icon.mascot_icon_path(tmp_path) == fallback
    primary = tmp_path / "assets/jarvis.ico"
    primary.parent.mkdir(parents=True)
    primary.write_bytes(b"x")
    assert window_icon.mascot_icon_path(tmp_path) == primary
    # app_root beats cwd; root=None skips only the root base.
    app_icon = tmp_path / "app/packaging/assets/jarvis-app.ico"
    app_icon.parent.mkdir(parents=True)
    app_icon.write_bytes(b"x")
    monkeypatch.chdir(tmp_path)
    assert window_icon.mascot_icon_path(None) == app_icon


def test_png_and_data_uri(tmp_path, monkeypatch):
    png = tmp_path / "src/desktop/assets/jarvis-soft-companion.png"
    png.parent.mkdir(parents=True)
    png.write_bytes(b"\x89PNGdata")
    monkeypatch.setattr(window_icon, "app_root", lambda: tmp_path)
    monkeypatch.chdir(tmp_path)
    assert window_icon.mascot_png_path(None) == png
    window_icon.mascot_data_uri.cache_clear()
    try:
        uri = window_icon.mascot_data_uri()
        assert uri == "data:image/png;base64," + base64.b64encode(
            b"\x89PNGdata").decode("ascii")
    finally:
        window_icon.mascot_data_uri.cache_clear()


def test_apply_fallbacks(monkeypatch):
    icon = Path("icon.ico")
    png = Path("mascot.png")
    monkeypatch.setattr(window_icon, "mascot_icon_path", lambda: icon)
    monkeypatch.setattr(window_icon, "mascot_png_path", lambda: png)

    class Root:
        def iconbitmap(self, default=None):
            raise RuntimeError("no ico")

        def iconphoto(self, *args):
            self.photo = args

    import sys
    import types
    fake_tk = types.SimpleNamespace(
        PhotoImage=lambda file=None: ("img", file))
    monkeypatch.setitem(sys.modules, "tkinter", fake_tk)
    root = Root()
    assert window_icon.apply_window_icon(root) is True
    assert root.photo == (True, ("img", "mascot.png"))
    assert root._jarvis_mascot_icon == ("img", "mascot.png")
    monkeypatch.setattr(window_icon, "mascot_icon_path", lambda: None)
    monkeypatch.setattr(window_icon, "mascot_png_path", lambda: None)
    assert window_icon.apply_window_icon(Root()) is False


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        window_icon.mascot_icon_path(tmp_path)
    with pytest.raises(contract.SidecarUnavailableError):
        window_icon.mascot_png_path(tmp_path)
    window_icon.mascot_data_uri.cache_clear()
    with pytest.raises(contract.SidecarUnavailableError):
        window_icon.mascot_data_uri()
    window_icon.mascot_data_uri.cache_clear()
    with pytest.raises(contract.SidecarUnavailableError):
        window_icon.apply_window_icon(object())
