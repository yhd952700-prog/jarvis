from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b106' in s, rel
    return s.split('beauty6-b106')[1][:4000]
def test_b106_spacing_roster():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.empty-brand{width:128px;height:128px}' in g, rel
        assert '.roster-empty-note{min-height:220px}' in g, rel
def test_b106_main_pill():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-connect-go:disabled{color:var(--ink2)' in g, rel
        assert 'black 88%' in g, rel
def test_b106_refresh_width():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.work-tabs .chip:last-child{flex:.55' in g, rel
        assert '#workWrap .empty-state{width:min(1132px,100%)' in g, rel
def test_b106_switch_cal_chan_tools():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-switch.on::before{opacity:var(--op-shadow)}' in g, rel
        assert '.jc-cal .fc{height:440px}' in g, rel
        assert '.jc-chan-conn{min-width:88px}' in g, rel
        assert '#phToolsWrap .app-card{padding:var(--sp-2) var(--sp-3)}' in g, rel
def test_b106_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b106_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B106-20261227.md').read_text(encoding='utf-8')
    for k in ['卡间距','左栏','主钮','pill','刷新','开关','日历','渠道','工具','五看']:
        assert k in doc
