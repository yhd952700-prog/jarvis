from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b123' in s, rel
    return s.split('beauty6-b123')[1][:7000]
def test_b123_roster_bigger():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'width:calc(var(--sp-10)*4);height:calc(var(--sp-10)*4)' in g, rel
        assert '!important' not in g, rel
def test_b123_settings_denser():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav>button{flex:none;min-height:calc(var(--ctl-lg) + var(--sp-6))' in g, rel
def test_b123_toast_not_cover_top():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#toast.toast{top:auto;bottom:calc(var(--sp-8))' in g, rel
def test_b123_suggest_wrap():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.suggest-chip.suggest-chip{white-space:normal;text-overflow:clip' in g, rel
        assert 'var(--fs-16)' not in g, rel
def test_b123_dual_doc():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B123-20261228.md').read_text(encoding='utf-8')
    for k in ['左栏','设置','toast','pill','组织']:
        assert k in doc
