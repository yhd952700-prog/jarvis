from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b172 fontscale*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b172_fontscale_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-fontscale' in seg and 'input[type=range]' in seg, rel
        assert 'accent-color:var(--amber)' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'beauty6-b172 fontscale guard' in s, rel
        js=s.split('beauty6-b172 fontscale guard')[1][:2600]
        assert 'jc-fontscale' in js and '字号' in js, rel
        assert "type=\"range\"" in js and 'min="90"' in js and 'max="120"' in js and 'step="5"' in js, rel
        assert 'aria-label' in js and '--fs-' in js, rel
def test_b172_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.ph-foot' not in seg and 'min-height:' not in seg, rel
def test_b172_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B172-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 056 字号滑杆' in chk
