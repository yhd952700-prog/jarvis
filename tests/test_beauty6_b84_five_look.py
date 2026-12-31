from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
HS=(ROOT/'ui2-clean/assets/host-settings.js').read_text(encoding='utf-8')
APPS=(ROOT/'frontend/src/workbench/apps-island.tsx').read_text(encoding='utf-8')
SK=(ROOT/'frontend/src/workbench/skills-island.tsx').read_text(encoding='utf-8')
ISL=(ROOT/'frontend/src/workbench/islands.tsx').read_text(encoding='utf-8')
SET=(ROOT/'frontend/src/workbench/settings-island.tsx').read_text(encoding='utf-8')
def block(s): return s.split('/*beauty6-b84*/')[1].split('</style>')[0]
def test_b84_block_both_copies_identical():
    assert '/*beauty6-b84*/' in A and '/*beauty6-b84*/' in B
    assert block(A)==block(B)
def test_theme_default_follows_system():
    # Hughes定版: 未改设置默认跟随系统; 改过(light/dark)尊重选择
    head=A.split('jarvis-theme')[1][:300]
    assert '(_t==="system"||!_t)&&_mq.matches' in head  # ci23 explicit system form, exact-locked
    assert 'return t==="dark"||t==="light"?t:"system"' in HS
    assert 'if(localStorage.getItem("jarvis-theme")!=="light"&&localStorage.getItem("jarvis-theme")!=="dark")' in HS
    assert '默认跟随系统' in SET and '浅色为默认' not in SET
    assert 'value={p.theme || "system"}' in SET
def test_drive_desc_not_squeezed():
    # 已跳过状态进名字行, 说明独占整行不被挤截断
    assert 'jc-apps-nameline' in APPS
    assert APPS.index('jc-apps-nameline') < APPS.index('jc-apps-desc')
    assert '.jc-apps-nameline{display:flex' in block(A)
    assert APPS.index('row.connected ? (') < APPS.index('row.isDrive ? (')
def test_skill_card_no_empty_height():
    b=block(A)
    assert '.jc-builtin-compact{align-items:start}' in b
    assert '.jc-builtin-card{height:auto}' in b
    assert '.jc-builtin-card p{flex:none}' in b
    assert '.jc-builtin-card .jc-builtin-foot{margin-top:var(--sp-2)}' in b
    assert 'jc-builtin-descrow' in SK
    assert '.jc-builtin-descrow{display:flex' in b
def test_explanation_once():
    assert '这里管账号连接（含社媒）。还没连接后端' not in APPS
    assert '还没连接后端，不显示假连接。' in APPS
    assert '还没连接后端，开关先存' not in SK
def test_selected_not_duplicated():
    b=block(A)
    # 分类选中中性, 状态筛选才用强调色, 同屏只有一个强调选中
    assert '.jc-apps-pills .chip.on{background:var(--surface-chip)' in b
    assert '.jc-skill-cats .chip[aria-pressed="true"]{background:var(--surface-chip)' in b
def test_employee_name_not_repeated():
    assert '"想让" + e.name + "先做什么？"' not in ISL
    assert '"想先做什么？"' in ISL
    assert 'toast("员工建好了' in A
