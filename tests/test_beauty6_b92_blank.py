from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b92' in s, rel
    return s.split('beauty6-b92')[1][:1600]
def test_b92_work_fill_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap' in g and 'flex-direction:column' in g, rel
        assert '.empty-state{flex:1' in g, rel
def test_b92_settings_nav_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-nav{position:sticky' in g, rel
        assert 'min-height:calc(100dvh' in g, rel
def test_b92_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b92_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B92-20261227.md').read_text(encoding='utf-8')
    for k in ['工作','设置','空白','五看']:
        assert k in doc
