from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b169 save-marker*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b169_save_marker_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '#jcSaveMark{' in seg and 'position:fixed' in seg, rel
        assert '#jcSaveMark.on{opacity:1' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b169 save guard' in s, rel
        js=s.split('beauty6-b169 save guard')[1][:1500]
        assert 'jcSaveMark' in js and '已自动保存' in js, rel
        assert 'aria-pressed' in js, rel
        assert 'view-settings' in js and 'ph-settings' in js, rel
        assert "setAttribute('aria-live','polite')" in js, rel
def test_b169_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.ph-foot' not in seg and 'min-height:' not in seg, rel
def test_b169_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B169-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 060 自动保存标记' in chk
