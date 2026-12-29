from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b229 taskack*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b229_taskack_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-taskack' in seg, rel
        assert '.jc-taskack-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b229 taskack guard' in s, rel
        js=s.split('beauty6-b229 taskack guard')[1][:5400]
        assert "jc-taskack" in js and '派活管家' in js, rel
        assert 'jc-taskack-log' in js and '上次' in js, rel
        assert "querySelector('.jc-coldstart')" in js, rel
        assert "'jc-taskack'" in s.split('beauty6-b182 window-sync guard')[1][:9500], rel
def test_b229_existing_coldstart_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-coldstart' in s and '冷启动管家' in s, rel
def test_b229_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B229-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 173 派活立刻回应慢活给进度' in chk
