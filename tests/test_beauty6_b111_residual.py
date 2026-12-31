from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b111' in s, rel
    return s.split('beauty6-b111')[1][:4000]
def test_b111_switch_skill_calendar():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-nav{display:flex;flex-wrap:nowrap;overflow-x:auto' in g, rel
        assert '.set-wrap .card:has(.jc-switch){display:grid;grid-template-columns:1fr 1fr' in g, rel
        assert '.jc-skill-cats{flex-wrap:nowrap;overflow-x:auto' in g, rel
        assert 'mask-image:linear-gradient(90deg,black 78%,transparent)' in g, rel
        assert '.jc-cal .fc-daygrid-day-frame{height:48px;min-height:48px}' in g, rel
def test_b111_left_org_repeat():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note.roster-empty-note.roster-empty-note{min-height:656px' in g, rel
        assert '#orgWrap .org-empty-guide{min-height:560px}' in g, rel
    tsx=(ROOT/'frontend/src/workbench/calendar-island.tsx').read_text(encoding='utf-8')
    assert '<b>添加一条日程</b>' in tsx
    assert '新建日程\n          </button>' in tsx
def test_b111_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b111_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B111-20261227.md').read_text(encoding='utf-8')
    for k in ['开态开关','技能胶囊','左栏空','重复','月格','五看']:
        assert k in doc
