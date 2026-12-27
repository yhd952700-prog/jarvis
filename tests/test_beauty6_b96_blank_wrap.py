from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b96' in s, rel
    return s.split('beauty6-b96')[1][:4000]
def test_b96_roster_panel_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'min-height:calc(100dvh - 262px)' in g, rel
        assert '员工名单将显示在这里' in g, rel
        assert 'Your employee list will appear here' in g, rel
def test_b96_empty_card_fill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#workWrap .empty-state{justify-content:space-evenly' in g, rel
        assert '创建后，这里显示任务、审批与成果' in g, rel
def test_b96_mobile_wrap():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.work-tabs{display:grid;grid-template-columns:repeat(3,1fr)' in g, rel
        assert '.org-empty-chain{display:grid;grid-template-columns:1fr 1fr' in g, rel
        assert '.org-empty-chain i{display:none}' in g, rel
def test_b96_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b96_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B96-20261227.md').read_text(encoding='utf-8')
    for k in ['左栏','空卡','折行','五看']:
        assert k in doc
