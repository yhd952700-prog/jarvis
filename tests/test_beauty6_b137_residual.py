from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b137' in s, rel
    return s.split('beauty6-b137')[1][:7000]
def test_b137_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{padding:calc(var(--sp-10) + var(--sp-8) + var(--sp-2)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b137_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*7 + var(--sp-6));height:calc(var(--sp-10)*7 + var(--sp-6))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10)*2 + var(--sp-4));height:calc(var(--sp-10)*2 + var(--sp-4))}' in g, rel
def test_b137_tagchip_unified():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.tagchip{display:inline-flex;align-items:center;justify-content:center;min-height:var(--sp-5);line-height:var(--lh-flat);box-sizing:border-box;vertical-align:middle}' in g, rel
def test_b137_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B137-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 024 标签小片' in chk
