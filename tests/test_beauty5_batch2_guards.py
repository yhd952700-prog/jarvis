"""第五轮美化批2守卫：Hughes截图两件——顶栏+键与同排等高、通知面板收窄。"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INDEX=(ROOT/"ui2-clean/index.html").read_text(encoding="utf-8")
def test_topbar_plus_aligned():
    assert ".ph-head .create-plus{height:40px;min-height:40px" in INDEX
    assert ".ph-head .create-plus{width:40px;flex:none}" in INDEX
    assert "background:var(--amber);color:var(--on-accent);font-size:var(--fs-18)" in INDEX
def test_notify_panel_compact():
    assert "width:min(224px,calc(100vw - 28px));box-sizing:border-box;max-height:min(480px,72vh)" in INDEX  # beauty5批23三弹层统一224
    assert ".jc-nempty{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:var(--sp-1);min-height:56px" in INDEX
    assert "body .jc-npanel .hd button{min-width:var(--sp-10);height:var(--sp-10);min-height:var(--sp-10)" in INDEX  # beauty5批24头键40=sp-10
    assert "width:min(var(--win-md),calc(100vw - 28px))" not in INDEX
