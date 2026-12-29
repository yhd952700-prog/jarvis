from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b264 samename*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b264_samename_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-samename' in seg, rel
        assert '.jc-samename-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b264 samename guard' in s, rel
        js=s.split('beauty6-b264 samename guard')[1][:5600]
        assert "jc-samename" in js and '同名管家' in js, rel
        assert 'jc-samename-log' in js and '上次' in js, rel
        assert "querySelector('.jc-stuck')" in js, rel
        assert "'jc-samename'" in s.split('beauty6-b182 window-sync guard')[1][:19800], rel
def test_b264_existing_stuck_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-stuck' in s and '卡住管家' in s and 'jc-filekeep' in s and '旧版管家' in s, rel
def test_b264_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B264-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 091 同名员工区分标记不派错人' in chk
