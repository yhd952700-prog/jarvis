from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b118' in s, rel
    return s.split('beauty6-b118')[1][:6000]
def test_b118_empty_hug():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state,#orgWrap .org-empty-guide{flex:none;min-height:calc(var(--sp-10)*8);margin-block:auto}' in g, rel
        assert '#workWrap .empty-state.empty-state>*,#phWorkWrap .empty-state.empty-state>*,.org-empty-guide.org-empty-guide>*{margin-block:0}' in g, rel
        assert '!important' not in g, rel
def test_b118_middle_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-sec-fold:has(>.jc-sec-preview) .jc-sec-preview{flex:1;max-width:none;text-align:center}' in g, rel
        assert '.cards.jc-builtin-compact{grid-template-columns:repeat(6,1fr)}' in g, rel
        assert '.cards.jc-builtin-compact>.jc-builtin-card{grid-column:span 2}' in g, rel
        assert '.cards.jc-builtin-compact>.jc-builtin-card:last-child:nth-child(3n+2),.cards.jc-builtin-compact>.jc-builtin-card:nth-last-child(2):nth-child(3n+1){grid-column:span 3}' in g, rel
def test_b118_settings_roster():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav{align-self:start;min-height:0}' in g, rel
        assert 'min-height:calc(var(--sp-10)*12)' in g, rel
def test_b118_mobile():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{justify-content:center;gap:var(--sp-5)}' in g, rel
        assert '#phWorkWrap .empty-state,#phOrgWrap .org-empty-guide{flex:none;min-height:calc(var(--sp-10)*8);margin-block:auto}' in g, rel
        assert '.jc-connect-sub{height:100%;box-sizing:border-box}' in g, rel
def test_b118_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b118_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B118-20261227.md').read_text(encoding='utf-8')
    for k in ['空框','中段','设置','手机','五看']:
        assert k in doc
