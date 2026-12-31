from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b98' in s, rel
    return s.split('beauty6-b98')[1][:3000]
def test_b98_panel_grouped():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note{padding-block:var(--sp-5)}'  # b102 unified no-jump in g, rel
        assert 'has(#view-chat.on) .roster-empty-note{padding-block:var(--sp-5)}' in g, rel
def test_b98_home_single_mascot():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'has(#view-chat.on) .roster-empty-brand{display:none}' in g, rel
        assert 'has(#view-chat.on) .roster-empty-note::after' in g, rel
def test_b98_work_org_ghost_rows():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'content:"任务\\A审批\\A成果"' in g, rel
        assert 'content:"空间\\A负责人\\A成员"' in g, rel
        assert '#workWrap .empty-state{min-height:560px}' in g, rel
def test_b98_org_chain_no_hughes_dup():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.org-empty-chain span:first-child,.org-empty-chain i:first-of-type{display:none}' in g, rel
        assert '.org-empty-chain{grid-template-columns:repeat(3,1fr)}' in g, rel
def test_b98_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b98_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B98-20261227.md').read_text(encoding='utf-8')
    for k in ['组感','工作','吉祥物','组织','五看']:
        assert k in doc
