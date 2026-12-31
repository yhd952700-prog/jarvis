"""Beauty6 b18: settings item-by-item vs backend.

Backend account settings (src/gateway/a2a.py SettingsBody):
language / timezone / daily_digest_enabled / cost_routing_enabled /
theme. Timezone already syncs; theme+language must sync too (system
theme clears the backend manual theme), digest+cost-routing must be
real-state switches in their logical groups (not blind toggles in
the ops card), idle-lock timeout (PUT /v1/me/session/idle-lock/settings)
must be visible/settable in permissions, and the boot-mode select
must read back the saved value instead of always showing on.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
BACKEND = (ROOT / "src/gateway/a2a.py").read_text(encoding="utf-8")


def test_b18_boot_mode_reads_back():
    assert "bootMode:" in HOST and "jarvis-boot-mode" in HOST
    assert "开机动画已保存" in HOST


def test_b18_theme_lang_sync_backend():
    for field in ("language", "theme", "daily_digest_enabled",
                  "cost_routing_enabled"):
        assert field in BACKEND, field
    # Host syncs theme/language to backend when live; system theme
    # clears backend manual theme (null), language maps zh-CN->zh.
    assert "updateAccountSettings" in HOST
    assert 'theme:value==="system"?null:value' in HOST
    assert 'language:value==="en"?"en":"zh"' in HOST


def test_b18_digest_cost_real_state_one_place():
    # Real-state switches in logical groups; blind ops-card toggles gone.
    assert "每日摘要" in SETTINGS and "花费去向" in SETTINGS  # b41 plain-words rename
    assert "digest-toggle" not in SETTINGS
    assert "cost-routing-toggle" not in SETTINGS
    assert "acctSet" in HOST and "daily_digest_enabled" in HOST
    assert "cost_routing_enabled" in HOST
    # Digest in notify card, cost routing (花费去向) in usage group.
    assert SETTINGS.index("每日摘要") < SETTINGS.index('Fold id="advanced"')
    usage = SETTINGS.split('snap.cur === "usage"')[1]
    assert "花费去向" in usage and "jarvis-cost-routing" in usage


def test_b18_idle_lock_visible_in_perm():
    assert "离席锁" in SETTINGS
    perm = SETTINGS.split('snap.cur === "perm"')[1].split(
        'snap.cur === "vault"')[0]
    assert "离席锁" in perm
    assert "idle-lock/settings" in INDEX
    assert "idleLock" in HOST
