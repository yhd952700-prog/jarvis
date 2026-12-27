"""beauty6-b50 guards: multi-window preference storage sync.

Defect (b49 residual, 30类#26 多窗口 + 深色/英文/设置): theme/language/
date-format/timezone/boot-mode changed in one window never reached another
open window until reload, so two windows showed different theme/language
and the stale settings page could re-save its old value over the new one.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")


def _sync_fn():
    start = HOST.index("function jcPrefStorageSync")
    end = HOST.index('JarvisClean.on(window,"storage",jcPrefStorageSync)', start)
    return HOST[start:end]


def test_pref_sync_listener_registered():
    assert "function jcPrefStorageSync" in HOST
    assert 'JarvisClean.on(window,"storage",jcPrefStorageSync)' in HOST


def test_pref_sync_covers_theme_and_language():
    fn = _sync_fn()
    assert '"jarvis-theme"' in fn and "applyTheme(v)" in fn
    assert '"jarvis-lang"' in fn and "JarvisI18n.setLanguage" in fn
    assert "document.documentElement.lang" in fn


def test_pref_sync_covers_display_prefs_and_rerenders_settings():
    fn = _sync_fn()
    for key in ("jarvis-datefmt", "jarvis-tz", "jarvis-boot-mode"):
        assert key in fn
    assert "renderSettings" in fn


def test_pref_sync_validates_values_and_never_echoes():
    fn = _sync_fn()
    # garbage values from another writer must not flip theme/language
    assert '"dark"' in fn and '"system"' in fn and '"en"' in fn
    # receiving window must not toast, write localStorage back, or push to
    # the backend (the originating window already did) — no ping-pong
    assert "toast(" not in fn
    assert "localStorage.setItem" not in fn
    assert "updateAccountSettings" not in fn
