from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b133' in s, rel
    return s.split('beauty6-b133')[1][:7000]
def test_b133_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand.roster-empty-brand.roster-empty-brand{width:calc(var(--sp-10)*4 + var(--sp-8));height:calc(var(--sp-10)*4 + var(--sp-8))}' in g, rel
        assert '::after{padding:calc(var(--sp-10) + var(--sp-6)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b133_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*6 + var(--sp-8));height:calc(var(--sp-10)*6 + var(--sp-8))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10) + var(--sp-8) + var(--sp-2));height:calc(var(--sp-10) + var(--sp-8) + var(--sp-2))}' in g, rel
def test_b133_touch_feedback():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8'); g=seg(rel)
        assert '-webkit-tap-highlight-color:transparent' in s, rel
        assert 'a:active,summary:active' in g, rel
        assert 'touch-action:manipulation' in g, rel
def test_b133_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B133-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 035 触摸反馈' in chk
