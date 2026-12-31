from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b95' in s, rel
    return s.split('beauty6-b95')[1][:3000]
def test_b95_roster_compact_subpages():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.no-emp:not(.mobile):has(.view.on:not(#view-chat)) .roster-empty-note{min-height:0' in g, rel
        assert '.roster-empty-brand{display:none}' in g, rel
def test_b95_work_dedup():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workTasksIsland:has(.empty-state)>p.sub{display:none}' in g, rel
        assert '#phWorkTasksIsland:has(.empty-state)>p.sub{display:none}' in g, rel
        assert '.work-form{display:none}' in g, rel
def test_b95_calendar_lang():
    src=(ROOT/'frontend/src/workbench/calendar-island.tsx').read_text(encoding='utf-8')
    assert 'lang={document.documentElement.lang' in src
    # ci55: fixed example date superseded by dynamic today placeholder
    assert 'toLocaleDateString("en-CA")' in src and 'normDt' in src
    for rel in ['ui2-clean/assets/calendar-island.js','ui2-workbench/assets/calendar-island.js']:
        assert 'en-CA' in (ROOT/rel).read_text(encoding='utf-8'), rel
def test_b95_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    a=(ROOT/'ui2-clean/assets/calendar-island.js').read_bytes(); b=(ROOT/'ui2-workbench/assets/calendar-island.js').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b95_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B95-20261227.md').read_text(encoding='utf-8')
    for k in ['左栏','工作','日历','五看']:
        assert k in doc
