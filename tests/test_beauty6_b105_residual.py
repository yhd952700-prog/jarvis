from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b105' in s, rel
    return s.split('beauty6-b105')[1][:3000]
def test_b105_blank_sparse():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'min-height:min(640px,calc(100dvh - 120px))' in g and 'width:min(960px' in g, rel
        assert '#orgWrap .org-empty-guide{min-height:440px}' in g, rel
        assert '.empty-steps{width:min(760px,100%)}' in g, rel
def test_b105_pill_tabs():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-apps-pills{mask-image:linear-gradient(90deg,black 91%,transparent)' in g, rel
        assert '#workWrap .work-tabs .chip{flex:1}' in g, rel
def test_b105_disabled_roster():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-connect-actions .jc-connect-go:disabled{color:var(--ink3);opacity:var(--op-dim);border-style:dashed}' in g, rel
        assert 'body.no-emp:not(.mobile):has(#view-chat.on) .roster-empty-note b{display:none}' in g, rel
def test_b105_more_tools():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#phWorkWrap{padding-bottom:calc(var(--sp-10)*2 + var(--sp-2))}' in g, rel
        assert '#phWorkWrap .empty-state{min-height:400px}' in g, rel
def test_b105_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b105_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B105-20261227.md').read_text(encoding='utf-8')
    for k in ['黑空','稀疏','淡字','页签','禁用','左栏','更多工具','五看']:
        assert k in doc
