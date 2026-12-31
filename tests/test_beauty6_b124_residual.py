from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b124' in s, rel
    return s.split('beauty6-b124')[1][:7000]
def test_b124_roster_brand_and_steps_no_orphan():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'width:calc(var(--sp-10)*4 + var(--sp-2));height:calc(var(--sp-10)*4 + var(--sp-2))' in g, rel
        assert 'width:calc(100% + var(--sp-4))' in g, rel
        assert '!important' not in g, rel
def test_b124_settings_nav_cards():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav>button{flex:none;min-height:calc(var(--ctl-lg) + var(--sp-8))' in g, rel
        assert 'background:var(--surface-chip)' in g, rel
def test_b124_org_empty_bigger():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.org-empty-chain span{padding:var(--sp-2) var(--sp-5);font-size:var(--fs-15)}' in g, rel
        assert '#orgWrap .org-empty-guide .btn-p.btn-p{min-height:calc(var(--ctl-lg) + var(--sp-3))' in g, rel
        assert '.set-wrap .set-nav>button.on{background:var(--surface-selected)}' in g, rel
def test_b124_full_roster_rows():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.bot{min-height:calc(var(--ctl-lg) + var(--sp-5))' in g, rel
def test_b124_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B124-20261228.md').read_text(encoding='utf-8')
    for k in ['左栏','设置','组织','满员','186']:
        assert k in doc
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 028 面包屑' in chk
    assert '- [x] 036 开机淡入主界面' in chk
