from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b148' in s, rel
    return s.split('beauty6-b148')[1][:7000]
def test_b148_left_no_overflow():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-4)) var(--sp-6)}' in g, rel
        assert '.roster-empty-brand{width:calc(var(--sp-10)*3 + var(--sp-8) + var(--sp-2) + var(--sp-1));height:calc(var(--sp-10)*3 + var(--sp-8) + var(--sp-2) + var(--sp-1));max-width:100%;aspect-ratio:1/1;min-height:0;max-height:calc(var(--sp-10)*3 + var(--sp-8) + var(--sp-2) + var(--sp-1));flex:none}' in g, rel
        assert '!important' not in g, rel
def test_b148_mobile_no_taller():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2));height:calc(var(--sp-10)*7 + var(--sp-8) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2) + var(--sp-2));transform:translateX(calc(var(--sp-6) * -1 - var(--sp-1) - var(--sp-1) / 2))}' in g, rel
def test_b148_org_rounded_edges():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.org-edges path,.org-edges polyline,.org-canvas svg path{stroke-linejoin:round;stroke-linecap:round}' in g, rel
def test_b148_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B148-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 044 组织连线圆角' in chk
