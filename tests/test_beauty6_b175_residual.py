from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b175 sound*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b175_sound_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-sound' in seg and '.jc-snd-seg' in seg, rel
        assert 'aria-pressed="true"' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'beauty6-b175 sound guard' in s, rel
        js=s.split('beauty6-b175 sound guard')[1][:3200]
        assert 'jc-sound' in js and '提示音' in js, rel
        assert 'aria-pressed' in js and 'AudioContext' in js, rel
        assert '关闭' in js and '开启' in js, rel
        assert "==='on'?'on':'off'" in js, rel
def test_b175_no_shape_change():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        assert '.ph-foot' not in seg and 'min-height:' not in seg, rel
        assert 'display:none' not in seg, rel
def test_b175_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B175-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 064 提示音默认关' in chk
