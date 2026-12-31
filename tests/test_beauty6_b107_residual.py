from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b107' in s, rel
    return s.split('beauty6-b107')[1][:4000]
def test_b107_pill_welcome():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-apps-pills{padding-right:calc(var(--sp-10) + var(--sp-6))}' in g, rel
        assert '.empty-brand{width:160px;height:160px}' in g, rel
        assert '.empty-welcome-t{font-size:calc(var(--fs-24) + var(--sp-1))}' in g, rel
def test_b107_main_switch():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-connect-actions .jc-connect-go:disabled{opacity:var(--op-dim)}' in g, rel
        assert '.jc-switch.on::before{opacity:1' in g, rel
        assert 'var(--green) 38%' in g, rel
def test_b107_calendar_channels_tools():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-cal .fc{height:auto}' in g, rel
        assert '#channelsWrap .cards{grid-template-columns:repeat(4,1fr);max-width:none}' in g, rel
        assert '#channelsWrap .cards>*:last-child{grid-column:auto}' in g, rel
        assert '#phToolsWrap .app-card{gap:var(--spx-2)}' in g, rel
def test_b107_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b107_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B107-20261227.md').read_text(encoding='utf-8')
    for k in ['pill','欢迎','主钮','手机工具','开关','日历','渠道','五看']:
        assert k in doc
