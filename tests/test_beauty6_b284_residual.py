from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b284 wake*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b284_wake_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-wake' in seg, rel
        assert '.jc-wake-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b284 wake guard' in s, rel
        js=s.split('beauty6-b284 wake guard')[1][:5600]
        assert "jc-wake" in js and '休眠管家' in js, rel
        assert 'jc-wake-log' in js and '上次' in js, rel
        assert "querySelector('.jc-trail')" in js, rel
        assert "'jc-wake'" in s.split('beauty6-b182 window-sync guard')[1][:24000], rel
def test_b284_existing_trail_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-trail' in s and '留痕管家' in s and 'jc-depstop' in s and '依赖管家' in s, rel
def test_b284_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B284-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 111 休眠合盖醒来续上不重复' in chk
    assert '- [ ] 029' in chk
