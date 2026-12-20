"""PWA install / offline / update single authority (fe-suggest2-c, #11).

Workbox (frontend/src/sw.ts) stays the sole caching authority; this
guards the page-side surface: beforeinstallprompt capture, the global
offline banner, online/offline judgement and SW update detection live
in exactly one host module (JarvisPwa in ui2-clean/index.html). The
pair-sync surface no longer keeps its own offline flag or listeners —
it subscribes to JarvisPwa. Install entry renders in the settings
island (secondary surface, no new top-level entry) from the host
snapshot; non-installable states are explained, never faked.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
COPY = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
SETTINGS = (ROOT / "frontend" / "src" / "workbench"
            / "settings-island.tsx").read_text(encoding="utf-8")
MANIFEST = json.loads((ROOT / "ui2-clean" / "manifest.webmanifest")
                      .read_text(encoding="utf-8"))


def test_single_online_offline_authority():
    # Exactly one read of the browser online flag and one listener
    # pair in the whole author source (islands bundle included).
    assert INDEX.count("navigator.onLine") == 1
    assert INDEX.count('addEventListener("online"') == 1
    assert INDEX.count('addEventListener("offline"') == 1
    assert 'JarvisClean.on(window,"online"' not in INDEX
    assert 'JarvisClean.on(window,"offline"' not in INDEX
    # Pair sync converged: no private offline flag left.
    assert "pairState.offline" not in INDEX
    assert "JarvisPwa.isOnline()" in INDEX
    assert "JarvisPwa.onChange" in INDEX


def test_install_prompt_capture_and_honest_states():
    assert INDEX.count('addEventListener("beforeinstallprompt"') == 1
    assert INDEX.count('addEventListener("appinstalled"') == 1
    assert "e.preventDefault();deferredPrompt=e" in INDEX
    assert "p.userChoice" in INDEX
    # Honest non-installable explanations, no fake install claim.
    for text in ("不是安全上下文", "添加到主屏幕",
                 "浏览器尚未提供安装入口", "不冒充可装",
                 "不支持"):
        assert text in INDEX, text
    # Manifest stays installable-shaped.
    assert MANIFEST["display"] == "standalone"
    assert MANIFEST["start_url"] == "/ui2/"
    sizes = {icon["sizes"] for icon in MANIFEST["icons"]}
    assert {"192x192", "512x512"} <= sizes


def test_offline_banner_and_health_recheck_on_recovery():
    assert 'banner.id="pwaBanner"' in INDEX
    assert "#pwaBanner.on{display:flex}" in INDEX
    assert "当前离线：可继续打开已缓存的工作台外壳" in INDEX
    # Recovery re-checks real backend health via the adapter seam,
    # never trusting the browser online event alone.
    assert "A.healthBar()" in INDEX
    assert "网络已恢复，正在重新核对后端健康" in INDEX
    assert "后端健康核对失败" in INDEX
    assert "不冒充已恢复" in INDEX


def test_sw_update_prompt():
    assert INDEX.count('addEventListener("updatefound"') == 1
    assert 'getRegistration("/ui2/")' in INDEX
    assert "navigator.serviceWorker.controller" in INDEX
    assert "新版本外壳已就绪" in INDEX
    # Registration itself stays the single head point (strip contract).
    reg = ('navigator.serviceWorker.register("/ui2/sw.js",'
           '{scope:"/ui2/"}).catch(function(){})')
    assert INDEX.count(reg) == 1


def test_settings_secondary_surface_wiring():
    assert "function PwaFold" in SETTINGS
    assert 'summary="安装与离线"' in SETTINGS
    assert 'bridge.onPwa("install")' in SETTINGS
    assert 'bridge.onPwa("check")' in SETTINGS
    assert 'bridge.onPwa("reload")' in SETTINGS
    assert "pwa:window.pwaSnapshot?pwaSnapshot():null" in INDEX
    assert "onPwa:function(act){if(window.pwaAction)pwaAction(act)}" in INDEX
    # Runtime copy is the synced twin.
    assert COPY == INDEX


def test_governance_counts_not_increased():
    # Baseline at 82723f8b; this slice adds zero of each.
    assert INDEX.count("innerHTML") == 5
    assert INDEX.count("data-act") == 4
    assert INDEX.count("!important") == 0
    assert SETTINGS.count("innerHTML") == 0
    assert SETTINGS.count("data-act") == 0
    assert SETTINGS.count("!important") == 0
