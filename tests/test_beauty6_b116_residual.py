from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b116' in s, rel
    return s.split('beauty6-b116')[1][:6000]
def test_b116_desktop_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap>div:has(>.empty-state){flex:1' in g, rel
        assert '#workWrap .empty-state{flex:1' in g, rel
        assert '#orgWrap{min-height:calc(100dvh - var(--sp-10)*3)}' in g, rel
        assert '#orgWrap .org-empty-guide{flex:1' in g, rel
        assert 'min-height:calc(var(--sp-10)*17)' in g, rel
        assert '!important' not in g, rel
def test_b116_mobile_home():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.mobile .ph-list .roster-empty-note.roster-empty-note{padding-block:var(--sp-10)}' in g, rel
def test_b116_tool_cards():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-builtin-descrow{min-height:0}' in g, rel
        assert '.jc-card-acts{min-height:var(--sp-8)}' in g, rel
def test_b116_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b116_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B116-20261227.md').read_text(encoding='utf-8')
    for k in ['下半屏','手机首页','工具卡','五看']:
        assert k in doc
