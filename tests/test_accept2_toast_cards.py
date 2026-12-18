"""accept2 回归:Hughes 2026-12-17 两项。

1) toast 遮挡:旧 bottom:84px 正压输入框/底部按钮,且 JS 把
   pointerEvents 设 auto 与 CSS !important 点穿矛盾。现 toast()
   实测底部控件顶边动态抬升、全程点穿、限宽限高。
2) 卡片点击反应:可点击卡/行/钮 cursor+active 按压+焦点环;
   应用卡整卡=卡内主钮,技能/工具卡整卡开真实说明;
   不可点击卡(.card/.disc-item/.set-row 本体)不加假可点。
桌面/手机同一避让算法各自实测,静态契约在此锁,真机尺寸见截图。
"""
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "ui2-workbench" / "index.html"
SRC = INDEX.read_text(encoding="utf-8")


def test_toast_click_through_and_capped():
    assert "pointer-events:none!important" in SRC
    assert 'el.style.pointerEvents="auto"' not in SRC
    assert ".toast{position:fixed;left:50%;bottom:84px" not in SRC
    assert ".toast{z-index:200 !important;bottom:auto;top:18px}" not in SRC
    assert "max-width:min(560px,calc(100vw - 32px))" in SRC
    assert "body.mobile .toast{max-width:min(402px" in SRC
    assert "-webkit-line-clamp:4" in SRC
    assert 'id="toast" role="status" aria-live="polite"' in SRC


def test_toast_avoids_bottom_controls_dynamically():
    assert "function toastPlace()" in SRC
    for sel in (".composer", ".ph-bottom", ".modebar", ".modal-foot"):
        assert sel in SRC.split("function toastPlace()")[1].split("function toast(")[0]
    assert "toastPlace();el.classList.add(\"on\")" in SRC
    # 长文案延长停留,封顶 6s
    assert "Math.min(6000,2600+" in SRC


def test_clickable_cards_press_and_focus():
    assert "button:not(:disabled),summary,.tap-card,.comp .screen" in SRC
    assert ".app-card.tap-card:active{background:var(--surface-selected)}" in SRC
    assert ".bot:not(:disabled):active" in SRC
    assert ".node:not(:disabled):active,.stage-emp:not(:disabled):active" in SRC
    assert ".tap-card:focus-visible,.comp .screen:focus-visible" in SRC
    assert "button:disabled{cursor:not-allowed}" in SRC


def test_app_skill_tool_cards_really_activate():
    # 契约重锁（fix27 B）：168c6774/69410370 connect-apps 中心后，应用卡整卡
    # 直接 onclick 开详情 + aria-label（title= 已退役）；技能/工具卡同理开
    # 真实详情。tap-card 模板 3→4：应用/自写技能/技能/工具各一份。
    assert 'class="app-card tap-card" title=' not in SRC
    assert 'class="app-card tap-card" tabindex="0" role="button" data-app-id=' in SRC
    assert 'aria-label="${esc(a[1])}，${esc(st.label)}，查看详情"' in SRC
    assert "onclick=\"openAppDetail('" in SRC
    assert 'data-skill-id="${esc(s.name)}" onclick="openSkillDetail(' in SRC
    assert 'data-skill-id="${esc(x[0])}" onclick="openSkillDetail(' in SRC
    assert 'data-tool-id="${esc(x[0])}" onclick="openToolDetail(' in SRC
    assert 'class="chip tap-main"' in SRC
    assert SRC.count('class="app-card tap-card" tabindex="0" role="button"') == 4
    assert "data-toast=" in SRC
    assert 'card.querySelector(".tap-main")' in SRC
    # 内钮/下拉不被整卡劫持
    assert 'e.target.closest("button,a,select,input,label,summary,textarea")' in SRC
    # 键盘 Enter/空格
    assert 't.classList.contains("tap-card")' in SRC


def test_non_clickable_cards_get_no_fake_affordance():
    for fake in (".card{cursor:pointer", ".disc-item{cursor:pointer",
                 ".set-row{cursor:pointer", ".kindcard{cursor:pointer",
                 ".card:active", ".disc-item:active", ".set-row:active"):
        assert fake not in SRC
