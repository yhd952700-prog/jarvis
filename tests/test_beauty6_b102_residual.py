from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b102' in s, rel
    return s.split('beauty6-b102')[1][:3000]
def test_b102_disabled_border_roster_no_jump():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'opacity:1;border:1px solid var(--border-strong)}' in s, rel
        assert s.count('padding-block:var(--sp-5)')>=2, rel
def test_b102_home_work_blank():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8');g=seg(rel)
        assert 'min-height:min(420px' in s and 'width:min(840px' in s, rel
        assert 'body.no-emp #workTasksIsland{flex:none}' in g, rel
def test_b102_mobile_crumb_tabs_calendar_menu():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-crumb{min-height:48px' in g, rel
        assert '.work-tabs{display:flex;flex-wrap:nowrap;overflow-x:auto' in g, rel
        assert '.jc-empty-line{padding:var(--sp-1) var(--sp-4);margin:calc(var(--sp-2)*-1) 0 0}' in g, rel
        assert '.jc-ph-menu-btn{display:none}' in g, rel
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert '#phWorkWrap .empty-state{min-height:400px}' in s, rel
def test_b102_folds_switch():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'details.jc-adv>summary{min-height:var(--ctl)' in g, rel
        assert '.jc-switch.on::before{opacity:var(--op-disabled)}' in g, rel
def test_b102_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b102_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B102-20261227.md').read_text(encoding='utf-8')
    for k in ['禁用','左栏','面包屑','日历','双入口','开关','五看']:
        assert k in doc
