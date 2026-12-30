from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b94' in s, rel
    return s.split('beauty6-b94')[1][:2400]
def test_b94_home_panel():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.no-emp:not(.mobile) .empty-create{background:var(--panel)' in g, rel
        assert 'padding:var(--sp-8)' in g, rel
def test_b94_org_guide_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#orgWrap .org-empty-guide,#phOrgWrap .org-empty-guide{gap:var(--sp-5);justify-content:space-evenly' in g, rel  # ci55 scoped
        assert '.org-empty-chain span{padding:var(--sp-2) var(--sp-5)' in g, rel
        assert 'justify-content:space-evenly' in g, rel
def test_b94_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b94_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B94-20261227.md').read_text(encoding='utf-8')
    for k in ['首页','组织','五看']:
        assert k in doc
