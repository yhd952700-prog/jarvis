from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b132' in s, rel
    return s.split('beauty6-b132')[1][:7000]
def test_b132_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand.roster-empty-brand.roster-empty-brand{width:calc(var(--sp-10)*4 + var(--sp-6));height:calc(var(--sp-10)*4 + var(--sp-6))}' in g, rel
        assert '::after{padding:calc(var(--sp-10) + var(--sp-4)) var(--sp-6)}' in g, rel  # ci55 current b132 rule
        assert '!important' not in g, rel
def test_b132_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand{width:calc(var(--sp-10)*6 + var(--sp-6));height:calc(var(--sp-10)*6 + var(--sp-6))}' in g, rel
        assert '.roster-empty-create.roster-empty-create{min-height:calc(var(--sp-10) + var(--sp-8) + var(--sp-1));height:calc(var(--sp-10) + var(--sp-8) + var(--sp-1))}' in g, rel
def test_b132_reduced_motion_global():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '@media(prefers-reduced-motion:reduce)' in g, rel
        assert 'animation-duration:.01ms' in g, rel
        assert 'transition-duration:.01ms' in g, rel
        assert 'scroll-behavior:auto' in g, rel
def test_b132_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B132-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 033 减少动效开关' in chk
