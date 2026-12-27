"""Frontend suggestion D: optional dark theme + English i18n contract.

Dark is opt-in (default light form unchanged); i18next is the sole i18n
core with the en dictionary as its resource. Static contract checks:
wiring present, old "not connected" surfaces deleted, dictionary covers
the extracted UI string set with no empty translations.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
I18N = (ROOT / "frontend/src/workbench/i18n.ts").read_text(encoding="utf-8")
ENTRY = (ROOT / "frontend/src/workbench/entry.ts").read_text(encoding="utf-8")
PKG = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))


def test_dark_theme_optional_default_light():
    # b84定版 supersedes default-light: default follows system.
    assert 'html[data-theme="dark"]' in HOST
    assert "color-scheme:dark" in HOST
    assert '_t==="dark"||((_t==="system"||!_t)&&_mq.matches)' in HOST
    assert '<option value="system">跟随系统</option>' in SETTINGS
    assert 'value={p.theme || "system"}' in SETTINGS
    assert 'onPref("jarvis-theme"' in SETTINGS
    assert "深色外观未接通" not in SETTINGS
    assert "暂不可切换" not in SETTINGS


def test_english_i18n_i18next_sole_core():
    assert PKG["dependencies"]["i18next"] == "26.3.4"
    assert 'from "i18next"' in I18N
    assert "initI18n()" in ENTRY
    assert 'onPref("jarvis-lang"' in SETTINGS
    assert '<option value="en">English</option>' in SETTINGS
    assert "English · 未接通" not in SETTINGS
    # User content areas are never translated.
    assert ".ic-msg" in I18N and "data-no-i18n" in I18N


def test_en_dictionary_coverage():
    en = json.loads(
        (ROOT / "frontend/src/workbench/locales/en.json").read_text(
            encoding="utf-8"))
    assert len(en) >= 3000
    assert all(isinstance(v, str) and v.strip() for v in en.values())
    for key in ("设置", "员工", "删除", "取消", "连接应用", "组织架构"):
        assert key in en, key
