from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b91' in s, rel
    return s.split('beauty6-b91')[1][:1400]
def test_b91_left_panel_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'roster-empty-note' in g and 'border:1px dashed' in g, rel
        assert 'min-height:calc(100dvh' in g, rel
def test_b91_org_fill_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#orgWrap' in g and 'org-empty-guide{flex:1' in g, rel
def test_b91_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b91_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B91-20261227.md').read_text(encoding='utf-8')
    for k in ['左栏','组织','空白','五看']:
        assert k in doc
