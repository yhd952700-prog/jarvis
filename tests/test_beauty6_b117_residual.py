from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b117' in s, rel
    return s.split('beauty6-b117')[1][:6000]
def test_b117_empty_cluster():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state,#orgWrap .org-empty-guide{justify-content:center;gap:var(--sp-5)}' in g, rel
        assert '.roster-empty-note.roster-empty-note.roster-empty-note{justify-content:center;gap:var(--sp-4)}' in g, rel
        assert '#phWorkWrap .empty-state,#phOrgWrap .org-empty-guide{justify-content:center;gap:var(--sp-5)}' in g, rel
        assert '!important' not in g, rel
def test_b117_bottom_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap{display:flex;flex-direction:column;min-height:calc(100dvh - var(--sp-10)*2 - var(--sp-1))}' in g, rel
        assert '#phWorkWrap{display:flex;flex-direction:column;min-height:calc(100dvh - var(--sp-10)*3 - var(--sp-5));padding-bottom:var(--sp-5)}' in g, rel
        assert '#phWorkWrap>div:has(>.empty-state){flex:1;display:flex;flex-direction:column}' in g, rel
        assert '#phWorkWrap .empty-state{flex:1;align-self:stretch;margin-inline:0}' in g, rel
def test_b117_horizontal():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{width:calc(100% - var(--sp-8))' in g, rel
        assert 'body.mobile .ph-list .roster-empty-note button{width:100%}' in g, rel
        assert '.jc-sec-fold:has(>.jc-sec-preview) .jc-sec-preview{margin-left:var(--sp-4)}' in g, rel
        assert '.jc-sec-fold:has(>.jc-sec-preview)>:last-child{margin-left:auto}' in g, rel
        assert '.cards.jc-builtin-compact>.jc-builtin-card:last-child:nth-child(3n+2){grid-column:span 2}' in g, rel
        assert '.set-wrap .set-nav{gap:var(--sp-3)}' in g, rel
def test_b117_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b117_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B117-20261227.md').read_text(encoding='utf-8')
    for k in ['空态','左栏','底部','横向','五看']:
        assert k in doc
