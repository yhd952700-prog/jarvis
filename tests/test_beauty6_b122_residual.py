from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b122' in s, rel
    return s.split('beauty6-b122')[1][:7000]
def test_b122_roster_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-brand.roster-empty-brand.roster-empty-brand{display:block;width:calc(var(--sp-10)*3);height:calc(var(--sp-10)*3)' in g, rel
        assert 'background:var(--panel);border:var(--spx-1) solid var(--line);border-radius:var(--rd-16)' in g, rel
        assert '!important' not in g, rel
def test_b122_settings_buttons_not_stretched():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav{justify-content:space-evenly}' in g, rel
        assert '.set-wrap .set-nav>button{flex:none;min-height:calc(var(--ctl-lg) + var(--sp-3))' in g, rel
def test_b122_mobile_home():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note .roster-empty-brand{width:calc(var(--sp-10)*5);height:calc(var(--sp-10)*5)}' in g, rel
def test_b122_light_tokens():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert '--paper:#f4f6f8' in s.replace(' ',''), rel
def test_b122_dual_doc():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B122-20261228.md').read_text(encoding='utf-8')
    for k in ['左栏','设置','手机','浅色','186']:
        assert k in doc
