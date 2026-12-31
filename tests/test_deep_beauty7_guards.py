"""深层窗口美化第七批守卫（台账 94/96/99/100/101/103/104/105/
106/107，2026-12-24）。

分屏键等高圆角与原型词清零、证据空态结构化与命名统一、主菜单
行44图标线宽统一、空间选中态、员工菜单弹层规格与危险色、手机
菜单行图标、表情格/分类44与 Esc/点外关闭、提及行44与诚实空态、
附件 chip 与删除键44、手机工具条贴气泡不裁切。live 原后端调用
不变，不删功能，不改定版三区四入口与右区六键。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
SPLIT = (WB / "split-print-island.tsx").read_text(encoding="utf-8")
EVIDENCE = (WB / "evidence-island.tsx").read_text(encoding="utf-8")
MENUS = (WB / "menus-island.tsx").read_text(encoding="utf-8")
MOBILE = (WB / "mobile-island.tsx").read_text(encoding="utf-8")
COMPOSER = (WB / "composer-island.tsx").read_text(encoding="utf-8")
ISLANDS = (WB / "islands.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_split_and_evidence():
    # 94 键等高44圆角12、原型词清零、Esc 关闭、结构化空态
    assert ".jc-sp .chip{min-height:var(--ctl)" in CSS
    assert "border-radius:var(--rd-pill);padding:0 var(--sp-3)" in CSS  # beauty6-b5: chip one shape
    assert "原型模式" not in SPLIT
    assert "未连接后端：连接后从后端读取，不显示假数据。" in SPLIT
    assert 'e.key === "Escape") bridge.onClose()' in SPLIT
    assert 'className="jc-empty-line">至少要有两位员工' in SPLIT
    # 96 空态结构化、命名统一结论证据、未连接诚实
    assert ".jc-ev-empty-state{border:1px dashed var(--line)" in CSS
    assert EVIDENCE.count('className="jc-ev-empty-state"') == 5
    assert "证据链" not in EVIDENCE and "证据账本" not in EVIDENCE
    assert 'title="证据暂时读不到"' in EVIDENCE  # ci55 honest title current
    assert "现在没有假证据" in EVIDENCE  # ci55 honest wording current
    # Esc 后手机电脑键可重开（comp-open 与 __compClosed 不脱钩）
    assert "window.__compClosed=false;var ph=document.getElementById('phComp')" in INDEX


def test_menus_and_space():
    # 99 行44、四项图标线宽统一锁定
    assert "#menuPop .nav button{min-height:var(--ctl)}" in CSS
    assert "stroke-width:1.9;flex:none" in CSS
    # 100 高44与选中态（未定义变量清零由设计令牌守卫覆盖）
    assert ".jc-space-item.on{font-weight:var(--fw-med)}" in CSS
    assert ".jc-space-item:focus-visible" in CSS
    assert "var(--card)" not in CSS and "var(--muted)" not in CSS
    # 101 弹层圆角16、员工命名、危险项危险色与 hover
    assert ".jc-menu{border-radius:var(--rd-16)}" in CSS
    assert ".jc-menu button.danger:hover{background:var(--err-tint-08)}" in CSS
    assert "归档" in MENUS and "删除" in MENUS  # ci55 short menu labels
    assert 'className="danger"' in MENUS
    # 103 手机菜单行图标与创建员工文案、行44
    assert '<NavIcon view={view === "work-tasks" ? "work" : view} />{label}' in MOBILE
    assert 'aria-label="创建员工"' in MOBILE
    assert ".ph-sheet .nav button{min-height:var(--ctl)}" in CSS


def test_emoji_mention_attach_acts():
    # 104 格/分类44、Esc/点外关闭、手机面板宽收敛
    assert ".msg-emoji-panel .msg-emoji-grid button{height:var(--ctl)}" in CSS
    assert ".msg-emoji-panel .msg-emoji-tabs button{min-width:var(--ctl);height:var(--ctl)}" in CSS
    assert 't.closest(".msg-acts")' in ISLANDS
    assert "body.mobile .msg-emoji-panel{width:min(var(--win-md),calc(100vw - 32px))}" in CSS
    # 105 行44、弹层规格、无命中诚实空态
    assert ".jc-mention button{min-height:var(--ctl)" in CSS
    assert ".jc-mention{border-radius:var(--rd-16)" in CSS
    assert "没有找到员工，先创建员工或换个名字" in COMPOSER
    # 106 chip44、删除键44、--bg 已清零
    assert ".attach-chips span{display:inline-flex" in CSS
    assert ".attach-chips span button{width:var(--ctl);height:var(--ctl)" in CSS
    assert "var(--bg)" not in CSS
    # 107 手机触控44与贴气泡不裁切、桌面规格不回退
    assert "body.mobile .msg-acts button{min-width:var(--ctl);height:var(--ctl)}" in CSS
    assert "body.mobile .msg.me .msg-acts{right:0" in CSS
    assert ".msg-acts button{min-width:var(--ctl);height:var(--ctl)" in CSS  # beauty5批25死28规则删, 有效ctl44
    for key in ("暂停", "停止", "接管", "成果", "日志", "刷新"):
        assert key in INDEX
