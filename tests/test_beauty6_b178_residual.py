from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b178 mini*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b178_mini_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-miniwin' in seg and '.jc-mw-seg' in seg, rel
        assert 'body.jc-mini .app' in seg, rel
        assert '#jcMiniExit' in seg, rel
        assert 'aria-pressed="true"' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b178 mini guard' in s, rel
        js=s.split('beauty6-b178 mini guard')[1][:3400]
        assert 'jc-miniwin' in js and '迷你小窗' in js, rel
        assert 'aria-pressed' in js and 'jc-mini' in js, rel
        assert '关闭' in js and '开启' in js and '退出小窗' in js, rel
        assert "==='on'?'on':'off'" in js, rel
def test_b178_default_off_shape_conserved():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert 'display:none' not in seg, rel
        assert 'body.mobile.jc-mini .app' in seg, rel
def test_b178_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B178-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 067 迷你小窗' in chk
