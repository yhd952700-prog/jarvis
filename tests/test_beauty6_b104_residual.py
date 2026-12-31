from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b104' in s, rel
    return s.split('beauty6-b104')[1][:3000]
def test_b104_blank():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'min-height:min(560px' in g and 'width:min(920px' in g, rel
        assert '#workWrap .empty-state{min-height:500px}' in g, rel
        assert '#phWorkWrap .empty-state{min-height:440px}' in g, rel
def test_b104_pills_tabs():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-apps-pills{mask-image:linear-gradient(90deg,black 86%,transparent)' in g, rel
        assert '#phWorkWrap .work-tabs{justify-content:space-between}' in g, rel
def test_b104_primary_chevron_switch():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-connect-go:disabled{border-color:var(--amber-strong);color:var(--ink)}' in g, rel
        assert 'details.jc-adv>summary::after{font-size:calc(var(--fs-20)*1.2);color:var(--ink2);font-weight:var(--fw-bold)}' in g, rel
        assert '.jc-switch.on::before{opacity:var(--op-shadow)}' in g, rel
def test_b104_roster_today():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'body.no-emp:not(.mobile):has(#view-chat.on) .roster-empty-note p{display:none}' in g, rel
        assert '.jc-cal .fc-day-today{box-shadow:var(--shadow-ring-strong)}' in g, rel
def test_b104_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b104_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B104-20261227.md').read_text(encoding='utf-8')
    for k in ['黑空','横滑','页签','主次','开关','左栏','五看']:
        assert k in doc
