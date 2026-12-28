from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b125' in s, rel
    return s.split('beauty6-b125')[1][:7000]
def test_b125_roster_fill_dotted_gaps():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'width:calc(var(--sp-10)*4 + var(--sp-2));height:calc(var(--sp-10)*4 + var(--sp-2));margin-inline:auto' in g, rel
        assert 'line-height:calc(var(--lh-snug)*2);padding:var(--sp-6)' in g, rel
        assert '!important' not in g, rel
def test_b125_settings_nav_pin_top_bottom():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav{justify-content:space-between;padding:var(--sp-5)}' in g, rel
def test_b125_org_empty_and_mobile_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.org-empty-chain span{padding:var(--sp-3) var(--sp-6);font-size:calc(var(--fs-15) + var(--spx-1))}' in g, rel
        assert 'width:calc(var(--sp-10)*5 + var(--sp-8));height:calc(var(--sp-10)*5 + var(--sp-8))' in g, rel
def test_b125_selection_brand_and_focus_ring():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        g=seg(rel)
        assert '::selection{background:var(--amber);color:var(--on-accent)}' in g, rel
        assert ':focus-visible{outline:2px solid var(--focus-ring);outline-offset:2px}' in s, rel
def test_b125_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B125-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 018 选中文字品牌色' in chk
    assert '- [x] 019 键盘焦点圈' in chk
