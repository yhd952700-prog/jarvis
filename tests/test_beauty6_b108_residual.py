from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b108' in s, rel
    return s.split('beauty6-b108')[1][:4000]
def test_b108_calendar_work():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-cal .fc-daygrid-day-frame{height:58px;min-height:58px}' in g, rel
        assert '#workWrap .empty-state{min-height:430px}' in g, rel
        assert '#phWorkWrap .empty-state{min-height:380px}' in g, rel
def test_b108_welcome_tools():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'gap:var(--sp-10);justify-content:center' in g, rel
        assert '.empty-brand{width:176px;height:176px}' in g, rel
        assert '#phToolsWrap .jc-builtin-card{padding:calc(var(--sp-2) + var(--spx-2)) var(--sp-3);gap:var(--spx-2)}' in g, rel
        assert '#phToolsWrap .jc-builtin-detail{min-height:28px' in g, rel
        assert '#phToolsWrap .app-card{padding:var(--sp-2) var(--sp-3);gap:var(--spx-1)}' in g, rel
def test_b108_switch_mcp_mascot():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert 'var(--green) 55%' in g, rel
        assert '.jc-builtin-compact{grid-auto-rows:1fr}' in g, rel
        assert '.jc-builtin-card{height:100%}' in g, rel
        assert '.roster-empty-brand{aspect-ratio:1;animation:ls-bubble-pop' in g, rel
def test_b108_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b108_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B108-20261227.md').read_text(encoding='utf-8')
    for k in ['月格','工作空卡','欢迎','手机工具','开关','MCP','吉祥物','五看']:
        assert k in doc
