from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b109' in s, rel
    return s.split('beauty6-b109')[1][:4000]
def test_b109_calendar_roster_grid():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.jc-cal .jc-inline-acts{display:grid;grid-template-columns:1fr 1fr' in g, rel
        assert '.jc-cal .jc-inline-acts .chip{grid-row:1;grid-column:2;' in g, rel
        assert '.roster-empty-brand.roster-empty-brand{display:none}' in g, rel
        assert '.cards{max-width:none}' in g, rel
def test_b109_touch_empty_density():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '#phToolsWrap .jc-builtin-detail{min-height:40px' in g, rel
        assert '#workWrap .empty-state{min-height:390px}' in g, rel
        assert '#phWorkWrap .empty-state{min-height:340px}' in g, rel
        assert '.jc-apps-pills .chip{min-height:32px' in g, rel
def test_b109_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b109_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B109-20261227.md').read_text(encoding='utf-8')
    for k in ['新建折叠','左栏显隐','网格黑空','详情触控','开关同屏','空卡黑空','胶囊密度','五看']:
        assert k in doc
