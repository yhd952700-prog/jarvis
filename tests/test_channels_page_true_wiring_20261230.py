"""Chat-channels page true wiring (Hughes 2026-12-30 11:40 five pages):
the bottom menu already lists 聊天渠道 but no island existed. The page
must call the real /v1/channels authority (list/enable/disable=pause/
whitelist), label unconnected honestly, and state the reply rules
(visible to Hughes, auto-reply by rules, beyond rules hold+ask,
pausable). No hard-coded rows, no pinned counts."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def test_channels_island_calls_real_backend():
    src = (WB / "channels-island.tsx").read_text(encoding="utf-8")
    for frag in ["/v1/channels", "/enable", "/disable", "/whitelist",
                 "/whitelist/remove", "mountChannelsIsland", "未连接后端",
                 "超规则", "暂停"]:
        assert frag in src, frag
    assert "样例" not in src


def test_channels_exports_and_menu():
    menus = (WB / "menus-island.tsx").read_text(encoding="utf-8")
    assert '"channels", "聊天渠道"' in menus
    for f in ["secondary-chunk.tsx", "secondary-loader.ts", "entry.ts"]:
        assert "mountChannelsIsland" in (WB / f).read_text(encoding="utf-8"), f


def test_five_pages_doc_channels_true():
    doc = (ROOT / "docs/FIVE-PAGES-20261230.md").read_text(encoding="utf-8")
    assert "聊天岛真接" in doc
