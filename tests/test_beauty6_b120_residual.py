from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b120' in s, rel
    return s.split('beauty6-b120')[1][:6000]
def test_b120_empty_content_bigger():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state img,#orgWrap .org-empty-guide img{width:calc(var(--sp-10)*4);height:calc(var(--sp-10)*4)}' in g, rel
        assert '#workWrap .empty-state h3,#orgWrap .org-empty-guide h3{font-size:var(--fs-24)}' in g, rel
        assert '#workWrap .empty-state p,#orgWrap .org-empty-guide p{font-size:var(--fs-15);max-width:calc(var(--win-sm) + var(--sp-10)*4)}' in g, rel
        assert '!important' not in g, rel
def test_b120_roster_steps():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '三步开始：创建 CEO' in g, rel
        assert '.roster-empty-note b{font-size:var(--fs-17)}' in g, rel
def test_b120_settings_column_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav{min-height:calc(100dvh - var(--sp-10)*2 - var(--sp-5));background:var(--panel);border:var(--spx-1) solid var(--line)}' in g, rel
def test_b120_mobile_leaders_bottom():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-builtin-descrow p{display:flex;align-items:center;gap:var(--sp-3)}' in g, rel
        assert '.jc-builtin-descrow p::after,.jc-sec-preview::after{content:"";flex:1;min-width:var(--sp-8);border-top:var(--spx-1) dotted var(--line)}' in g, rel
        assert '.ph-page{padding-bottom:calc(var(--sp-10)*3)}' in g, rel
def test_b120_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b120_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B120-20261228.md').read_text(encoding='utf-8')
    for k in ['框内','左栏','设置','手机','五看']:
        assert k in doc
