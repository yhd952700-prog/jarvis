from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b173 accent*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b173_accent_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-accent' in seg and 'data-accent="blue"' in seg, rel
        assert 'data-accent="green"' in seg and 'data-accent="plum"' in seg, rel
        assert 'data-theme="dark"' in seg, rel
        assert '--amber:' in seg and '--focus-ring:' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'beauty6-b173 accent guard' in s, rel
        js=s.split('beauty6-b173 accent guard')[1][:2600]
        assert 'jc-accent' in js and '主题色' in js, rel
        assert 'aria-pressed' in js and 'dataset.accent' in js, rel
        assert '琥珀' in js and '蓝' in js and '绿' in js and '紫' in js, rel
def test_b173_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '#roster' not in seg and '.ph-foot' not in seg and 'min-height:' not in seg, rel
def test_b173_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B173-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 057 主题色自选' in chk
