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
    assert "pointer-events:none" in SRC
    assert 'el.style.pointerEvents="auto"' not in SRC
    assert ".toast{position:fixed;left:50%;bottom:84px" not in SRC
    assert ".toast{z-index:200 !important;bottom:auto;top:18px}" not in SRC
    assert "max-width:min(var(--win-md),calc(100vw - 32px))" in SRC
    assert "body.mobile .toast{max-width:min(var(--win-sm),calc(100vw - 32px))}" in SRC
    # 弹窗打开时 toast 移到底部避开弹窗内容（美化层批准形态）
    assert "body:has(.scrim.on) .toast{top:auto;bottom:18px" in SRC
    assert "-webkit-line-clamp:4" in SRC
    assert 'id="toast" role="status" aria-live="polite"' in SRC


def test_toast_avoids_bottom_controls_dynamically():
    # ci23 exact re-lock: b83 toast rules added (bottom:96px/top:auto)
    # on top of the top-anchored base; count pinned at five, no sixth.
    # 基线 top:18px/bottom:auto、全文件无 bottom:84px 复活。
    assert SRC.count(".toast{") == 6  # +b83 bottom/inflow, beauty6 #toast override
    assert "html[lang] body #toast.toast{top:auto;bottom:calc(var(--sp-8))}" in SRC
    assert ".toast{bottom:96px;max-width:calc(100vw - 32px);box-sizing:border-box}" in SRC
    assert ".toast{top:auto}" in SRC
    assert ".toast{position:fixed;left:50%;top:calc(var(--ctl-lg) + var(--sp-8));bottom:auto" in SRC
    assert ";bottom:84px" not in SRC.split(".toast{",1)[1].split("}",1)[0]
    assert "body.mobile .toast{max-width:min(var(--win-sm),calc(100vw - 32px))}" in SRC
    # 点穿保留：pointer-events:none，JS 不得改回 auto
    assert "pointer-events:none;transition:opacity" in SRC
    assert 'el.style.pointerEvents="auto"' not in SRC
    # 停留：普通 2600ms、错误类 12000ms（toast_spec error TTL）；
    # 队列上限5、溢出进通知中心不静默丢、同文案 dedupe 计数
    assert 'dup.count++' in SRC
    assert 'jcNotifyToast({title:q.text,level:"info"})' in SRC
    assert 'el.setAttribute("role",bad?"alert":"status")' in SRC
    assert 'bad?12000:2600' in SRC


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
    # 电脑区 screen 迁 computer island（JSX 形态等强断言）
    from pathlib import Path as _P
    _comp = (_P(__file__).resolve().parents[1] /
             "frontend/src/workbench/computer-island.tsx").read_text(
                 encoding="utf-8")
    assert ('<div className="screen" tabIndex={0} role="button" '
            'aria-label="展开或收起电脑区"') in _comp
    assert 'ev.key === "Enter" || ev.key === " "' in _comp
    assert "button:disabled{cursor:not-allowed}" in SRC


def test_app_skill_tool_cards_really_activate():
    # 契约重锁（五家融合第三批片B）：应用/技能/工具卡渲染唯一走
    # apps-island/skills-island，整卡点击开真实详情、内钮不被劫持、
    # 键盘 Enter/空格可达；旧 onclick 模板与 data-act 卡不得回退。
    from pathlib import Path as _P
    root = _P(__file__).resolve().parents[1]
    skills = (root / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    apps = (root / "frontend/src/workbench/apps-island.tsx").read_text(
        encoding="utf-8")
    assert 'className="app-card tap-card"' in skills
    assert 'className="app-card jc-apps-row"' in apps
    assert "bridge.onSkillDetail(k.name)" in skills
    assert "bridge.onToolDetail(t.name)" in skills
    assert "bridge.onAppDetail(row.serviceId)" in apps
    assert 'closest("button,select,input,a")' in skills
    assert 'e.key === "Enter" || e.key === " "' in skills
    assert 'className="chip tap-main"' in skills
    assert "onclick=\"openAppDetail(" not in SRC
    assert "data-sk-act" not in SRC and "data-apps-act" not in SRC


def test_non_clickable_cards_get_no_fake_affordance():
    for fake in (".card{cursor:pointer", ".disc-item{cursor:pointer",
                 ".set-row{cursor:pointer", ".kindcard{cursor:pointer",
                 ".card:active", ".disc-item:active", ".set-row:active"):
        assert fake not in SRC
