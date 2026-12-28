from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b121' in s, rel
    return s.split('beauty6-b121')[1][:7000]
def test_b121_empty_bigger():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.no-emp:not(.mobile) .empty-brand{width:calc(var(--sp-10)*5);height:calc(var(--sp-10)*5)}' in g, rel
        assert '#workWrap .empty-state,#orgWrap .org-empty-guide{gap:var(--sp-5);justify-content:space-evenly;padding-block:var(--sp-6)}' in g, rel
        assert '!important' not in g, rel
def test_b121_roster_steps_lines():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'white-space:pre-line' in g, rel
        assert 'justify-content:space-evenly' in g, rel
def test_b121_settings_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .set-nav button{min-height:var(--ctl-lg);font-size:var(--fs-15)}' in g, rel
def test_b121_no_double_scroll():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'html,body{height:100dvh;overflow:hidden}' in g, rel
def test_b121_mobile_empty():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .empty-create .empty-brand{width:calc(var(--sp-10)*5);height:calc(var(--sp-10)*5)}' in (ROOT/rel).read_text(encoding='utf-8'), rel
def test_b121_dual_doc():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B121-20261228.md').read_text(encoding='utf-8')
    for k in ['空态','左栏','设置','双层','五看']:
        assert k in doc
