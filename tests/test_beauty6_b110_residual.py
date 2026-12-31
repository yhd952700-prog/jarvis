from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert 'beauty6-b110' in s, rel
    return s.split('beauty6-b110')[1][:4000]
def test_b110_switch_capsule_detail():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.set-wrap .card{padding:calc(var(--sp-3) + var(--spx-2))}' in g, rel
        assert '.jc-apps-pills .chip{min-height:40px' in g, rel
        assert '.jc-skill-cats .chip{min-height:40px' in g, rel
        assert '.jc-builtin-detail{min-height:40px' in g, rel
def test_b110_left_step_refresh():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        g=seg(rel)
        assert '.roster-empty-note.roster-empty-note{min-height:480px' in g, rel
        assert '.empty-step-wait{opacity:var(--op-disabled);border-style:dashed;cursor:not-allowed}' in g, rel
        assert 'cursor:not-allowed' in g, rel
def test_b110_dual_identical():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
def test_b110_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B110-20261227.md').read_text(encoding='utf-8')
    for k in ['开关遮挡','胶囊统一','详情40','左栏空','连接空白','刷新截断','第3步','重复','五看']:
        assert k in doc
