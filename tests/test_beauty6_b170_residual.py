from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b170 img-preview*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b170_img_preview_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '#jcImgView{' in seg and 'position:fixed' in seg, rel
        assert '#jcImgView img' in seg and 'cursor:zoom-in' in seg, rel
        assert '#jcImgView.zoom img' in seg and 'cursor:zoom-out' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b170 img guard' in s, rel
        js=s.split('beauty6-b170 img guard')[1][:2600]
        assert 'jcImgView' in js and 'ArrowLeft' in js and 'ArrowRight' in js, rel
        assert 'Escape' in js and 'data-egg' in js, rel
        assert "setAttribute('role','dialog')" in js, rel
def test_b170_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.ph-foot' not in seg and 'min-height:' not in seg, rel
def test_b170_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B170-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 041 图片预览翻页缩放' in chk
