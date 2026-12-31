from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b103' in s, rel
    return s.split('beauty6-b103')[1][:3000]
def test_b103_connect_same_shape():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-connect-actions button{flex:1 1 0;box-sizing:border-box;padding:0 var(--sp-3);border-radius:var(--rd-pill)}' in g, rel
        assert '.jc-connect-actions button:disabled{opacity:1}' in g, rel
def test_b103_mobile_tabs_calendar_apps():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.work-tabs{gap:var(--sp-1);mask-image:none}' in g, rel
        assert '#phWorkWrap .work-tabs .chip{padding:0 var(--sp-2)}' in g, rel
        assert '.jc-cal .fc{height:500px}' in g, rel
        assert '.jc-apps-pills{flex-wrap:nowrap;overflow-x:auto' in g, rel
def test_b103_org_chevron_switch():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'details.jc-adv>summary::after{content:"›";margin-left:auto' in g, rel
        assert 'details.jc-adv[open]>summary::after{transform:rotate(90deg)}' in g, rel
        assert '.jc-switch.on::before{opacity:var(--op-faint)}' in g, rel
def test_b103_blank_crumb():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'min-height:min(460px' in g and 'width:min(880px' in g, rel
        assert '#workWrap .empty-state{min-height:440px}' in g, rel
        assert '.jc-crumb{min-height:48px' in g, rel
def test_b103_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b103_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B103-20261227.md').read_text(encoding='utf-8')
    for k in ['圆角','刷新','日历','折叠','黑空','开关','五看']:
        assert k in doc
