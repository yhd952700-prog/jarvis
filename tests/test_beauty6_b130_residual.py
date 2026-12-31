from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b130' in s, rel
    return s.split('beauty6-b130')[1][:7000]
def test_b130_left_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '::after{line-height:calc(var(--lh-tight)*3);padding:calc(var(--sp-10) + var(--sp-3)) var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b130_welcome_tighter():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-create{min-height:calc(var(--sp-10)*12 + var(--sp-8))}' in g, rel
def test_b130_mobile_fill_more():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{gap:var(--sp-4)}' in g, rel
        assert '.roster-empty-brand{width:calc(var(--sp-10)*6 + var(--sp-2));height:calc(var(--sp-10)*6 + var(--sp-2))}' in g, rel
        assert 'min-height:calc(var(--sp-10) + var(--sp-6) + var(--sp-1));height:calc(var(--sp-10) + var(--sp-6) + var(--sp-1))' in g, rel
def test_b130_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B130-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 031 打印样式' in chk
    s=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert '@media print{' in s and '@page{margin:16mm}' in s
    assert 'body:not(:has(.jc-splitprint-root))>.app{display:block}' in s
