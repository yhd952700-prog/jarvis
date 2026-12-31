from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b119' in s, rel
    return s.split('beauty6-b119')[1][:6000]
def test_b119_fill_not_move():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state,#orgWrap .org-empty-guide{flex:1;min-height:calc(var(--sp-10)*8);margin-top:0;margin-bottom:var(--sp-3)}' in g, rel
        assert 'radial-gradient(circle,var(--line) var(--spx-1),transparent var(--spx-1))' in g, rel
        assert '!important' not in g, rel
def test_b119_columns():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note.roster-empty-note.roster-empty-note{flex:none;min-height:calc(100dvh - var(--sp-10)*5 - var(--sp-2));margin-block:0;padding-inline:var(--sp-4)}' in g, rel
        assert '.set-wrap{align-items:start}' in g, rel
        assert '.set-wrap .set-nav{align-self:start;min-height:0;position:sticky;top:var(--sp-5);max-height:calc(100dvh - var(--sp-10)*2);overflow:auto}' in g, rel
def test_b119_leaders():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-sec-fold:has(>.jc-sec-preview) .jc-sec-preview{display:flex;align-items:center;gap:var(--sp-4);text-align:left}' in g, rel
        assert '.jc-sec-preview::after,.jc-builtin-descrow p::after,.jc-sub-head::after{content:"";flex:1;border-top:var(--spx-1) dotted var(--line)}' in g, rel
        assert '.jc-builtin-descrow p{flex:1;display:flex;align-items:center;gap:var(--sp-4)}' in g, rel
        assert '.jc-sub-head{display:flex;align-items:center;gap:var(--sp-4)}' in g, rel
def test_b119_mobile_bottom():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#phWorkWrap .empty-state,#phOrgWrap .org-empty-guide{flex:1;min-height:calc(var(--sp-10)*8);margin-block:0}' in g, rel
        assert 'body.mobile .ph-list .roster-empty-note .roster-empty-brand{width:calc(var(--sp-10)*4);height:calc(var(--sp-10)*4)}' in g, rel
        assert '.page,.ph-page{scroll-padding-bottom:calc(var(--sp-10)*2)}' in g, rel
def test_b119_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b119_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B119-20261227.md').read_text(encoding='utf-8')
    for k in ['框外','左栏','设置','预览','手机','五看']:
        assert k in doc
