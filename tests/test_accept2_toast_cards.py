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
    # 清理版等强重定向：旧 toastPlace() 动态抬升与 bottom:84px 基线+
    # 后置覆盖双规则已收敛为单条顶部锚定规则，结构上不压 composer/
    # 底部按钮/弹窗脚。钉死：.toast 规则恰好两条（基线+手机限宽）、
    # 基线 top:18px/bottom:auto、全文件无 bottom:84px 复活。
    assert SRC.count(".toast{") == 2
    assert ".toast{position:fixed;left:50%;top:18px;bottom:auto" in SRC
    assert ";bottom:84px" not in SRC.split(".toast{",1)[1].split("}",1)[0]
    assert "body.mobile .toast{max-width:min(402px" in SRC
    # 点穿保留：pointer-events:none!important，JS 不得改回 auto
    assert "pointer-events:none!important;transition:opacity" in SRC
    assert 'el.style.pointerEvents="auto"' not in SRC
    # 停留封顶：固定 2600ms（旧口径封顶 6s 内），toast() 本体逐字钉
    assert ('function toast(t){const el=$("#toast");el.textContent=t;'
            'el.classList.add("on");clearTimeout(el._t);'
            'el._t=setTimeout(()=>el.classList.remove("on"),2600)}') in SRC


def test_clickable_cards_press_and_focus():
    # 等强重定向（清理版入口）：旧 tap-card/app-card/stage-emp 类不存在，
    # 现行真可点面 = button/summary/comp screen（委托 toggle 展开）+
    # bot/node/chip/space-item 行钮；按压态+焦点环+禁用光标同口径锁。
    assert "button:not(:disabled),summary,.comp .screen{cursor:pointer}" in SRC
    assert ".bot:not(:disabled):active,.node:not(:disabled):active" in SRC
    assert ".chip:not(:disabled):active" in SRC
    assert ".space-item:not(:disabled):active,.comp .screen:active{background:var(--surface-selected)}" in SRC
    assert ".comp .screen:focus-visible{outline:2px solid var(--focus-ring)" in SRC
    assert "button:focus-visible" in SRC and "[tabindex]:focus-visible" in SRC
    # comp screen 键盘可达（Enter/空格 toggle 展开），非假可点
    assert 'class="screen" tabindex="0" role="button" aria-label="展开或收起电脑区"' in SRC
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
