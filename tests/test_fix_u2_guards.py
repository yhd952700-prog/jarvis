"""Fix batch U2 guards (botchat 14,15).

14 mobile computer drawer is a complete full-height sheet: fixed
  inset sheet with its own scroll, never a 46dvh in-flow block
  truncating over the message stream / input row; closing the
  sheet clears the comp-open state so the header key reopens it.
15 mobile chat header does not squeeze name/status: status only
  (K3), computer/profile keys compact with aria labels, name keeps
  a minimum share and truncates with ellipsis instead of pushing
  the keys off.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/src/workbench"
MOBILE = (SRC / "mobile-island.tsx").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
EN = json.loads((SRC / "locales/en.json").read_text(encoding="utf-8"))


def test_u2_computer_drawer_full_height_sheet():
    # no more half-height in-flow block
    assert "max-height:46dvh" not in HOST
    # complete sheet: fixed, full height, own scroll, safe area
    assert "body.mobile.comp-open #phComp{position:fixed;inset:0" in HOST
    assert "overscroll-behavior:contain" in HOST
    assert "env(safe-area-inset-bottom)" in HOST.split(
        "body.mobile.comp-open #phComp")[1][:400]


def test_u2_close_clears_comp_open_state():
    # jcCloseComp must drop comp-open, else the header 电脑 key
    # toggles a stale state and the sheet will not reopen
    close = HOST.split("function jcCloseComp()")[1][:300]
    assert "classList.remove('comp-open')" in close


def test_u2_mobile_header_not_squeezed():
    # compact keys with accessible names, visible label kept short
    assert 'aria-label="电脑"' in MOBILE
    assert 'aria-label="员工资料"' in MOBILE
    assert "ph-head-key" in MOBILE
    assert ".ph-chat-top .ph-head-key{flex:none" in HOST
    # name keeps room: who block min share, keys never shrink it away
    assert ".ph-chat-who{flex:1;min-width:0}" in HOST
    assert "电脑" in EN and "员工资料" in EN
