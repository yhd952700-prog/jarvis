from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b174 focus*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b174_focus_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-focusmode' in seg and 'body.jc-focus #side' in seg, rel
        assert 'body.jc-focus #compPanel' in seg, rel
        assert ':hover' in seg and ':focus-within' in seg, rel
        assert '#jcFocusExit' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'beauty6-b174 focus guard' in s, rel
        js=s.split('beauty6-b174 focus guard')[1][:2800]
        assert 'jc-focusmode' in js and '专注模式' in js, rel
        assert 'aria-pressed' in js and 'jc-focus' in js, rel
        assert '关闭' in js and '开启' in js and '退出专注' in js, rel
def test_b174_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '.ph-foot' not in seg and 'min-height:' not in seg, rel
        assert 'display:none' not in seg, rel
def test_b174_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B174-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 058 专注模式' in chk
