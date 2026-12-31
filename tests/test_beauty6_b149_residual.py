from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b149' in s, rel
    return s.split('beauty6-b149')[1][:7000]
def test_b149_icon_stroke_unified():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'stroke-width:1.9' in g, rel
        assert 'stroke-linecap:round;stroke-linejoin:round' in g, rel
        assert '!important' not in g, rel
def test_b149_no_stray_icon_widths():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'stroke-width="2.1"' not in s, rel
        assert 'stroke-width="2.4"' not in s, rel
        assert '"stroke-width","2.1"' not in s, rel
def test_b149_left_mobile_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'roster-empty-brand' not in g, rel
        assert 'min-height' not in g, rel
def test_b149_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B149-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 012 图标线条统一' in chk
