from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b93' in s, rel
    return s.split('beauty6-b93')[1][:1600]
def test_b93_settings_nav_no_shell():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-nav{background:transparent;border-color:transparent}' in g, rel
def test_b93_home_org_model():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .roster-empty-note{padding-top:12vh}' in g, rel
        assert '#phOrgWrap{min-height:calc(100dvh - 120px)}' in g, rel
        assert 'padding-bottom:var(--sp-8)' in g, rel
def test_b93_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b93_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B93-20261227.md').read_text(encoding='utf-8')
    for k in ['设置','首页','组织','模型','五看']:
        assert k in doc
