from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b180 gesture*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b180_gesture_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-gesture' in seg and '.jc-g-seg' in seg, rel
        assert '.jc-wave' in seg and 'jc-swiped' in seg and 'jc-longpressed' in seg, rel
        assert 'aria-pressed="true"' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion' in seg, rel
        assert 'beauty6-b180 gesture guard' in s, rel
        js=s.split('beauty6-b180 gesture guard')[1][:4200]
        assert 'jc-gesture' in js and '手势与波形' in js, rel
        assert 'aria-pressed' in js, rel
        assert '关闭' in js and '开启' in js, rel
        assert "==='on'?'on':'off'" in js, rel
        assert 'touchstart' in js and 'touchend' in js, rel
        assert '550' in js and 'jc-swiped' in js and 'jc-longpressed' in js, rel
def test_b180_default_off_shape_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert 'body.jc-gesture-on .jc-wave' in seg, rel
def test_b180_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B180-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 070 语音波形、手势左滑长按' in chk
