from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b112' in s, rel
    return s.split('beauty6-b112')[1][:6000]
def test_b112_apps_skill_calendar():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-sec-fold{justify-content:flex-start' in g, rel
        assert '.ph-page>div:has(>.jc-skill-cats){display:flex;flex-direction:column}' in g, rel
        assert '.jc-skill-cats{order:-1' in g, rel
        assert '.jc-cal .fc-daygrid-day-number{min-height:var(--ctl-sm)' in g, rel
        assert '.jc-crumb-path a{display:inline-flex;min-height:var(--ctl-sm)' in g, rel
        assert '!important' not in g, rel
    tsx=(ROOT/'frontend/src/workbench/calendar-island.tsx').read_text(encoding='utf-8')
    assert '2026-12-27 09:00' not in tsx
    assert '10:00' in tsx
    apps=(ROOT/'frontend/src/workbench/apps-island.tsx').read_text(encoding='utf-8')
    assert '{sec.title}（{sec.total}）' not in apps
def test_b112_empty_desktop():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'justify-content:space-evenly' in g, rel
        assert '.cards.jc-builtin-compact{grid-template-columns:repeat(auto-fit' in g, rel
        assert '.set-wrap{padding-bottom:calc(var(--sp-10)*2)}' in g, rel
def test_b112_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b112_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B112-20261227.md').read_text(encoding='utf-8')
    for k in ['双入口','高空框','技能行','日历表单','快捷键','小点按','桌面空','五看']:
        assert k in doc
