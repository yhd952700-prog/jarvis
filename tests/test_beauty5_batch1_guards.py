"""第五轮美化批1守卫：未连接态连接入口不得压扁裁切（before实拍缺陷）。"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
FOUNDATION=(ROOT/"ui2-clean/foundation.inline.js").read_text(encoding="utf-8")
def test_connect_local_entry_not_clipped():
    assert ".jc-connect-local{" in INDEX and "min-height:var(--ctl-sm)" in INDEX and "line-height:var(--lh-snug)" in INDEX  # beauty5批24: 32->ctl-sm36/lh-snug, 不压扁更强
    for src in (INDEX,FOUNDATION):
        assert "padding:var(--sp-1) var(--sp-2);min-height:var(--sp-8)" in src
