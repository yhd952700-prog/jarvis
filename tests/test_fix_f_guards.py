"""Fix batch F guards (34-item 18,19,20, 2026-12-26).

18: no provider pre-selected; Hughes chooses first.
19: subscription login is one entry; provider choice, login,
status and disconnect all inside it; no dead brand wall outside.
20: simple path first, advanced after, unconnected copy not
repeated card after card.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSX = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
    encoding="utf-8")
PANEL = TSX[TSX.find("function ConnectPanel"):]


def test_18_no_default_provider():
    assert 'type: ""' in PANEL
    assert "providerTypes[0]" not in PANEL
    assert "请选择供应商" in PANEL
    # discover/connect gated until Hughes chooses
    assert "disabled={busy || !key.type}" in PANEL


def test_19_subscription_login_single_entry():
    assert "订阅登录" in PANEL
    assert "订阅连接" not in PANEL
    # brand choices live inside the opened entry, not outside
    entry = PANEL[PANEL.find("jc-connect-sub"):]
    assert "subOpen" in entry
    assert entry.find("subOpen") < entry.find("sub-grid")
    # status + disconnect inside the entry
    assert "刷新/断开在下方供应商卡" in entry  # ci16 b20: disconnect in provider card
    assert "断开订阅" in TSX
    assert "subscription_oauth" in entry
    assert "还没有已登录的订阅" in entry


def test_20_simple_first_no_repeated_unconnected():
    assert PANEL.find("用 API Key 连接") < PANEL.find("订阅登录")
    assert PANEL.find("订阅登录") < PANEL.find("ModelExtraCard snap")
    # old repeated unconnected sentences gone
    assert "先用上方 API Key 连接" not in PANEL
    assert "不显示假数据" not in PANEL
    en = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                    .read_text(encoding="utf-8"))
    for key in ("订阅登录", "请选择供应商（自己选）", "断开订阅"):
        assert key in en, key
